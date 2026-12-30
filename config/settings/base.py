"""Paramètres communs (dev + prod) du backend portfolio."""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "modeltranslation",  # avant django.contrib.admin (champs traduits dans l'admin)
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "axes",
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "apps.core",
    "apps.siteconfig",
    "apps.skills",
    "apps.projects",
    "apps.career",
    "apps.blog",
    "apps.contact",
    "apps.accounts",
    "apps.analytics",
    "apps.notifications",
    "django_cleanup.apps.CleanupConfig",  # supprime l'ancien fichier au remplacement/suppression
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.http.ConditionalGetMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.ApiLanguageMiddleware",
    "apps.core.caching.no_store_private_api",
    "apps.core.middleware.ContentSecurityPolicyMiddleware",
    "axes.middleware.AxesMiddleware",  # en dernier : verrouillage force brute
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default=f"sqlite:///{(BASE_DIR / 'db.sqlite3').as_posix()}",
    )
}

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # bloque avant auth si compte verrouillé
    "django.contrib.auth.backends.ModelBackend",
]

# Verrouillage anti force brute par compte + IP (throttle DRF = 1re ligne, axes = 2e)
AXES_FAILURE_LIMIT = env.int("AXES_FAILURE_LIMIT", default=5)
AXES_COOLOFF_TIME = env.int("AXES_COOLOFF_TIME", default=1)  # heures
AXES_LOCKOUT_PARAMETERS = ["username", "ip_address"]
AXES_RESET_ON_SUCCESS = True

# Session : expiration après 30 min d'inactivité (glissante à chaque requête).
# Rotation de clé native à la connexion via django.contrib.auth.login().
SESSION_COOKIE_AGE = env.int("SESSION_COOKIE_AGE", default=1800)
SESSION_SAVE_EVERY_REQUEST = True

# URL de l'admin Django (obscurcissable en prod via .env : ADMIN_URL=gestion-x9k/)
ADMIN_URL = env("ADMIN_URL", default="admin/")
ADMIN_NOTIFICATION_EMAIL = env("ADMIN_NOTIFICATION_EMAIL", default="").strip()
NOTIFICATION_WINDOW_SECONDS = env.int("NOTIFICATION_WINDOW_SECONDS", default=3600)
RESUME_NOTIFICATION_MAX_PER_HOUR = env.int("RESUME_NOTIFICATION_MAX_PER_HOUR", default=10)
LOGIN_NOTIFICATION_MAX_PER_HOUR = env.int("LOGIN_NOTIFICATION_MAX_PER_HOUR", default=10)
EMAIL_TIMEOUT = env.int("EMAIL_TIMEOUT", default=10)

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalisation : contenu FR par défaut, EN partout (?lang=fr|en)
LANGUAGE_CODE = "fr"
LANGUAGES = [("fr", "Français"), ("en", "English")]
USE_I18N = True
MODELTRANSLATION_DEFAULT_LANGUAGE = "fr"
MODELTRANSLATION_FALLBACK_LANGUAGES = {"default": ("fr",)}

TIME_ZONE = "Africa/Dakar"
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    # Tout est staff par défaut ; les routes publiques sont ouvertes explicitement.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAdminUser"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardPagination",
    "PAGE_SIZE": 9,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": [
        "djangorestframework_camel_case.render.CamelCaseJSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "djangorestframework_camel_case.parser.CamelCaseJSONParser",
        "djangorestframework_camel_case.parser.CamelCaseFormParser",
        "djangorestframework_camel_case.parser.CamelCaseMultiPartParser",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "contact": "5/day",
        "login": "5/min",
        "views": "60/hour",
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Portfolio API",
    "DESCRIPTION": "API publique et back-office du portfolio.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "CAMELIZE_NAMES": True,
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.contrib.djangorestframework_camel_case.camelize_serializer_fields"
    ],
    "ENUM_NAME_OVERRIDES": {
        "ProjectCategoryEnum": "apps.projects.models.Project.Category",
        "SkillCategoryEnum": "apps.skills.models.Skill.Category",
        "EducationKindEnum": "apps.career.models.Education.Kind",
        "AvailabilityStatusEnum": "apps.siteconfig.models.SiteSettings.Availability",
    },
}

# Uploads
IMAGE_MAX_BYTES = 5 * 1024 * 1024  # 5 Mo
IMAGE_MAX_DIMENSION = 1600
IMAGE_WEBP_QUALITY = 80
