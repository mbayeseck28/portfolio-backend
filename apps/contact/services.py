import logging

from django.conf import settings
from django.core.mail import send_mail

from apps.contact.models import ContactMessage

logger = logging.getLogger(__name__)


def notify_contact(message: ContactMessage) -> None:
    """Notifie le propriétaire du site d'un nouveau message de contact.

    L'échec d'envoi d'e-mail ne doit jamais faire échouer la requête.
    """
    from apps.siteconfig.models import SiteSettings

    site = SiteSettings.load()
    recipient = site.email if site and site.email else settings.DEFAULT_FROM_EMAIL
    try:
        send_mail(
            subject=f"[Portfolio] {message.subject or 'Nouveau message'} — {message.name}",
            message=f"De : {message.name} <{message.email}>\n\n{message.message}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=True,
        )
    except Exception:  # pragma: no cover - SMTP indisponible
        logger.exception("Échec d'envoi de la notification de contact")
