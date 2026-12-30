import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.notifications.services import send_notification
from apps.siteconfig.tests.factories import SiteSettingsFactory

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def email_settings(settings, tmp_path):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.ADMIN_NOTIFICATION_EMAIL = "alerts@example.com"
    settings.MEDIA_ROOT = tmp_path


@pytest.mark.parametrize("event", ["contact", "resume", "security"])
def test_multiple_recipients_are_split_and_deduplicated(event, settings, mailoutbox):
    settings.ADMIN_NOTIFICATION_EMAIL = (
        " first@example.com, second@example.com,first@example.com, , "
    )
    assert send_notification("Notification", "Un message de test.", event=event) is True
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["first@example.com", "second@example.com"]


@pytest.mark.parametrize(
    "value",
    [
        "invalid-address",
        "first@example.com,invalid-address",
        "first@example.com\nBcc: second@example.com",
    ],
)
def test_invalid_recipient_configuration_does_not_send(value, settings, mailoutbox):
    settings.ADMIN_NOTIFICATION_EMAIL = value
    assert send_notification("Notification", "Un message de test.") is False
    assert len(mailoutbox) == 0


def test_empty_recipient_list_uses_site_email(settings, mailoutbox):
    settings.ADMIN_NOTIFICATION_EMAIL = " , , "
    SiteSettingsFactory(email="owner@example.com")
    assert send_notification("Notification", "Un message de test.") is True
    assert mailoutbox[0].to == ["owner@example.com"]


def html_part(message):
    assert len(message.alternatives) == 1
    alternative = message.alternatives[0]
    assert alternative.mimetype == "text/html"
    assert message.body.strip()
    mime = message.message()
    assert mime.get_content_type() == "multipart/alternative"
    assert [part.get_content_type() for part in mime.get_payload()] == ["text/plain", "text/html"]
    return alternative.content


@pytest.mark.parametrize("event", ["contact", "resume", "security"])
def test_each_notification_sends_html_and_plain_text(event, api_client, mailoutbox):
    SiteSettingsFactory(
        name="Portfolio Studio",
        email="public@example.com",
        resume=SimpleUploadedFile("cv.pdf", b"%PDF-1.4\nemail-test"),
    )
    if event == "contact":
        response = api_client.post(
            "/api/contact/",
            {
                "name": "Visitor",
                "email": "visitor@example.com",
                "subject": "Projet mobile",
                "message": "Bonjour, discutons de ce projet mobile.",
            },
            format="json",
        )
        assert response.status_code == 201
        expected = "Projet mobile"
    elif event == "resume":
        response = api_client.get("/api/resume/download/")
        assert response.status_code == 200
        response.close()
        expected = "CV"
    else:
        for _ in range(2):
            api_client.post(
                "/api/auth/login/",
                {
                    "username": "test-account",
                    "password": "private-password-not-for-email",
                },
                format="json",
            )
        expected = "test-account"

    assert len(mailoutbox) == 1
    message = mailoutbox[0]
    html = html_part(message)
    assert message.to == ["alerts@example.com"]
    assert expected in message.body and expected in html
    assert "Portfolio Studio" in html
    assert '<html lang="fr"' in html
    assert "<h1" in html
    assert "Notification automatique" in html
    assert "private-password-not-for-email" not in html


def test_contact_content_and_brand_are_escaped(api_client, mailoutbox):
    SiteSettingsFactory(name="Portfolio <Studio>")
    payload = {
        "name": "Visitor <em>Test</em>",
        "email": "visitor@example.com",
        "subject": "Projet <b>mobile</b>",
        "message": "<script>alert('x')</script>\nBonjour & merci.",
    }
    assert api_client.post("/api/contact/", payload, format="json").status_code == 201
    html = html_part(mailoutbox[0])
    assert "<script>" not in html
    assert "<em>Test</em>" not in html
    assert "<b>mobile</b>" not in html
    assert "&lt;script&gt;" in html
    assert "Portfolio &lt;Studio&gt;" in html
    assert "Bonjour &amp; merci." in html
    assert payload["message"] in mailoutbox[0].body


def test_template_remains_available_before_site_is_seeded(mailoutbox):
    assert (
        send_notification("Test notification", "Message de test sans paramètres du site.") is True
    )
    html = html_part(mailoutbox[0])
    assert "Portfolio" in html
    assert "Message de test sans paramètres du site." in html


def test_html_security_email_does_not_interpret_account_as_markup(api_client, mailoutbox):
    for _ in range(2):
        api_client.post(
            "/api/auth/login/",
            {
                "username": "<b>unknown</b>",
                "password": "never-include-this-password",
            },
            format="json",
        )
    html = html_part(mailoutbox[0])
    assert "<b>unknown</b>" not in html
    assert "&lt;b&gt;unknown&lt;/b&gt;" in html
    assert "never-include-this-password" not in html
