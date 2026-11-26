import hashlib
import hmac
import os
import re
import time

from flask import current_app
from sqlalchemy import text


ALLOWED_ROLES = {
    "Administrator",
    "Registrar",
    "Lecturer",
    "Academic Advisor",
}


def create_identity_signature(user_id, role):
    """Create a short-lived HMAC-SHA256 identity signature."""
    user_id = str(user_id)

    if not re.fullmatch(r"[1-9][0-9]{0,17}", user_id):
        raise ValueError("Invalid user ID.")

    if role not in ALLOWED_ROLES:
        raise ValueError("Invalid user role.")

    secret = current_app.config.get("APP_IDENTITY_HMAC_SECRET")

    if not secret:
        raise RuntimeError("Application identity signing secret is missing.")

    expires = str(int(time.time()) + 45)
    message = f"{user_id}:{role}:{expires}"

    signature = hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return {
        "user_id": user_id,
        "role": role,
        "expires": expires,
        "signature": signature,
    }


def apply_identity(connection, user_id, role):
    """Set the signed identity transaction-locally on a PostgreSQL connection."""
    identity = create_identity_signature(user_id, role)

    connection.execute(
        text("""
            SELECT
                set_config('app.identity_user_id', :user_id, true),
                set_config('app.identity_role', :role, true),
                set_config('app.identity_expires', :expires, true),
                set_config('app.identity_signature', :signature, true)
        """),
        identity,
    )
