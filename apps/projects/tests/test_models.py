import pytest
from django.utils import translation

from apps.blog.models import Article
from apps.projects.models import Project
from apps.skills.models import Skill


@pytest.mark.django_db
def test_project_slug_is_generated_and_skill_m2m():
    react = Skill.objects.create(
        id="skill-react",
        name="React",
        category="frontend",
        category_label="Frontend",
        description="UI",
    )
    project = Project.objects.create(
        id="devstock",
        title="DevStock — Plateforme",
        tagline="tag",
        category="fullstack",
        organization="Dev'It",
        period="Contexte",
        summary="s",
        context="c",
        role="Dev",
        architecture_description="a",
    )
    project.tech_stack.add(react)
    assert project.slug == "devstock-plateforme"
    assert list(react.projects.values_list("id", flat=True)) == ["devstock"]


@pytest.mark.django_db
def test_translation_fallback_to_french():
    project = Project.objects.create(
        id="p1",
        title="Titre FR",
        tagline="tag",
        category="web",
        organization="Org",
        period="2024",
        summary="Résumé FR",
        context="c",
        role="Dev",
        architecture_description="a",
        title_en="English title",
    )
    with translation.override("en"):
        project.refresh_from_db()
        assert project.title == "English title"  # traduction utilisée
        assert project.summary == "Résumé FR"  # repli FR sur champ EN vide
    with translation.override("fr"):
        project.refresh_from_db()
        assert project.title == "Titre FR"


@pytest.mark.django_db
def test_article_read_time_and_slug():
    article = Article.objects.create(
        title="Mon article",
        summary="s",
        category="Archi",
        published_at="2026-11-01",
        content=" ".join(["mot"] * 450),
    )
    assert article.slug == "mon-article"
    assert article.read_time_minutes == 2
