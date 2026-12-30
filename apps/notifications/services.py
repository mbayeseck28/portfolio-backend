import hashlib
import logging
from datetime import timedelta
from email.utils import parseaddr

from axes.helpers import get_client_ip_address
from django.conf import settings
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from apps.notifications.models import NotificationWindow
from apps.siteconfig.models import SiteSettings

logger = logging.getLogger(__name__)


def window_key(*parts):
    return hashlib.sha256("\x00".join(str(part) for part in parts).encode()).hexdigest()


def increment_window(key, seconds=None):
    now = timezone.now()
    seconds = settings.NOTIFICATION_WINDOW_SECONDS if seconds is None else seconds
    with transaction.atomic():
        window, _ = NotificationWindow.objects.select_for_update().get_or_create(key=key)
        if window.started_at <= now - timedelta(seconds=seconds):
            window.count = 0
            window.started_at = now
        window.count += 1
        window.save(update_fields=["count", "started_at"])
        return window.count


def send_notification(subject, body, *, event="notification"):
    try:
        site = SiteSettings.load()
        recipients = list(
            dict.fromkeys(
                address.strip()
                for address in settings.ADMIN_NOTIFICATION_EMAIL.split(",")
                if address.strip()
            )
        )
        if not recipients:
            recipients = [
                parseaddr(site.email if site and site.email else settings.DEFAULT_FROM_EMAIL)[1]
            ]
        for address in recipients:
            validate_email(address)
        label, title, intro = {
            "contact": (
                "Contact",
                "Un nouveau message pour vous.",
                "Un visiteur vous a écrit depuis le formulaire du portfolio.",
            ),
            "resume": (
                "CV",
                "Votre CV a été demandé.",
                "Une demande de téléchargement de votre CV a été reçue.",
            ),
            "security": (
                "Sécurité",
                "Deux échecs de connexion.",
                "Une série de tentatives de connexion nécessite votre attention.",
            ),
        }.get(
            event,
            (
                "Notification",
                "Du nouveau sur votre portfolio.",
                "Une notification vous est destinée.",
            ),
        )
        html = render_to_string(
            "notifications/email.html",
            {
                "brand": (site.name if site else "").strip() or "Portfolio",
                "subject": subject,
                "label": label,
                "title": title,
                "intro": intro,
                "body": body,
                "sent_at": timezone.now(),
            },
        )
        return (
            send_mail(
                subject=" ".join(subject.splitlines()),
                message=body,
                html_message=html,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipients,
                fail_silently=False,
            )
            > 0
        )
    except Exception as exc:
        logger.warning("Notification non envoyée (%s)", type(exc).__name__)
        return False


def record_login_failure(request, username):
    try:
        ip = get_client_ip_address(request)
        if increment_window(window_key("login", username, ip)) != 2:
            return
        if (
            increment_window(window_key("login-global"), seconds=3600)
            > settings.LOGIN_NOTIFICATION_MAX_PER_HOUR
        ):
            return
        account = " ".join(str(username).splitlines())[:150]
        send_notification(
            "[Portfolio] Alerte : deux échecs de connexion",
            f"Date (UTC) : {timezone.now().isoformat()}\n"
            f"Compte ciblé : {account}\nIP cliente : {ip}\n"
            "Deux échecs de connexion ont été observés pour ce compte et cette IP.\n"
            "Le verrouillage de sécurité reste indépendant de cette alerte.",
            event="security",
        )
    except Exception as exc:
        logger.warning("Notification de connexion indisponible (%s)", type(exc).__name__)


def reset_login_failures(request, username):
    try:
        ip = get_client_ip_address(request)
        NotificationWindow.objects.filter(key=window_key("login", username, ip)).delete()
    except Exception as exc:
        logger.warning("Compteur de notification indisponible (%s)", type(exc).__name__)


def notify_resume(request):
    try:
        ip = get_client_ip_address(request)
        if increment_window(window_key("resume", ip)) != 1:
            return
        if (
            increment_window(window_key("resume-global"), seconds=3600)
            > settings.RESUME_NOTIFICATION_MAX_PER_HOUR
        ):
            return
        send_notification(
            "[Portfolio] Demande de téléchargement du CV",
            f"Date (UTC) : {timezone.now().isoformat()}\n"
            "Le serveur a reçu une demande de téléchargement du CV.\n"
            "Cela ne garantit pas que le visiteur a enregistré le fichier.",
            event="resume",
        )
    except Exception as exc:
        logger.warning("Notification CV indisponible (%s)", type(exc).__name__)
