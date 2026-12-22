"""Compteur de vues idempotent par session (projets et articles)."""

from django.db.models import F


def register_view(request, obj, session_key: str) -> bool:
    """Incrémente `obj.views` une seule fois par session. Renvoie True si incrémenté."""
    seen = request.session.setdefault(session_key, [])
    slug = obj.slug
    if slug in seen:
        return False
    type(obj).objects.filter(pk=obj.pk).update(views=F("views") + 1)
    obj.refresh_from_db(fields=["views"])
    seen.append(slug)
    request.session.modified = True
    return True
