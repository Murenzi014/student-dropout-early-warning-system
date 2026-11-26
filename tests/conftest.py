import pytest

from app import create_app
from extensions import db
from models import Student, User


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "AUTO_CREATE_DB": True,
        "WTF_CSRF_ENABLED": False,
        "ALLOW_SELF_REGISTRATION": False,
        "SUPABASE_AUTH_MODE": "local",
    })
    with app.app_context():
        administrator = User(email="admin@example.test", full_name="Test Administrator", role="Administrator")
        administrator.set_password("test-password-123")
        registrar = User(email="registrar@example.test", full_name="Test Registrar", role="Registrar")
        registrar.set_password("test-password-123")
        advisor = User(email="advisor@example.test", full_name="Test Advisor", role="Academic Advisor")
        advisor.set_password("test-password-123")
        db.session.add_all([administrator, registrar, advisor])
        db.session.add(Student(
            student_number="TEST-1001",
            name="Sample Student",
            programme="Computer Science",
            study_year=2,
            gpa=3.1,
        ))
        db.session.commit()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email="admin@example.test", password="test-password-123"):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=False)