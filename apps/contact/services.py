import logging

from django.utils import timezone

from apps.contact.models import ContactMessage
from apps.notifications.services import send_notification

logger = logging.getLogger(__name__)


def notify_contact(message: ContactMessage) -> None:
    """Notifie le propriétaire du site d'un nouveau message de contact.

    L'échec d'envoi d'e-mail ne doit jamais faire échouer la requête.
    """
    try:
        accepted = send_notification(
            subject=f"[Portfolio] {message.subject or 'Nouveau message'} — {message.name}",
            body=f"De : {message.name} <{message.email}>\n"
            f"Sujet : {message.subject or 'Nouveau message'}\n\n{message.message}",
            event="contact",
        )
        if accepted:
            ContactMessage.objects.filter(pk=message.pk).update(notification_sent_at=timezone.now())
        else:
            logger.warning("Notification de contact en attente (message_id=%s)", message.pk)
    except Exception:  # pragma: no cover - SMTP indisponible
        logger.exception("Échec d'envoi de la notification de contact")
