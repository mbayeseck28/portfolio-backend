import pytest
from django.contrib.auth import get_user_model

pytestmark = pytest.mark.django_db

User = get_user_model()
CREDS = {"username": "admin", "password": "admin-pass-123"}


def test_login_logout_me(api_client, staff_user):
    res = api_client.post("/api/auth/login/", CREDS, format="json")
    assert res.status_code == 200
    assert res.json()["user"]["username"] == "admin"
    assert res.json()["user"]["isStaff"] is True

    res = api_client.get("/api/auth/me/")
    assert res.status_code == 200
    assert "csrftoken" in api_client.cookies

    res = api_client.post("/api/auth/logout/")
    assert res.status_code == 204
    assert api_client.get("/api/auth/me/").status_code == 403


def test_login_rejects_bad_credentials(api_client, staff_user):
    res = api_client.post(
        "/api/auth/login/", {"username": "admin", "password": "wrong"}, format="json"
    )
    assert res.status_code == 400


def test_login_rejects_non_staff(api_client):
    User.objects.create_user(username="bob", password="pass-123", is_staff=False)
    res = api_client.post(
        "/api/auth/login/", {"username": "bob", "password": "pass-123"}, format="json"
    )
    assert res.status_code == 400


def test_login_is_throttled(api_client):
    for _ in range(5):
        api_client.post("/api/auth/login/", CREDS, format="json")
    res = api_client.post("/api/auth/login/", CREDS, format="json")
    assert res.status_code == 429


def test_me_anonymous(api_client):
    res = api_client.get("/api/auth/me/")
    assert res.status_code == 403
