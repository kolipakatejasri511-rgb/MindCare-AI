from models import User
from tests.conftest import extract_csrf_token, register_and_login


def test_registration_password_hashing_and_login_logout(app, client):
    register_and_login(client, "Tejasri Student", "tejasri@example.com", "MyStrongPass99!")

    with app.app_context():
        user = User.query.filter_by(email="tejasri@example.com").first()
        assert user is not None
        assert user.password_hash != "MyStrongPass99!"
        assert user.check_password("MyStrongPass99!")
        assert not user.check_password("WrongPassword")

    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert b"Tejasri Student" in dash.data

    csrf = extract_csrf_token(dash.data)
    logout_res = client.post("/logout", data={"csrf_token": csrf}, follow_redirects=True)
    assert logout_res.status_code == 200

    protected = client.get("/dashboard", follow_redirects=False)
    assert protected.status_code == 302
    assert "/login" in protected.headers["Location"]


def test_account_deletion_removes_user(app, client):
    register_and_login(client, "Delete Me", "delete@example.com", "DeletePass123!")
    profile_page = client.get("/profile")
    assert profile_page.status_code == 200
    csrf = extract_csrf_token(profile_page.data)

    res = client.post(
        "/profile/delete-account",
        data={"csrf_token": csrf, "confirm_password": "DeletePass123!"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    with app.app_context():
        assert User.query.filter_by(email="delete@example.com").first() is None
