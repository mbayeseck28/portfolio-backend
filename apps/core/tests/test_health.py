import pytest

pytestmark = pytest.mark.django_db


def test_health_returns_ok_without_auth(api_client):
    res = api_client.get("/api/health/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_health_checks_database(api_client):
    res = api_client.get("/api/health/")
    assert res.json()["db"] == "ok"
