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


# ---------- 2FA obligatoire (enrôlement requis) ----------


def test_staff_without_device_denied_admin_api(api_client, staff_user):
    res = api_client.post("/api/auth/login/", CREDS, format="json")
    assert res.status_code == 200  # connexion en état "enrôlement requis"
    assert api_client.get("/api/admin/projects/").status_code == 403


def test_staff_without_device_can_only_enroll(api_client, staff_user):
    api_client.post("/api/auth/login/", CREDS, format="json")
    # Seuls les endpoints d'enrôlement sont autorisés.
    assert api_client.post("/api/auth/otp/setup/").status_code == 200
    for url in (
        "/api/admin/projects/",
        "/api/admin/settings/",
        "/api/admin/messages/",
        "/api/admin/skills/",
    ):
        assert api_client.get(url).status_code == 403, url


def test_staff_gets_admin_access_after_otp_login(api_client, staff_user):
    device = staff_user.totpdevice_set.create(name="default", confirmed=True)
    res = api_client.post("/api/auth/login/", {**CREDS, "otp": _totp(device)}, format="json")
    assert res.status_code == 200
    assert api_client.get("/api/admin/projects/").status_code == 200


def test_confirm_otp_grants_admin_access(api_client, staff_user):
    """Enrôlement complet via l'API : le code confirmé ouvre l'accès admin."""
    api_client.post("/api/auth/login/", CREDS, format="json")
    api_client.post("/api/auth/otp/setup/")
    device = staff_user.totpdevice_set.get()
    res = api_client.post("/api/auth/otp/confirm/", {"otp": _totp(device)}, format="json")
    assert res.status_code == 200
    assert api_client.get("/api/admin/projects/").status_code == 200


def test_non_staff_still_denied_admin_api(api_client):
    User.objects.create_user(username="bob", password="pass-123", is_staff=False)
    res = api_client.post(
        "/api/auth/login/", {"username": "bob", "password": "pass-123"}, format="json"
    )
    assert res.status_code == 400
    assert api_client.get("/api/admin/projects/").status_code in (401, 403)


def test_django_admin_denies_staff_without_device(client, staff_user):
    """Sans appareil OTP, le login /admin/ ne passe pas (formulaire renvoyé)."""
    res = client.post(
        "/admin/login/",
        {"username": "admin", "password": "admin-pass-123", "next": "/admin/"},
    )
    assert res.status_code == 200  # reste sur le formulaire, pas de 302
    client.force_login(staff_user)
    res = client.get("/admin/")
    # OTPAdminSite.has_permission exige is_verified() -> renvoi vers le login.
    assert res.status_code == 302
    assert "/admin/login/" in res["Location"]


def test_django_admin_requires_otp_with_device(client, staff_user):
    device = staff_user.totpdevice_set.create(name="default", confirmed=True)
    # Sans otp_token : refus (formulaire renvoyé, pas de 302).
    res = client.post(
        "/admin/login/",
        {"username": "admin", "password": "admin-pass-123", "next": "/admin/"},
    )
    assert res.status_code == 200
    # Avec le code + l'appareil choisi : redirection vers l'index admin.
    res = client.post(
        "/admin/login/",
        {
            "username": "admin",
            "password": "admin-pass-123",
            "otp_device": device.persistent_id,
            "otp_token": _totp(device),
            "next": "/admin/",
        },
    )
    assert res.status_code == 302
    assert client.get("/admin/").status_code == 200


# ---------- IP réelle derrière proxy (axes) ----------


def test_axes_records_forwarded_ip(api_client, staff_user, settings):
    """Derrière Nginx, axes doit verrouiller l'IP du visiteur (X-Forwarded-For)."""
    from axes.models import AccessAttempt

    settings.AXES_CLIENT_IP_CALLABLE = "apps.core.security.client_ip"
    settings.AXES_IPWARE_PROXY_COUNT = 1
    api_client.post(
        "/api/auth/login/",
        {"username": "admin", "password": "wrong"},
        format="json",
        HTTP_X_FORWARDED_FOR="203.0.113.9",
    )
    assert AccessAttempt.objects.filter(ip_address="203.0.113.9").exists()


def test_axes_ignores_client_forged_xff(api_client, staff_user, settings):
    """Un X-Forwarded-For forgé par le client ne bypass pas le verrouillage :
    Nginx complète l'en-tête avec REMOTE_ADDR — le hop de droite, celui
    qu'utilise client_ip — est l'IP réelle, pas l'entrée forgée."""
    from axes.models import AccessAttempt

    settings.AXES_CLIENT_IP_CALLABLE = "apps.core.security.client_ip"
    settings.AXES_IPWARE_PROXY_COUNT = 1
    # Ce que Nginx transmet quand le client envoie XFF: "9.9.9.9" :
    # "9.9.9.9, <IP réelle>" — l'entrée forgée est en tête, la réelle à droite.
    api_client.post(
        "/api/auth/login/",
        {"username": "admin", "password": "wrong"},
        format="json",
        HTTP_X_FORWARDED_FOR="9.9.9.9, 198.51.100.23",
    )
    assert AccessAttempt.objects.filter(ip_address="198.51.100.23").exists()
    assert not AccessAttempt.objects.filter(ip_address="9.9.9.9").exists()


# ---------- Commande d'enrôlement hors ligne ----------


def test_enroll_totp_command(staff_user, monkeypatch):
    from io import StringIO

    from django.core.management import call_command

    out = StringIO()
    call_command("enroll_totp", "admin", "--no-input", stdout=out)
    device = staff_user.totpdevice_set.get()
    assert device.confirmed is False
    assert "otpauth://" in out.getvalue()

    codes = iter([_totp(device)])
    monkeypatch.setattr("getpass.getpass", lambda *_: next(codes))
    out = StringIO()
    call_command("enroll_totp", "admin", stdout=out)
    device.refresh_from_db()
    assert device.confirmed is True
    assert staff_user.staticdevice_set.exists()
