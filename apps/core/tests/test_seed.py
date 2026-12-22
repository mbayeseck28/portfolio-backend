import json
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command

from apps.projects.models import Project
from apps.siteconfig.models import SiteSettings
from apps.skills.models import Skill

pytestmark = pytest.mark.django_db

DATA = Path(__file__).resolve().parents[3] / "seed" / "portfolio_data.json"


@pytest.fixture
def seed_media(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "mbaye_seck_portrait.webp").write_bytes(b"\x89fake-webp")
    return assets


def run_seed(media_dir) -> str:
    out = StringIO()
    call_command("seed_portfolio", data=str(DATA), media_dir=str(media_dir), stdout=out)
    return out.getvalue()


def test_seed_is_idempotent(seed_media):
    run_seed(seed_media)
    counts = (Project.objects.count(), Skill.objects.count())
    report = run_seed(seed_media)
    assert (Project.objects.count(), Skill.objects.count()) == counts
    assert "0 créés" in report


def test_seed_populates_models(seed_media):
    run_seed(seed_media)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    assert Skill.objects.count() == len(data["techStack"])
    assert Project.objects.count() == len(data["projects"])
    devstock = Project.objects.get(id="devstock")
    assert devstock.slug == "devstock-inventory-platform"
    assert devstock.tech_stack.filter(pk="skill-react").exists()
    assert SiteSettings.objects.get(pk=1).name == data["personalInfo"]["name"]


def test_seed_reports_discrepancies(seed_media):
    report = run_seed(seed_media)
    assert "associatedProjects" in report
    # skill-react hérite de 'redflow' mais redflow.techStack ne contient pas React
    assert "-redflow" in report


def test_seed_reports_unresolved_alias(seed_media, tmp_path):
    bad = json.loads(DATA.read_text(encoding="utf-8"))
    bad["projects"][0]["techStack"] = ["Technologie Inconnue"]
    bad_file = tmp_path / "bad.json"
    bad_file.write_text(json.dumps(bad), encoding="utf-8")
    out = StringIO()
    call_command("seed_portfolio", data=str(bad_file), media_dir=str(seed_media), stdout=out)
    assert "Technologie Inconnue" in out.getvalue()
