import pytest

pytestmark = pytest.mark.django_db


def test_public_get_is_cacheable_with_vary(client):
    res = client.get("/api/projects/")
    assert res.status_code == 200
    assert "max-age=60" in res["Cache-Control"]
    assert "public" in res["Cache-Control"]
    assert "Accept-Language" in res["Vary"]


def test_admin_api_never_cached(client, admin_user):
    from apps.core.permissions import OTP_SESSION_KEY

    client.force_login(admin_user)
    session = client.session
    session[OTP_SESSION_KEY] = True
    session.save()
    res = client.get("/api/admin/projects/")
    assert "no-store" in res["Cache-Control"]


def test_auth_endpoints_never_cached(client):
    res = client.get("/api/auth/me/")
    assert "no-store" in res["Cache-Control"]
