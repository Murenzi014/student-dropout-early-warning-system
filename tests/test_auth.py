from datetime import timedelta
import time

import pytest
from sqlalchemy import select

from app import create_app
from extensions import db
from models import User
from conftest import login


def test_login_page_loads(client):
    response = client.get('/login')
    assert response.status_code == 200
    assert b'Sign in' in response.data


def test_forgot_password_page_loads(client):
    response = client.get('/forgot-password')
    assert response.status_code == 200
    assert b'Reset your password' in response.data


def test_register_page_loads(client):
    response = client.get('/register')
    assert response.status_code == 200
    assert b'Create account' in response.data


def test_login_uses_stored_password_hash(client):
    response = login(client)
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/dashboard')
    assert client.get('/dashboard').status_code == 200


def test_inactive_user_cannot_login(client, app):
    with app.app_context():
        user = User(email="inactive@example.test", full_name="Inactive User", is_active=False)
        user.set_password("inactive-password-123")
        db.session.add(user)
        db.session.commit()

    response = login(client, email="inactive@example.test", password="inactive-password-123")
    assert response.status_code == 200
    assert client.get("/dashboard").status_code == 302


def test_invalid_login_does_not_create_session(client):
    response = login(client, password="incorrect-password")
    assert response.status_code == 200
    assert b"Email or password is incorrect" in response.data
    assert client.get('/dashboard').status_code == 302


def test_session_expiration_rejects_protected_request(client, app):
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(seconds=1)
    assert login(client).status_code == 302

    time.sleep(2.1)
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_logout_clears_authenticated_session(client):
    assert login(client).status_code == 302
    response = client.post("/logout")
    assert response.status_code == 302
    assert client.get("/dashboard").status_code == 302


def test_unauthorized_page_and_api_access_are_rejected(client):
    page_response = client.get("/dashboard")
    assert page_response.status_code == 302
    assert "/login" in page_response.headers["Location"]

    api_response = client.get("/api/users")
    assert api_response.status_code == 401
    assert api_response.get_json()["error"] == "Authentication required"


def test_supabase_mode_fails_closed_instead_of_using_local_auth():
    with pytest.raises(RuntimeError, match="refusing to fall back to local authentication"):
        create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "SUPABASE_AUTH_MODE": "supabase",
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "test-publishable-key",
        })


def test_public_registration_is_disabled_by_default(client, app):
    response = client.post('/register', data={
        'full_name': 'New User',
        'email': 'new@example.test',
        'password': 'new-password-123',
        'confirm_password': 'new-password-123',
    })
    assert response.status_code == 200
    with app.app_context():
        assert db.session.scalar(select(User.id).where(User.email == 'new@example.test')) is None
