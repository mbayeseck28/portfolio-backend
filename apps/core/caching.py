"""Cache HTTP pour les endpoints publics en lecture.

`Cache-Control: public, max-age=60` permet au navigateur (et à Nginx en
prod) de servir la réponse pendant 60 s ; `ConditionalGetMiddleware`
ajoute un ETag pour les revalidations 304 au-delà.
"""

from functools import wraps

from django.utils.cache import patch_vary_headers
from django.utils.decorators import method_decorator
from django.views.decorators.cache import patch_cache_control

PUBLIC_MAX_AGE = 60


def _cache_get_response(view_method):
    @wraps(view_method)
    def wrapper(request, *args, **kwargs):
        response = view_method(request, *args, **kwargs)
        if request.method == "GET":
            patch_cache_control(response, public=True, max_age=PUBLIC_MAX_AGE)
            # Le contenu varie avec la langue demandée (?lang= ou Accept-Language).
            patch_vary_headers(response, ["Accept-Language"])
        return response

    return wrapper


def public_read_cache(cls):
    """Ajoute Cache-Control: public sur les réponses GET d'une vue/viewset."""
    return method_decorator(_cache_get_response, name="dispatch")(cls)


# Préfixes d'API jamais mis en cache (données staff, session, OTP).
NO_STORE_PREFIXES = ("/api/admin/", "/api/auth/")


def no_store_private_api(get_response):
    """Cache-Control: no-store sur /api/admin/* et /api/auth/*."""

    def middleware(request):
        response = get_response(request)
        if request.path.startswith(NO_STORE_PREFIXES):
            response["Cache-Control"] = "no-store"
        return response

    return middleware
