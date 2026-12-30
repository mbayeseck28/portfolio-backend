from django.conf import settings
from django.contrib.auth.signals import user_logged_in, user_login_failed

from apps.notifications.services import record_login_failure, reset_login_failures


def is_backoffice_login(request):
    return request is not None and request.path in (
        "/api/auth/login/",
        f"/{settings.ADMIN_URL.strip('/')}/login/",
    )


def on_login_failed(sender, credentials, request, **kwargs):
    if is_backoffice_login(request):
        record_login_failure(request, credentials.get("username", ""))


def on_login_success(sender, request, user, **kwargs):
    if is_backoffice_login(request):
        reset_login_failures(request, user.get_username())


def connect_receivers():
    user_login_failed.connect(on_login_failed, dispatch_uid="notifications.login_failed")
    user_logged_in.connect(on_login_success, dispatch_uid="notifications.login_success")
