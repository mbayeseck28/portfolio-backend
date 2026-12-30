"""Paramètres de production (Nginx + Gunicorn + PostgreSQL)."""

# ruff: noqa: F403, F405
from .base import *

DEBUG = False  # jamais de DEBUG en prod, quelle que soit la valeur du .env
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_CREDENTIALS = True

# Nginx termine TLS et proxy_pass vers Gunicorn.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# Comptage correct des IP clientes derrière le reverse proxy Nginx
# (utilisé par les throttles DRF : 1 seul proxy devant l'app).
REST_FRAMEWORK["NUM_PROXIES"] = env.int("NUM_PROXIES", default=1)

# django-axes : IP réelle du visiteur lue dans X-Forwarded-For.
# AXES_PROXY_COUNT = nombre de proxies de confiance (1 = Nginx seul,
# 2 = Cloudflare + Nginx). Sans cette config, axes verrait 127.0.0.1.
AXES_CLIENT_IP_CALLABLE = "apps.core.security.client_ip"
AXES_IPWARE_PROXY_COUNT = env.int("AXES_PROXY_COUNT", default=1)

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
