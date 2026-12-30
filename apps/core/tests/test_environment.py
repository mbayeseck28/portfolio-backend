import json
import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("port,tls,ssl", [(587, True, False), (465, False, True)])
def test_production_smtp_supports_resend_security_modes(port, tls, ssl):
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json; from config.settings import prod as s; "
            "print(json.dumps([s.EMAIL_HOST, s.EMAIL_PORT, s.EMAIL_USE_TLS, "
            "getattr(s, 'EMAIL_USE_SSL', None), s.EMAIL_HOST_USER, "
            "s.EMAIL_HOST_PASSWORD == 'example-not-a-real-key', s.DEFAULT_FROM_EMAIL]))",
        ],
        env={
            **os.environ,
            "ALLOWED_HOSTS": "example.com",
            "EMAIL_HOST": "smtp.resend.com",
            "EMAIL_PORT": str(port),
            "EMAIL_USE_TLS": str(tls),
            "EMAIL_USE_SSL": str(ssl),
            "EMAIL_HOST_USER": "resend",
            "EMAIL_HOST_PASSWORD": "example-not-a-real-key",
            "DEFAULT_FROM_EMAIL": "Portfolio <contact@example.com>",
        },
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == [
        "smtp.resend.com",
        port,
        tls,
        ssl,
        "resend",
        True,
        "Portfolio <contact@example.com>",
    ]


def test_runtime_settings_read_environment():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json; from config.settings import base as s; "
            "print(json.dumps([s.SESSION_COOKIE_AGE, s.AXES_FAILURE_LIMIT, "
            "s.AXES_COOLOFF_TIME, getattr(s, 'CSRF_TRUSTED_ORIGINS', [])]))",
        ],
        env={
            **os.environ,
            "SESSION_COOKIE_AGE": "900",
            "AXES_FAILURE_LIMIT": "4",
            "AXES_COOLOFF_TIME": "2",
            "CSRF_TRUSTED_ORIGINS": "https://example.com",
        },
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == [900, 4, 2, ["https://example.com"]]


def test_development_can_select_smtp_from_environment():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json; from config.settings import dev as s; "
            "print(json.dumps([s.EMAIL_BACKEND, getattr(s, 'EMAIL_HOST', ''), "
            "getattr(s, 'EMAIL_PORT', 25), getattr(s, 'EMAIL_USE_TLS', False)]))",
        ],
        env={
            **os.environ,
            "EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "EMAIL_HOST": "smtp.example.com",
            "EMAIL_PORT": "2525",
            "EMAIL_USE_TLS": "True",
        },
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == [
        "django.core.mail.backends.smtp.EmailBackend",
        "smtp.example.com",
        2525,
        True,
    ]
