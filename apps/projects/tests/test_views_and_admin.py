import pytest
from rest_framework.test import APIClient

from apps.projects.models import Project
from apps.projects.tests.factories import ProjectFactory
from apps.skills.models import Skill
from apps.skills.tests.factories import SkillFactory

pytestmark = pytest.mark.django_db


def test_view_count_once_per_session(api_client):
    project = ProjectFactory(id="p1", slug="p1-slug", views=10)
    for _ in range(3):
        res = api_client.post("/api/projects/p1-slug/view/")
        assert res.status_code == 200
    project.refresh_from_db()
    assert project.views == 11  # idempotent par session


def test_view_count_other_session(api_client):
    ProjectFactory(id="p1", slug="p1-slug")
    api_client.post("/api/projects/p1-slug/view/")
    APIClient().post("/api/projects/p1-slug/view/")
    assert Project.objects.get(id="p1").views == 2


def test_view_count_on_draft_is_404(api_client):
    ProjectFactory(slug="draft", published=False)
    assert api_client.post("/api/projects/draft/view/").status_code == 404


def test_article_view_count(api_client):
    from apps.blog.tests.factories import ArticleFactory

    ArticleFactory(slug="art")
    api_client.post("/api/articles/art/view/")
    api_client.post("/api/articles/art/view/")
    from apps.blog.models import Article

    assert Article.objects.get(slug="art").views == 1


# ---------- Admin CRUD ----------


def test_admin_endpoints_require_staff(api_client):
    for url in (
        "/api/admin/projects/",
        "/api/admin/skills/",
        "/api/admin/articles/",
        "/api/admin/experiences/",
        "/api/admin/educations/",
        "/api/admin/services/",
        "/api/admin/settings/",
        "/api/admin/analytics/",
    ):
        assert api_client.get(url).status_code == 403, url


def test_admin_project_crud(staff_client):
    react = SkillFactory(id="skill-react", name="React")
    res = staff_client.post(
        "/api/admin/projects/",
        {
            "id": "devstock",
            "slug": "devstock-slug",
            "category": "fullstack",
            "organization": "Dev'It",
            "titleFr": "Titre",
            "taglineFr": "tag",
            "summaryFr": "s",
            "contextFr": "c",
            "roleFr": "Dev",
            "architectureDescriptionFr": "a",
            "periodFr": "2024",
            "techStack": ["skill-react"],
            "accent": "#00e599",
        },
        format="json",
    )
    assert res.status_code == 201, res.json()
    assert Project.objects.get(id="devstock").tech_stack.first() == react

    res = staff_client.patch(
        "/api/admin/projects/devstock/", {"titleFr": "Nouveau titre"}, format="json"
    )
    assert res.status_code == 200
    assert Project.objects.get(id="devstock").title_fr == "Nouveau titre"

    res = staff_client.delete("/api/admin/projects/devstock/")
    assert res.status_code == 204


def test_admin_cannot_rename_project_pk(staff_client):
    ProjectFactory(id="devstock", slug="s")
    res = staff_client.patch("/api/admin/projects/devstock/", {"id": "autre"})
    assert res.status_code == 200
    assert Project.objects.filter(id="devstock").exists()


def test_admin_skill_crud(staff_client):
    react = SkillFactory(id="skill-react")
    res = staff_client.post(
        "/api/admin/skills/",
        {
            "id": "skill-ts",
            "name": "TypeScript",
            "category": "frontend",
            "categoryLabelFr": "Frontend",
            "descriptionFr": "Typage.",
            "relatedSkills": ["skill-react"],
        },
        format="json",
    )
    assert res.status_code == 201, res.json()
    assert react in Skill.objects.get(id="skill-ts").related_skills.all()


def test_admin_settings_patch_multipart(staff_client, tmp_path):
    from apps.siteconfig.tests.factories import SiteSettingsFactory

    SiteSettingsFactory()
    res = staff_client.patch(
        "/api/admin/settings/", {"heroTitleFr": "Nouveau hero"}, format="multipart"
    )
    assert res.status_code == 200, res.json()
    from apps.siteconfig.models import SiteSettings

    assert SiteSettings.objects.get().hero_title_fr == "Nouveau hero"


def test_analytics(staff_client):
    ProjectFactory(id="p1", views=50, published=True)
    ProjectFactory(id="p2", views=10, published=False)
    from apps.blog.tests.factories import ArticleFactory

    ArticleFactory(slug="a", views=20)
    from apps.contact.models import ContactMessage

    ContactMessage.objects.create(name="X", email="x@x.sn", message="hello there")
    res = staff_client.get("/api/admin/analytics/")
    assert res.status_code == 200
    data = res.json()
    assert data["totalViews"] == 80
    assert data["projectsCount"] == 2 and data["publishedProjects"] == 1
    assert data["unreadMessages"] == 1
    assert data["topProjects"][0]["id"] == "p1"
    assert len(data["recentMessages"]) == 1
