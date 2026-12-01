import re
import pytest

from app import create_app
from config import TestingConfig
from models import db


@pytest.fixture
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def extract_csrf_token(html_bytes: bytes) -> str:
    html = html_bytes.decode("utf-8", errors="ignore")
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "CSRF token not found in form HTML"
    return match.group(1)


def register_and_login(client, full_name: str, email: str, password: str = "SecurePass123!"):
    reg_page = client.get("/register")
    csrf = extract_csrf_token(reg_page.data)
    res = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "full_name": full_name,
            "email": email,
            "password": password,
            "confirm_password": password,
            "preferences": ["breathing", "journaling"],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200

    login_page = client.get("/login")
    csrf_login = extract_csrf_token(login_page.data)
    res_login = client.post(
        "/login",
        data={
            "csrf_token": csrf_login,
            "email": email,
            "password": password,
        },
        follow_redirects=True,
    )
    assert res_login.status_code == 200
    return res_login
