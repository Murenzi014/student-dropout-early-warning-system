
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

csrf = CSRFProtect()
db = SQLAlchemy()
migrate = Migrate()

# Separate database engine for restricted authentication operations.
auth_engine = None


@event.listens_for(Session, "after_begin")
def apply_database_identity(session, transaction, connection):
    """Apply the signed identity to each authenticated PostgreSQL transaction."""
    if connection.dialect.name != "postgresql":
        return

    identity = session.info.get("app_identity")

    if not identity:
        return

    from services.identity_service import apply_identity

    apply_identity(connection, identity["user_id"], identity["role"])


login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to access this page."
