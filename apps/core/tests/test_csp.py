"""CSP émise par Django : stricte pour l'API, adaptée à l'admin (/admin/)."""

import pytest


@pytest.mark.django_db
def test_admin_login_gets_admin_csp(client):
    """L'admin Django a besoin de scripts inline (focus, widgets) : CSP
    dédiée — script-src 'unsafe-inline' — qui n'affaiblit JAMAIS le site
    public (couvert par Nginx, pas par ce middleware)."""
    res = client.get("/admin/login/")
    csp = res.headers.get("Content-Security-Policy", "")
    assert "script-src 'self' 'unsafe-inline'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "object-src 'none'" in csp


@pytest.mark.django_db
def test_api_gets_locked_down_csp(client):
    """Les réponses JSON n'ont aucun besoin de scripts : CSP maximale."""
    res = client.get("/api/health/")
    csp = res.headers.get("Content-Security-Policy", "")
    assert "default-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
