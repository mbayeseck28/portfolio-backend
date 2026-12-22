import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.siteconfig.tests.factories import SiteSettingsFactory

pytestmark = pytest.mark.django_db


def test_check_content_fails_on_placeholder():
    SiteSettingsFactory(biography="[À COMPLÉTER]")
    with pytest.raises(CommandError, match="compléter"):
        call_command("check_content")


def test_check_content_fails_on_empty_required_field():
    SiteSettingsFactory(email="")
    with pytest.raises(CommandError):
        call_command("check_content")


def test_check_content_passes_when_complete():
    SiteSettingsFactory()
    call_command("check_content")
