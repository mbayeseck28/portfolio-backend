"""Tests du seeder de production : idempotence, dry-run, sécurité des données."""

import re
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.career.models import Education, Experience
from apps.projects.models import Project
from apps.siteconfig.models import SiteSettings
from apps.skills.models import Skill

pytestmark = pytest.mark.django_db

FIXTURE = (
    Path(__file__).resolve().parents[3] / "apps" / "core" / "fixtures" / "production_seed.json"
)
SEED_MEDIA = Path(__file__).resolve().parents[3] / "seed" / "media"


def run_seed(*args) -> str:
    out = StringIO()
    call_command(
        "seed_production",
        *args,
        data=str(FIXTURE),
        media_dir=str(SEED_MEDIA),
        stdout=out,
    )
    return out.getvalue()


def test_seed_production_is_idempotent():
    run_seed()
    counts = {
        "experiences": Experience.objects.count(),
        "educations": Education.objects.count(),
        "skills": Skill.objects.count(),
        "projects": Project.objects.count(),
    }
    report = run_seed()
    assert {
        "experiences": Experience.objects.count(),
        "educations": Education.objects.count(),
        "skills": Skill.objects.count(),
        "projects": Project.objects.count(),
    } == counts
    assert "créés" in report.lower()


def test_seed_production_dry_run_writes_nothing():
    run_seed("--dry-run")
    assert Experience.objects.count() == 0
    assert Education.objects.count() == 0
    assert Skill.objects.count() == 0
    assert Project.objects.count() == 0
    assert SiteSettings.objects.count() == 0


def test_seed_production_does_not_overwrite_modified_content():
    run_seed()
    experience = Experience.objects.get(
        organization="Volkeno", contract_type_fr__icontains="prestation"
    )
    experience.description_fr = "Modifié à la main dans l'admin."
    experience.save()
    run_seed()
    experience.refresh_from_db()
    assert experience.description_fr == "Modifié à la main dans l'admin."


def test_seed_production_overwrite_requires_flag():
    run_seed()
    experience = Experience.objects.get(
        organization="Volkeno", contract_type_fr__icontains="prestation"
    )
    experience.description_fr = "Contenu admin différent."
    experience.save()
    run_seed("--overwrite", "--no-input")
    experience.refresh_from_db()
    assert experience.description_fr != "Contenu admin différent."


def test_seed_production_never_touches_accounts():
    run_seed()
    from django.contrib.auth import get_user_model

    assert get_user_model().objects.count() == 0


def test_fixture_contains_no_sensitive_data():
    payload = FIXTURE.read_text(encoding="utf-8")
    assert re.search(r"(?i)password|secret|token|apikey|api[_-]?key", payload) is None
    # Pas de numéro de téléphone (8+ chiffres regroupés)
    assert re.search(r"(?<!\w)\+?(?:\d[ .()-]*){8,14}\d(?!\w)", payload) is None
    # Aucune adresse de visiteur : seuls les contacts publics autorisés
    emails = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", payload))
    assert emails <= {"seckm105@gmail.com"}


def test_seed_production_passes_check_content():
    run_seed()
    out = StringIO()
    call_command("check_content", stdout=out)
    assert "rien à compléter" in out.getvalue()


def test_seed_production_blocks_cv_with_phone(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    bad_cv = tmp_path / "cv.pdf"
    bad_cv.write_bytes(b"%PDF-1.4 phone +221 77 123 45 67")
    with pytest.raises(CommandError, match="téléphone|phone"):
        call_command(
            "seed_production",
            data=str(FIXTURE),
            media_dir=str(SEED_MEDIA),
            cv_fr_path=str(bad_cv),
        )
