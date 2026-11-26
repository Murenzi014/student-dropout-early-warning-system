
from urllib.parse import urlparse

from email_validator import EmailNotValidError, validate_email
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from flask_wtf import FlaskForm
from sqlalchemy import select
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length, ValidationError

from extensions import db
from models import User
from services.audit_service import record_audit
from services.auth_service import AuthenticatedUser, get_user_by_email

auth_bp = Blueprint("auth", __name__)


def validate_email_address(form, field):
    value = (field.data or "").strip()
    if not value:
        raise ValidationError("Please enter a valid email address.")

    try:
        validated = validate_email(value, check_deliverability=False)
        field.data = validated.normalized.lower()
        return
    except EmailNotValidError as exc:
        domain = value.rsplit("@", 1)[-1].lower() if "@" in value else ""
        if domain.endswith((".test", ".local")):
            field.data = value.lower()
            return
        raise ValidationError("Please enter a valid email address.") from exc


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), validate_email_address])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")


class RegisterForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired()])
    email = StringField("Email", validators=[DataRequired(), validate_email_address])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=12)])
    confirm_password = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create account")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), validate_email_address])
    submit = SubmitField("Send reset link")


@auth_bp.route("/login", methods=["GET", "POST"], endpoint="login")
@auth_bp.route("/sign-in", methods=["GET", "POST"], endpoint="login_alias")
def login():
    form = LoginForm()

    if request.method == "POST" and form.validate_on_submit():
        email = form.email.data.strip().lower()
        user_record = get_user_by_email(email)

        print("LOGIN DEBUG - EMAIL:", email)
        print("LOGIN DEBUG - USER FOUND:", bool(user_record))

        if user_record:
            user = AuthenticatedUser(user_record)
            password_matches = user.check_password(form.password.data)

            print("LOGIN DEBUG - ACTIVE:", user.is_active)
            print("LOGIN DEBUG - PASSWORD MATCH:", password_matches)

            if user.is_active and password_matches:
                login_user(user)
                session.permanent = True

                destination = request.args.get("next", "")

                if urlparse(destination).netloc:
                    destination = ""

                return redirect(
                    destination or url_for("dashboard.index")
                )

        flash("Email or password is incorrect.", "error")

    return render_template("login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
@auth_bp.route("/sign-up", methods=["GET", "POST"])
@auth_bp.route("/create-account", methods=["GET", "POST"])
def register():
    form = RegisterForm()

    if request.method == "POST" and form.validate_on_submit():
        if not current_app.config.get("ALLOW_SELF_REGISTRATION"):
            flash(
                "Account creation is restricted. Ask an administrator to provision your account.",
                "warning",
            )
            return render_template("register.html", form=form)

        email = form.email.data.strip().lower()

        if db.session.scalar(select(User.id).where(User.email == email)) is not None:
            flash("An account with that email already exists.", "error")
            return render_template("register.html", form=form)

        user = User(
            email=email,
            full_name=form.full_name.data.strip(),
            role="Academic Advisor",
        )
        user.set_password(form.password.data)

        db.session.add(user)
        record_audit("account_registered", "user", email)
        db.session.commit()

        flash("Account created. Sign in to continue.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@auth_bp.route("/forgot-pwd", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()

    if request.method == "POST" and form.validate_on_submit():
        flash(
            "Password reset is unavailable until an institutional email provider is configured.",
            "warning",
        )

    return render_template("forgot_password.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
