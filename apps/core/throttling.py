from rest_framework.throttling import AnonRateThrottle


class ContactRateThrottle(AnonRateThrottle):
    """Soumissions du formulaire de contact."""

    scope = "contact"


class LoginRateThrottle(AnonRateThrottle):
    """Tentatives de connexion staff (force brute)."""

    scope = "login"


class ViewCountRateThrottle(AnonRateThrottle):
    """Incréments des compteurs de vues (projets/articles)."""

    scope = "views"
