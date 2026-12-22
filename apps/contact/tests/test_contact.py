import pytest
from django.core import mail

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
