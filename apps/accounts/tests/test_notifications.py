from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import timezone
from django_otp.oath import totp

from apps.notifications.models import NotificationWindow

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def notification_settings(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.ADMIN_NOTIFICATION_EMAIL = "security@example.com"


def fail(client, username="admin", **headers):
    return client.post(
        "/api/auth/login/",
        {
            "username": username,
            "password": "wrong-test-password",
        },
        format="json",
        **headers,
    )


@pytest.mark.parametrize("path", ["/api/auth/login/", "/admin/login/"])
def test_second_password_failure_sends_one_alert(path, client, staff_user, mailoutbox):
    payload = {"username": "admin", "password": "wrong-test-password"}
    client.post(path, payload)
    assert len(mailoutbox) == 0
    client.post(path, payload)
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["security@example.com"]
    assert "connexion" in mailoutbox[0].subject.lower()
    assert "admin" in mailoutbox[0].body
    assert "127.0.0.1" in mailoutbox[0].body
    assert "wrong-test-password" not in mailoutbox[0].body
    assert "Date" in mailoutbox[0].body
    client.post(path, payload)
    assert len(mailoutbox) == 1


@pytest.mark.parametrize("path", ["/api/auth/login/", "/admin/login/"])
def test_non_staff_refusal_is_a_failed_backoffice_login(path, client, mailoutbox):
    get_user_model().objects.create_user(username="visitor", password="test-nonstaff-password")
    payload = {"username": "visitor", "password": "test-nonstaff-password"}
    client.post(path, payload)
    assert len(mailoutbox) == 0
    client.post(path, payload)
    assert len(mailoutbox) == 1


def test_failures_are_shared_between_api_and_django_admin(api_client, staff_user, mailoutbox):
    fail(api_client)
    api_client.post("/admin/login/", {"username": "admin", "password": "wrong-test-password"})
    assert len(mailoutbox) == 1


def test_api_invalid_otp_counts_as_failure(api_client, staff_user, mailoutbox):
    staff_user.totpdevice_set.create(name="default", confirmed=True)
    payload = {"username": "admin", "password": "admin-pass-123", "otp": "bad-otp"}
    api_client.post("/api/auth/login/", payload, format="json")
    assert len(mailoutbox) == 0
    api_client.post("/api/auth/login/", payload, format="json")
    assert len(mailoutbox) == 1
    assert "bad-otp" not in mailoutbox[0].body
    assert "admin-pass-123" not in mailoutbox[0].body


def test_django_invalid_otp_counts_as_failure(client, staff_user, mailoutbox):
    device = staff_user.totpdevice_set.create(name="default", confirmed=True)
    payload = {
        "username": "admin",
        "password": "admin-pass-123",
        "otp_device": device.persistent_id,
        "otp_token": "bad-otp",
    }
    client.post("/admin/login/", payload)
    assert len(mailoutbox) == 0
    client.post("/admin/login/", payload)
    assert len(mailoutbox) == 1
    assert "bad-otp" not in mailoutbox[0].body


def test_password_success_without_otp_does_not_reset_failures(api_client, staff_user, mailoutbox):
    staff_user.totpdevice_set.create(name="default", confirmed=True)
    fail(api_client)
    response = api_client.post(
        "/api/auth/login/",
        {
            "username": "admin",
            "password": "admin-pass-123",
        },
        format="json",
    )
    assert response.json()["otpRequired"] is True
    assert len(mailoutbox) == 0
    api_client.post(
        "/api/auth/login/",
        {
            "username": "admin",
            "password": "admin-pass-123",
            "otp": "bad-otp",
        },
        format="json",
    )
    assert len(mailoutbox) == 1


def test_successful_mfa_login_resets_counter(api_client, staff_user, mailoutbox):
    device = staff_user.totpdevice_set.create(name="default", confirmed=True)
    fail(api_client)
    response = api_client.post(
        "/api/auth/login/",
        {
            "username": "admin",
            "password": "admin-pass-123",
            "otp": str(totp(device.bin_key)).zfill(6),
        },
        format="json",
    )
    assert response.status_code == 200
    api_client.post("/api/auth/logout/")
    cache.clear()
    fail(api_client)
    assert len(mailoutbox) == 0
    fail(api_client)
    assert len(mailoutbox) == 1


def test_missing_otp_is_not_a_failed_attempt(client, staff_user, mailoutbox):
    staff_user.totpdevice_set.create(name="default", confirmed=True)
    for _ in range(2):
        client.post("/admin/login/", {"username": "admin", "password": "admin-pass-123"})
    assert len(mailoutbox) == 0
    fail(client)
    assert len(mailoutbox) == 0


def test_counter_survives_local_cache_clear(api_client, staff_user, mailoutbox):
    fail(api_client)
    cache.clear()
    fail(api_client)
    assert len(mailoutbox) == 1


def test_alert_window_expires(api_client, staff_user, mailoutbox):
    fail(api_client)
    fail(api_client)
    assert len(mailoutbox) == 1
    NotificationWindow.objects.update(started_at=timezone.now() - timedelta(hours=2))
    fail(api_client)
    assert len(mailoutbox) == 1
    fail(api_client)
    assert len(mailoutbox) == 2


def test_different_client_ips_do_not_share_counter(api_client, staff_user, mailoutbox):
    fail(api_client, REMOTE_ADDR="192.0.2.1")
    fail(api_client, REMOTE_ADDR="192.0.2.2")
    assert len(mailoutbox) == 0
    fail(api_client, REMOTE_ADDR="192.0.2.1")
    assert len(mailoutbox) == 1


def test_global_cap_prevents_alert_flood_for_random_usernames(api_client, settings, mailoutbox):
    settings.LOGIN_NOTIFICATION_MAX_PER_HOUR = 2
    for index in range(3):
        for _ in range(2):
            fail(api_client, username=f"unknown-{index}", REMOTE_ADDR=f"192.0.2.{index + 1}")
    assert len(mailoutbox) == 2


def test_hourly_cap_survives_a_short_pair_window(
    api_client, staff_user, mailoutbox, settings, monkeypatch
):
    settings.NOTIFICATION_WINDOW_SECONDS = 60
    settings.LOGIN_NOTIFICATION_MAX_PER_HOUR = 1
    fail(api_client)
    fail(api_client)
    assert len(mailoutbox) == 1
    later = timezone.now() + timedelta(seconds=120)
    monkeypatch.setattr(timezone, "now", lambda: later)
    fail(api_client)
    fail(api_client)
    assert len(mailoutbox) == 1


def test_alert_uses_trusted_proxy_ip(api_client, staff_user, mailoutbox, settings):
    settings.AXES_CLIENT_IP_CALLABLE = "apps.core.security.client_ip"
    settings.AXES_IPWARE_PROXY_COUNT = 1
    for _ in range(2):
        fail(api_client, HTTP_X_FORWARDED_FOR="9.9.9.9, 198.51.100.23")
    assert len(mailoutbox) == 1
    assert "198.51.100.23" in mailoutbox[0].body
    assert "9.9.9.9" not in mailoutbox[0].body


def test_failed_email_does_not_change_login_response(api_client, staff_user, monkeypatch):
    def unavailable(*args, **kwargs):
        raise OSError("SMTP indisponible")

    monkeypatch.setattr("django.core.mail.backends.locmem.EmailBackend.send_messages", unavailable)
    assert fail(api_client).status_code == 400
    assert fail(api_client).status_code == 400


def test_alert_does_not_change_axes_lockout(api_client, staff_user, mailoutbox):
    for _ in range(5):
        fail(api_client)
    cache.clear()
    assert fail(api_client).status_code == 429
    assert len(mailoutbox) == 1
