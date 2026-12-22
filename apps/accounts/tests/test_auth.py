import pytest
from django.contrib.auth import get_user_model
from django_otp.oath import totp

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


# ---------- TOTP / codes de secours (Lot 1) ----------


@pytest.fixture
def totp_user(staff_user):
    """Staff avec un appareil TOTP confirmé."""
    staff_user.totpdevice_set.create(name="default", confirmed=True)
    return staff_user


def _totp(device):
    return str(totp(device.bin_key)).zfill(6)


def test_login_requires_otp_when_device_enrolled(api_client, totp_user):
    res = api_client.post("/api/auth/login/", CREDS, format="json")
    assert res.status_code == 200
    assert res.json()["otpRequired"] is True
    assert "user" not in res.json()
    assert api_client.get("/api/auth/me/").status_code == 403


def test_login_with_valid_totp(api_client, totp_user):
    device = totp_user.totpdevice_set.get()
    res = api_client.post("/api/auth/login/", {**CREDS, "otp": _totp(device)}, format="json")
    assert res.status_code == 200
    assert res.json()["user"]["username"] == "admin"
    assert api_client.get("/api/auth/me/").status_code == 200


def test_login_with_wrong_otp(api_client, totp_user):
    res = api_client.post("/api/auth/login/", {**CREDS, "otp": "000000"}, format="json")
    assert res.status_code == 400
    assert api_client.get("/api/auth/me/").status_code == 403


def test_otp_setup_and_confirm_flow(staff_client, staff_user):
    res = staff_client.post("/api/auth/otp/setup/")
    assert res.status_code == 200
    data = res.json()
    assert data["otpauthUri"].startswith("otpauth://totp/")
    assert data["qr"].startswith("data:image/png;base64,")

    device = staff_user.totpdevice_set.get()
    res = staff_client.post("/api/auth/otp/confirm/", {"otp": _totp(device)}, format="json")
    assert res.status_code == 200
    codes = res.json()["backupCodes"]
    assert len(codes) == 10
    device.refresh_from_db()
    assert device.confirmed is True


def test_backup_code_login_once(api_client, staff_client, staff_user):
    staff_client.post("/api/auth/otp/setup/")
    device = staff_user.totpdevice_set.get()
    res = staff_client.post("/api/auth/otp/confirm/", {"otp": _totp(device)}, format="json")
    code = res.json()["backupCodes"][0]

    res = api_client.post("/api/auth/login/", {**CREDS, "otp": code}, format="json")
    assert res.status_code == 200
    api_client.post("/api/auth/logout/")
    res = api_client.post("/api/auth/login/", {**CREDS, "otp": code}, format="json")
    assert res.status_code == 400  # code consommé


def test_axes_lockout_after_failures(api_client, staff_user):
    from django.core.cache import cache

    for _ in range(5):
        api_client.post(
            "/api/auth/login/", {"username": "admin", "password": "wrong"}, format="json"
        )
    cache.clear()  # neutralise le throttle DRF pour isoler axes
    res = api_client.post(
        "/api/auth/login/", {"username": "admin", "password": "wrong"}, format="json"
    )
    # django-axes répond 429 (RFC 6585) quand le compte est verrouillé
    assert res.status_code == 429


def test_me_reports_otp_status(staff_client):
    assert staff_client.get("/api/auth/me/").json()["user"]["otpEnabled"] is False
