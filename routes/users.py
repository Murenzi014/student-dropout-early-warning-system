
from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import current_user
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from security import roles_required
from services.auth_service import create_user, list_users, update_user


users_bp = Blueprint("users", __name__)

ALLOWED_ROLES = {
    "Administrator",
    "Registrar",
    "Lecturer",
    "Academic Advisor",
}


def serialize_user(user):
    """Convert an authentication-service record into the frontend format."""
    last_login = user.get("last_login_at")

    return {
        "id": user["user_id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["user_role"],
        "status": "Active" if user["is_active"] else "Inactive",
        "last_login": last_login.isoformat() if last_login else None,
    }


def database_error_response(error):
    """Translate known authentication database errors into safe API responses."""
    message = str(getattr(error, "orig", error)).lower()

    if "already exists" in message or "duplicate key" in message:
        return jsonify({
            "success": False,
            "error": "Email is already registered",
        }), 409

    if "user not found" in message:
        return jsonify({
            "success": False,
            "error": "User not found",
        }), 404

    if "last active administrator" in message:
        return jsonify({
            "success": False,
            "error": "The final active administrator cannot be demoted or deactivated",
        }), 409

    if "cannot deactivate your own account" in message:
        return jsonify({
            "success": False,
            "error": "You cannot deactivate your own account",
        }), 400

    if "administrator access required" in message:
        return jsonify({
            "success": False,
            "error": "Administrator access required",
        }), 403

    current_app.logger.exception(
        "Unexpected error during user management",
        exc_info=error,
    )

    return jsonify({
        "success": False,
        "error": "An unexpected database error occurred",
    }), 500


@users_bp.route("/users")
@roles_required("Administrator")
def index():
    try:
        users = list_users(current_user)
        return render_template(
            "users.html",
            users=[serialize_user(user) for user in users],
        )
    except SQLAlchemyError as error:
        current_app.logger.exception("Failed to load User Management page")
        return "Unable to load user accounts.", 500


@users_bp.route("/api/users")
@roles_required("Administrator")
def api_users():
    try:
        users = list_users(current_user)

        return jsonify({
            "success": True,
            "data": [serialize_user(user) for user in users],
        })

    except SQLAlchemyError as error:
        return database_error_response(error)


@users_bp.route("/api/users", methods=["POST"])
@roles_required("Administrator")
def api_create_user():
    payload = request.get_json(silent=True) or {}

    email = str(payload.get("email", "")).strip().lower()
    full_name = str(payload.get("full_name", "")).strip()
    password = str(payload.get("password", ""))
    role = payload.get("role", "Academic Advisor")

    if (
        not email
        or "@" not in email
        or not full_name
        or len(password) < 12
        or not isinstance(role, str)
        or role not in ALLOWED_ROLES
    ):
        return jsonify({
            "success": False,
            "error": "Valid name, email, role, and password (12+ characters) are required",
        }), 400

    password_hash = generate_password_hash(password)

    try:
        user = create_user(
            current_user,
            email,
            full_name,
            password_hash,
            role,
        )

        if user is None:
            return jsonify({
                "success": False,
                "error": "The user account could not be created",
            }), 500

        return jsonify({
            "success": True,
            "data": serialize_user(user),
        }), 201

    except SQLAlchemyError as error:
        return database_error_response(error)


@users_bp.route("/api/users/<int:user_id>", methods=["PATCH"])
@roles_required("Administrator")
def api_update_user(user_id):
    payload = request.get_json(silent=True) or {}

    if set(payload) - {"role", "is_active"} or not payload:
        return jsonify({
            "success": False,
            "error": "Only role and is_active may be updated",
        }), 400

    if "role" in payload:
        if (
            not isinstance(payload["role"], str)
            or payload["role"] not in ALLOWED_ROLES
        ):
            return jsonify({
                "success": False,
                "error": "Invalid role",
            }), 400

    if "is_active" in payload and not isinstance(payload["is_active"], bool):
        return jsonify({
            "success": False,
            "error": "is_active must be a boolean",
        }), 400

    try:
        # Retrieve the existing record so PATCH can preserve omitted fields.
        users = list_users(current_user)

        existing_user = next(
            (user for user in users if user["user_id"] == user_id),
            None,
        )

        if existing_user is None:
            return jsonify({
                "success": False,
                "error": "User not found",
            }), 404

        new_role = payload.get("role", existing_user["user_role"])
        new_is_active = payload.get("is_active", existing_user["is_active"])

        if user_id == int(current_user.id) and not new_is_active:
            return jsonify({
                "success": False,
                "error": "You cannot deactivate your own account",
            }), 400

        updated_user = update_user(
            current_user,
            user_id,
            new_role,
            new_is_active,
        )

        if updated_user is None:
            return jsonify({
                "success": False,
                "error": "The user account could not be updated",
            }), 500

        return jsonify({
            "success": True,
            "data": serialize_user(updated_user),
        })

    except SQLAlchemyError as error:
        return database_error_response(error)
