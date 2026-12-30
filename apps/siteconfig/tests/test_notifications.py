import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.contact.models import ContactMessage
from apps.siteconfig.tests.factories import SiteSettingsFactory

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def notification_settings(settings, tmp_path):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.ADMIN_NOTIFICATION_EMAIL = "alerts@example.com"
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def resume_site():
    return SiteSettingsFactory(
        email="public@example.com",
        resume=SimpleUploadedFile("resume.pdf", b"%PDF-1.4\nportfolio-test"),
        resume_file_name="CV.pdf",
    )


def test_contact_newlines_in_subject_do_not_drop_email(api_client, mailoutbox):
    SiteSettingsFactory()
    response = api_client.post(
        "/api/contact/",
        {
            "name": "Visitor",
            "email": "visitor@example.com",
            "subject": "Projet\nBonjour",
            "message": "Un message valide avec un sujet sur deux lignes.",
        },
        format="json",
    )
    assert response.status_code == 201
    assert len(mailoutbox) == 1
    assert "\n" not in mailoutbox[0].subject


def test_contact_uses_private_notification_recipient(api_client, mailoutbox):
    SiteSettingsFactory(email="public@example.com")
    response = api_client.post(
        "/api/contact/",
        {
            "name": "Visitor",
            "email": "visitor@example.com",
            "subject": "Projet",
            "message": "Bonjour, je souhaite discuter de mon projet.",
        },
        format="json",
    )
    assert response.status_code == 201
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["alerts@example.com"]
    assert "visitor@example.com" in mailoutbox[0].body
    assert ContactMessage.objects.count() == 1


def test_resume_streams_attachment_and_notifies(api_client, resume_site, mailoutbox):
    response = api_client.get("/api/resume/download/")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert 'attachment; filename="CV.pdf"' == response["Content-Disposition"]
    assert response["Cache-Control"] == "no-store"
    assert b"%PDF-1.4" in b"".join(response.streaming_content)
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["alerts@example.com"]
    assert "CV" in mailoutbox[0].subject
    assert "Date" in mailoutbox[0].body


def test_settings_direct_resume_link_uses_download_endpoint(api_client, resume_site):
    response = api_client.get("/api/settings/")
    assert response.json()["resumeUrl"] == "/api/resume/download/"


def test_resume_without_file_does_not_send_email(api_client, mailoutbox):
    SiteSettingsFactory()
    assert api_client.get("/api/resume/download/").status_code == 404
    assert len(mailoutbox) == 0


def test_resume_head_does_not_send_email(api_client, resume_site, mailoutbox):
    assert api_client.head("/api/resume/download/").status_code == 200
    assert len(mailoutbox) == 0


def test_resume_repeated_requests_only_notify_once(api_client, resume_site, mailoutbox):
    for _ in range(3):
        response = api_client.get("/api/resume/download/")
        assert response.status_code == 200
        response.close()
    assert len(mailoutbox) == 1


def test_resume_global_email_cap_does_not_block_downloads(
    api_client, resume_site, mailoutbox, settings
):
    settings.RESUME_NOTIFICATION_MAX_PER_HOUR = 2
    for suffix in range(1, 5):
        response = api_client.get("/api/resume/download/", REMOTE_ADDR=f"192.0.2.{suffix}")
        assert response.status_code == 200
        response.close()
    assert len(mailoutbox) == 2


def test_resume_ignores_forged_forwarded_ip_without_trusted_proxy(
    api_client, resume_site, mailoutbox
):
    for suffix in range(1, 4):
        response = api_client.get("/api/resume/download/", HTTP_X_FORWARDED_FOR=f"192.0.2.{suffix}")
        assert response.status_code == 200
        response.close()
    assert len(mailoutbox) == 1


def test_smtp_failure_does_not_block_contact_or_resume(api_client, resume_site, monkeypatch):
    def unavailable(*args, **kwargs):
        raise OSError("SMTP indisponible")

    monkeypatch.setattr("django.core.mail.backends.locmem.EmailBackend.send_messages", unavailable)
    response = api_client.post(
        "/api/contact/",
        {
            "name": "Visitor",
            "email": "visitor@example.com",
            "message": "Un message valide conserve en base malgre une panne SMTP.",
        },
        format="json",
    )
    assert response.status_code == 201
    assert ContactMessage.objects.count() == 1
    response = api_client.get("/api/resume/download/")
    assert response.status_code == 200
    response.close()
