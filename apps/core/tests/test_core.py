import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import translation
from PIL import Image
from rest_framework.test import APIRequestFactory

from apps.core.images import image_to_webp
from apps.core.pagination import StandardPagination
from apps.core.permissions import IsStaffUser, ReadOnlyOrStaff


def png_bytes(size=(2400, 1800), color=(255, 0, 0)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


def test_image_is_converted_to_webp_and_resized():
    source = SimpleUploadedFile("capture.png", png_bytes(), content_type="image/png")
    converted = image_to_webp(source)
    assert converted.name.endswith(".webp")
    with Image.open(converted) as img:
        assert img.format == "WEBP"
        assert max(img.size) <= 1600


def test_pagination_caps_page_size():
    assert StandardPagination.max_page_size == 50
    assert StandardPagination.page_size_query_param == "page_size"


@pytest.mark.parametrize("perm", [IsStaffUser(), ReadOnlyOrStaff()])
def test_anonymous_cannot_write(perm):
    from django.contrib.auth.models import AnonymousUser

    request = APIRequestFactory().post("/api/whatever/", {})
    request.user = AnonymousUser()
    assert perm.has_permission(request, view=None) is False


def test_readonly_allows_safe_methods_for_anonymous():
    from django.contrib.auth.models import AnonymousUser

    request = APIRequestFactory().get("/api/whatever/")
    request.user = AnonymousUser()
    assert ReadOnlyOrStaff().has_permission(request, view=None) is True


def _run_middleware(path):
    from django.http import HttpResponse

    from apps.core.middleware import ApiLanguageMiddleware

    captured = {}

    def view(request):
        captured["lang"] = translation.get_language()
        return HttpResponse()

    ApiLanguageMiddleware(view)(APIRequestFactory().get(path))
    return captured["lang"]


def test_language_middleware_defaults_to_french():
    assert _run_middleware("/api/") == "fr"
    assert _run_middleware("/api/?lang=de") == "fr"


def test_language_middleware_activates_requested_lang():
    assert _run_middleware("/api/?lang=en") == "en"
    # Le middleware désactive après la réponse.
    assert translation.get_language() == "fr"
