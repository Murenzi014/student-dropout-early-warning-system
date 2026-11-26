from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user
from sqlalchemy import select

from extensions import db
from models import SystemSetting
from security import roles_required
from services.audit_service import record_audit
from services.prediction_service import get_model_contract, ModelUnavailableError
settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/settings")
@roles_required("Administrator")
def index():
    settings = {row.key: row.value for row in db.session.scalars(select(SystemSetting)).all()}
    return render_template("settings.html", settings=settings)


@settings_bp.route("/profile")
def profile():
    return render_template("profile.html")


@settings_bp.route("/api/profile")
def api_profile():
    return jsonify({"success": True, "data": {"name": current_user.full_name, "role": current_user.role, "email": current_user.email}})


@settings_bp.route("/api/profile/password", methods=["POST"])
def change_password():
    payload = request.get_json(silent=True) or {}
    current_password = payload.get("current_password", "")
    new_password = payload.get("new_password", "")
    if not current_user.check_password(current_password):
        return jsonify({"success": False, "error": "Current password is incorrect"}), 400
    if not isinstance(new_password, str) or len(new_password) < 12:
        return jsonify({"success": False, "error": "New password must be at least 12 characters"}), 400
    current_user.set_password(new_password)
    record_audit("password_changed", "user", current_user.id)
    db.session.commit()
    return jsonify({"success": True})


@settings_bp.route("/api/settings/risk-threshold", methods=["PUT"])
@roles_required("Administrator")
def update_risk_threshold():
    payload = request.get_json(silent=True) or {}
    try:
        threshold = float(payload["moderate_threshold"])
        try:
            high_threshold = float(get_model_contract()["classification_threshold"])
        except ModelUnavailableError:
            high_threshold = 0.55
        if not 0 <= threshold < high_threshold:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify({"success": False, "error": "moderate_threshold must be nonnegative and below the high-risk threshold"}), 400
    setting = db.session.get(SystemSetting, "risk_moderate_threshold")
    if setting is None:
        setting = SystemSetting(key="risk_moderate_threshold", value=str(threshold))
        db.session.add(setting)
    else:
        setting.value = str(threshold)
    record_audit("risk_threshold_updated", "system_setting", setting.key, {"moderate_threshold": threshold})
    db.session.commit()
    return jsonify({"success": True, "data": {"moderate_threshold": threshold}})
