"""Sélection de la langue de contenu via ?lang=fr|en (repli FR)."""

from django.conf import settings
from django.utils import translation

SUPPORTED = {code for code, _ in settings.LANGUAGES}


class ApiLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = request.GET.get("lang", "")
        if lang not in SUPPORTED:
            lang = settings.MODELTRANSLATION_DEFAULT_LANGUAGE
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
        response = self.get_response(request)
        translation.deactivate()
        return response


# CSP côté Django : le site public est couvert par Nginx (include
# nginx-csp.conf) ; ce middleware couvre ce que Django sert directement.
CSP_ADMIN = (
    # L'admin Django utilise des scripts inline (focus du login, widgets,
    # prepopulated fields) — unsafe-inline exigé ici, confiné à /admin/.
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    "script-src 'self' 'unsafe-inline'; font-src 'self'; connect-src 'self'; "
    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'"
)
CSP_API = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.admin_prefix = "/" + settings.ADMIN_URL.lstrip("/")

    def __call__(self, request):
        response = self.get_response(request)
        if "Content-Security-Policy" not in response:
            response["Content-Security-Policy"] = (
                CSP_ADMIN if request.path.startswith(self.admin_prefix) else CSP_API
            )
        return response
