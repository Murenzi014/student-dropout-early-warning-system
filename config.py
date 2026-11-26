
import os
from pathlib import Path
import secrets

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


BASE_DIR = Path(__file__).resolve().parent

# Load environment variables. The project .env takes precedence.
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env", override=True)


class Config:
    ENVIRONMENT = os.getenv("APP_ENV", "development").lower()

    SECRET_KEY = os.getenv("SECRET_KEY") or (
        None if ENVIRONMENT == "production" else secrets.token_hex(32)
    )

    ALLOW_SELF_REGISTRATION = (
        os.getenv("ALLOW_SELF_REGISTRATION", "false").lower() == "true"
    )

    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_SECURE = ENVIRONMENT == "production"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    JSON_SORT_KEYS = False

    SUPABASE_AUTH_MODE = (
        os.getenv("SUPABASE_AUTH_MODE") or "local"
    ).strip().lower()

    DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip()

    APP_AUTH_DATABASE_URL = (
        os.getenv("APP_AUTH_DATABASE_URL") or ""
    ).strip()

    APP_IDENTITY_HMAC_SECRET = (
        os.getenv("APP_IDENTITY_HMAC_SECRET") or ""
    ).strip()

    if DATABASE_URL:
        database_url = make_url(DATABASE_URL)

        if database_url.drivername.startswith("postgresql"):
            runtime_password = (
                os.getenv("APP_RUNTIME_DB_PASSWORD") or ""
            ).strip()

            if not runtime_password:
                raise RuntimeError(
                    "APP_RUNTIME_DB_PASSWORD is required for PostgreSQL."
                )

            original_username = database_url.username or ""

            if not original_username.startswith("postgres."):
                raise RuntimeError(
                    "Cannot determine the Supabase project reference "
                    "from DATABASE_URL."
                )

            project_ref = original_username.split(".", 1)[1]

            if not project_ref:
                raise RuntimeError(
                    "Supabase project reference is missing."
                )

            database_url = database_url.set(
                username=f"app_runtime.{project_ref}",
                password=runtime_password,
            )

        # Preserve the actual password in the connection URI.
        SQLALCHEMY_DATABASE_URI = database_url.render_as_string(
            hide_password=False
        )

    else:
        SQLALCHEMY_DATABASE_URI = (
            f"sqlite:///{BASE_DIR / 'student_dropout_dev.db'}"
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # SQLAlchemy connection pooling for the main application database.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 5,
        "max_overflow": 5,
        "pool_timeout": 30,
        "pool_recycle": 1800,
        "pool_pre_ping": True,
    }

    SUPABASE_URL = (os.getenv("SUPABASE_URL") or "").strip()

    SUPABASE_PUBLISHABLE_KEY = (
        os.getenv("SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or ""
    ).strip()

    SUPABASE_SECRET_KEY = (
        os.getenv("SUPABASE_SECRET_KEY") or ""
    ).strip()

    AUTO_CREATE_DB = SQLALCHEMY_DATABASE_URI.startswith("sqlite:")
