"""Résolution de l'IP cliente derrière un reverse proxy pour django-axes."""

from django.conf import settings


def client_ip(request) -> str | None:
    """IP réelle du visiteur pour django-axes.

    `X-Forwarded-For` liste « client, proxy1, …, proxyN » et REMOTE_ADDR
    est le dernier proxy : le client est le hop juste avant les
    `AXES_IPWARE_PROXY_COUNT` proxies de confiance (1 = Nginx seul,
    2 = Cloudflare + Nginx). Sans en-tête : REMOTE_ADDR.
    """
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if not forwarded:
        return request.META.get("REMOTE_ADDR")
    hops = [ip.strip() for ip in forwarded.split(",") if ip.strip()]
    trusted = getattr(settings, "AXES_IPWARE_PROXY_COUNT", 1) or 0
    return hops[max(0, len(hops) - trusted)]
