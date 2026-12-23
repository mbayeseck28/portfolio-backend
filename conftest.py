import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(username="admin", password="admin-pass-123", is_staff=True)


@pytest.fixture
def staff_client(api_client, staff_user) -> APIClient:
    from apps.core.permissions import OTP_SESSION_KEY

    api_client.force_authenticate(user=staff_user)
    session = api_client.session
    session[OTP_SESSION_KEY] = True
    session.save()
    return api_client


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()
    yield
