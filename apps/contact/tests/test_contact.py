import pytest
from django.core import mail
from django.core.mail.backends.locmem import EmailBackend
from django.core.management import call_command
from django.db import connection

from apps.contact.models import ContactMessage
from apps.siteconfig.tests.factories import SiteSettingsFactory

pytestmark = pytest.mark.django_db

PAYLOAD = {
    "name": "Mamadou Diop",
    "email": "m.diop@example.sn",
    "subject": "Opportunité",
    "message": "Bonjour, un projet à discuter.",
}


def test_contact_creates_message_and_notifies(api_client):
    SiteSettingsFactory(email="seckm105@gmail.com")
    res = api_client.post("/api/contact/", PAYLOAD, format="json")
    assert res.status_code == 201
    msg = ContactMessage.objects.get()
    assert msg.name == "Mamadou Diop" and msg.read is False
    assert len(mail.outbox) == 1
    assert "seckm105@gmail.com" in mail.outbox[0].to


@pytest.mark.django_db(transaction=True)
def test_contact_is_committed_before_smtp_and_tracks_acceptance(
    api_client, mailoutbox, monkeypatch
):
    original_send = EmailBackend.send_messages
    saved_ids = []

    def inspect_persistence(backend, messages):
        assert connection.get_autocommit() is True
        persisted = ContactMessage.objects.get()
        saved_ids.append(persisted.pk)
        return original_send(backend, messages)

    monkeypatch.setattr(EmailBackend, "send_messages", inspect_persistence)
    response = api_client.post("/api/contact/", {**PAYLOAD, "website": ""}, format="json")
    assert response.status_code == 201
    message = ContactMessage.objects.get()
    assert saved_ids == [message.pk]
    assert getattr(message, "notification_sent_at", None) is not None
    assert len(mailoutbox) == 1


def test_contact_smtp_failure_preserves_pending_message(api_client, monkeypatch, caplog):
    def unavailable(*args, **kwargs):
        raise OSError("SMTP unavailable")

    monkeypatch.setattr(EmailBackend, "send_messages", unavailable)
    response = api_client.post("/api/contact/", PAYLOAD, format="json")
    assert response.status_code == 201
    message = ContactMessage.objects.get()
    assert "notification_sent_at" in {field.name for field in message._meta.fields}
    assert message.notification_sent_at is None
    assert message.read is False
    assert response.json()["ok"] is True
    assert "reçu" in response.json().get("detail", "")
    assert "en attente" in caplog.text
    assert f"message_id={message.pk}" in caplog.text


def test_sendtestemail_uses_configured_sender_and_memory_backend(settings, mailoutbox):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "Portfolio <contact@example.com>"
    call_command("sendtestemail", "recipient@example.com")
    assert len(mailoutbox) == 1
    assert mailoutbox[0].from_email == settings.DEFAULT_FROM_EMAIL
    assert mailoutbox[0].to == ["recipient@example.com"]


def test_contact_honeypot_fakes_success(api_client):
    res = api_client.post("/api/contact/", {**PAYLOAD, "website": "spam"}, format="json")
    assert res.status_code == 201
    assert ContactMessage.objects.count() == 0
    assert len(mail.outbox) == 0


def test_contact_validates_message(api_client):
    res = api_client.post("/api/contact/", {**PAYLOAD, "message": "hey"}, format="json")
    assert res.status_code == 400


def test_contact_is_throttled(api_client):
    for _ in range(5):
        assert api_client.post("/api/contact/", PAYLOAD, format="json").status_code == 201
    assert api_client.post("/api/contact/", PAYLOAD, format="json").status_code == 429


def test_messages_never_publicly_readable(api_client):
    assert api_client.get("/api/admin/messages/").status_code == 403


def test_admin_can_list_and_mark_read(staff_client):
    ContactMessage.objects.create(name="A", email="a@x.sn", message="hello world")
    res = staff_client.get("/api/admin/messages/")
    assert res.status_code == 200
    msg_id = res.json()["results"][0]["id"]
    res = staff_client.patch(f"/api/admin/messages/{msg_id}/", {"read": True})
    assert res.status_code == 200
    assert ContactMessage.objects.get(pk=msg_id).read is True
    res = staff_client.get("/api/admin/messages/?read=true")
    assert len(res.json()["results"]) == 1
