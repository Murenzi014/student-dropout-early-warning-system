
from contextlib import contextmanager
import time

from flask import current_app
from flask_login import UserMixin
from sqlalchemy import text
from werkzeug.security import check_password_hash

from services.identity_service import apply_identity


class AuthenticatedUser(UserMixin):
    """Lightweight Flask-Login principal backed by the authentication service."""

    def __init__(self, record):
        self.id = int(record["user_id"])
        self.email = record["email"]
        self.full_name = record["full_name"]
        self.role = record["user_role"]
        self._is_active = bool(record["is_active"])
        self._password_hash = record.get("password_hash")

    @property
    def is_active(self):
        return self._is_active

    def check_password(self, password):
        if not self._password_hash:
            return False

        return check_password_hash(self._password_hash, password)


@contextmanager
def auth_connection():
    """Provide a transaction-scoped connection using the restricted app_auth role."""
    engine = current_app.extensions.get("auth_engine")

    if engine is None:
        raise RuntimeError("Authentication database engine is not configured.")

    started = time.perf_counter()

    with engine.begin() as connection:
        acquired_ms = (time.perf_counter() - started) * 1000

        print(
            f"AUTH DB CONNECTION ACQUIRE: {acquired_ms:.2f} ms",
            flush=True,
        )

        yield connection


@contextmanager
def admin_auth_connection(actor):
    """Provide an app_auth connection with a verified signed administrator identity."""

    if (
        actor is None
        or not getattr(actor, "is_authenticated", False)
        or getattr(actor, "role", None) != "Administrator"
    ):
        raise PermissionError("Administrator access required.")

    with auth_connection() as connection:
        apply_identity(connection, actor.id, actor.role)
        yield connection


def get_user_by_email(email):
    """Retrieve an account through the restricted authentication database function."""
    with auth_connection() as connection:
        result = connection.execute(
            text("""
                SELECT *
                FROM app_auth_api.get_user_by_email(:email)
            """),
            {"email": email},
        ).mappings().first()

        return dict(result) if result else None


def get_user_by_id(user_id):
    """Retrieve an account through the restricted authentication database function."""
    with auth_connection() as connection:
        started = time.perf_counter()

        result = connection.execute(
            text("""
                SELECT *
                FROM app_auth_api.get_user_by_id(:user_id)
            """),
            {"user_id": user_id},
        ).mappings().first()

        query_ms = (time.perf_counter() - started) * 1000

        print(
            f"AUTH DB USER QUERY: {query_ms:.2f} ms",
            flush=True,
        )

        return dict(result) if result else None


def list_users(actor):
    """List user accounts through the administrator-only database function."""
    with admin_auth_connection(actor) as connection:
        results = connection.execute(
            text("""
                SELECT *
                FROM app_auth_api.list_users()
            """)
        ).mappings().all()

        return [dict(row) for row in results]


def create_user(actor, email, full_name, password_hash, role):
    """Create a user through the administrator-only database function."""
    with admin_auth_connection(actor) as connection:
        result = connection.execute(
            text("""
                SELECT *
                FROM app_auth_api.create_user(
                    :email,
                    :full_name,
                    :password_hash,
                    :role
                )
            """),
            {
                "email": email,
                "full_name": full_name,
                "password_hash": password_hash,
                "role": role,
            },
        ).mappings().first()

        return dict(result) if result else None


def update_user(actor, target_user_id, role, is_active):
    """Update a user through the administrator-only database function."""
    with admin_auth_connection(actor) as connection:
        result = connection.execute(
            text("""
                SELECT *
                FROM app_auth_api.update_user(
                    :target_user_id,
                    :role,
                    :is_active
                )
            """),
            {
                "target_user_id": target_user_id,
                "role": role,
                "is_active": is_active,
            },
        ).mappings().first()

        return dict(result) if result else None
