
import click
import re
import time
import extensions

from flask import (
    Flask,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user
from sqlalchemy import create_engine, select

from config import Config
from extensions import csrf, db, login_manager, migrate
from models import AcademicRecord, Intervention, Prediction, Student, User
from routes import register_blueprints


@login_manager.user_loader
def load_user(user_id):
    started = time.perf_counter()

    try:
        if not re.fullmatch(r"[1-9][0-9]{0,17}", str(user_id)):
            return None

        from services.auth_service import AuthenticatedUser, get_user_by_id

        record = get_user_by_id(int(user_id))

        if not record:
            return None

        return AuthenticatedUser(record)

    except (TypeError, ValueError):
        return None

    finally:
        elapsed_ms = (time.perf_counter() - started) * 1000
        print(
            f"AUTH USER LOAD: {request.path} | {elapsed_ms:.2f} ms",
            flush=True,
        )


def create_app(test_config=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    auth_mode = str(app.config.get("SUPABASE_AUTH_MODE", "local")).strip().lower()
    if auth_mode not in {"local", "supabase"}:
        raise RuntimeError("SUPABASE_AUTH_MODE must be 'local' or 'supabase'.")

    app.config["SUPABASE_AUTH_MODE"] = auth_mode

    if auth_mode == "supabase":
        raise RuntimeError(
            "Supabase authentication is not implemented yet; refusing to fall back to local authentication."
        )

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be configured in production")

    db.init_app(app)

    # Initialize a separate pooled engine for restricted authentication operations.
    auth_database_url = app.config.get("APP_AUTH_DATABASE_URL")

    if auth_database_url:
        extensions.auth_engine = create_engine(
            auth_database_url,
            pool_size=5,
            max_overflow=5,
            pool_timeout=30,
            pool_recycle=1800,
            pool_pre_ping=True,
        )
    else:
        extensions.auth_engine = None

    app.extensions["auth_engine"] = extensions.auth_engine

    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    register_blueprints(app)

    if app.config.get("AUTO_CREATE_DB"):
        with app.app_context():
            db.create_all()

    @app.cli.command("bootstrap-admin")
    @click.option("--email", prompt=True)
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
    )
    def bootstrap_admin(email, password):
        """Create the first administrator; bootstrap is disabled after the first account."""
        if len(password) < 12:
            raise click.ClickException(
                "Administrator passwords must be at least 12 characters."
            )

        if db.session.scalar(select(User.id).limit(1)) is not None:
            raise click.ClickException(
                "An account already exists; administrator bootstrap is disabled."
            )

        user = User(
            email=email.strip().lower(),
            full_name="System Administrator",
            role="Administrator",
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo("Administrator account created.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Insert fictional local records for interface evaluation."""
        if not app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite:"):
            raise click.ClickException(
                "Demo records may only be added to a local SQLite database."
            )

        if db.session.scalar(select(Student.id).limit(1)) is not None:
            raise click.ClickException(
                "The student table is not empty; demo seeding was not performed."
            )

        demo_students = [
            Student(
                student_number="DEMO-1001",
                name="Alex Morgan",
                programme="Computer Science",
                study_year=2,
                gpa=2.8,
            ),
            Student(
                student_number="DEMO-1002",
                name="Jordan Lee",
                programme="Business Administration",
                study_year=3,
                gpa=3.2,
            ),
            Student(
                student_number="DEMO-1003",
                name="Taylor Kim",
                programme="Psychology",
                study_year=1,
                gpa=2.4,
            ),
        ]

        db.session.add_all(demo_students)
        db.session.flush()

        for student, attendance, failures, credits in zip(
            demo_students, (72, 91, 64), (2, 0, 3), (42, 48, 30)
        ):
            db.session.add(
                AcademicRecord(
                    student_id=student.id,
                    academic_period="2025/26 Semester 1",
                    gpa=student.gpa,
                    credits_earned=credits,
                    failed_courses=failures,
                    attendance_rate=attendance,
                )
            )

        db.session.commit()
        click.echo("Three fictional demo students and academic records added.")

    # Start timing each incoming request.
    @app.before_request
    def start_request_timer():
        g.request_started_at = time.perf_counter()

    # Log total request-processing time after the response is created.
    @app.after_request
    def log_request_duration(response):
        started = getattr(g, "request_started_at", None)

        if started is not None:
            elapsed_ms = (time.perf_counter() - started) * 1000

            print(
                f"PERFORMANCE: {request.method} {request.path} "
                f"| Status: {response.status_code} "
                f"| Total: {elapsed_ms:.2f} ms",
                flush=True,
            )

        return response

    @app.before_request
    def require_login():
        public_endpoints = {
            "home",
            "auth.login",
            "auth.register",
            "auth.forgot_password",
            "static",
        }

        # Skip authentication lookup for public endpoints and static files.
        if request.endpoint in public_endpoints or request.endpoint is None:
            return None

        authenticated = current_user.is_authenticated

        # Capture the authenticated identity for the SQLAlchemy session listener.
        if authenticated:
            db.session.info["app_identity"] = {
                "user_id": str(current_user.id),
                "role": current_user.role,
            }
            return None

        db.session.info.pop("app_identity", None)

        if request.path.startswith("/api/"):
            return jsonify(
                {"success": False, "error": "Authentication required"}
            ), 401

        next_path = (
            request.full_path
            if request.full_path and request.full_path != "/"
            else "/dashboard"
        )

        if next_path.startswith("/sign-in"):
            next_path = "/dashboard"

        return redirect(url_for("auth.login", next=next_path))

    @app.context_processor
    def inject_template_config():
        return {
            "allow_self_registration": app.config["ALLOW_SELF_REGISTRATION"]
        }

    @app.route("/")
    def home():
        return redirect(url_for("dashboard.index"))

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=False, host="127.0.0.1", port=5000)
