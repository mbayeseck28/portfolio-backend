import pytest

from apps.blog.tests.factories import ArticleFactory
from apps.career.tests.factories import EducationFactory, ExperienceFactory
from apps.projects.tests.factories import ProjectFactory, ProjectImageFactory
from apps.siteconfig.tests.factories import (
    PrincipleFactory,
    ServiceFactory,
    SiteSettingsFactory,
    TestimonialFactory,
)
from apps.skills.tests.factories import SkillFactory

pytestmark = pytest.mark.django_db


# ---------- Settings ----------


def test_settings_is_a_single_object_without_secret(api_client):
    SiteSettingsFactory()
    res = api_client.get("/api/settings/")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "Mbaye Seck"
    assert data["availabilityStatus"] == "available"
    assert "portraitUrl" in data and "resumeUrl" in data
    assert "adminPassword" not in data


def test_settings_empty_returns_404(api_client):
    assert api_client.get("/api/settings/").status_code == 404


# ---------- Projects ----------


def test_projects_list_published_only_and_camelcase(api_client):
    ProjectFactory(id="pub", title="Projet public")
    ProjectFactory(id="draft", title="Brouillon", published=False)
    res = api_client.get("/api/projects/")
    assert res.status_code == 200
    results = res.json()["results"]
    assert [p["id"] for p in results] == ["pub"]
    assert "hasCaseStudy" in results[0] and "techStack" in results[0]
    assert "coverImage" in results[0]


def test_projects_filters(api_client):
    ProjectFactory(id="a", category="fullstack", featured=True)
    ProjectFactory(id="b", category="mobile")
    assert len(api_client.get("/api/projects/?category=mobile").json()["results"]) == 1
    assert len(api_client.get("/api/projects/?featured=true").json()["results"]) == 1
    assert api_client.get("/api/projects/?category=all").json()["results"] == []


def test_projects_search(api_client):
    ProjectFactory(id="a", title="DevStock inventaire")
    ProjectFactory(id="b", title="Autre")
    res = api_client.get("/api/projects/?q=inventaire")
    assert [p["id"] for p in res.json()["results"]] == ["a"]


def test_projects_pagination(api_client):
    ProjectFactory.create_batch(4)
    res = api_client.get("/api/projects/?page_size=2&page=2")
    data = res.json()
    assert data["count"] == 4 and len(data["results"]) == 2
    res = api_client.get("/api/projects/?page_size=999")
    assert len(res.json()["results"]) == 4  # page_size plafonné à 50


def test_project_detail_by_slug_and_draft_404(api_client):
    p = ProjectFactory(id="devstock", slug="devstock-slug", title="DevStock")
    draft = ProjectFactory(id="x", slug="draft-slug", published=False)
    res = api_client.get("/api/projects/devstock-slug/")
    assert res.status_code == 200
    body = res.json()
    assert body["id"] == "devstock" and "architectureNodes" in body
    assert api_client.get(f"/api/projects/{draft.slug}/").status_code == 404
    assert api_client.get(f"/api/projects/{p.id}/").status_code == 404  # lookup=slug


def test_projects_list_no_n_plus_1(api_client, django_assert_num_queries):
    for p in ProjectFactory.create_batch(5):
        ProjectImageFactory(project=p)
    with django_assert_num_queries(4):  # count + projets + 2 prefetch
        res = api_client.get("/api/projects/")
        assert res.status_code == 200
        res.json()


# ---------- Skills ----------


def test_skills_associated_projects_and_related(api_client):
    react = SkillFactory(id="skill-react", name="React")
    ts = SkillFactory(id="skill-ts", name="TypeScript")
    react.related_skills.add(ts)
    project = ProjectFactory(id="devstock", slug="devstock-slug")
    project.tech_stack.add(react)

    res = api_client.get("/api/skills/")
    data = {s["id"]: s for s in res.json()["results"]}
    assert data["skill-react"]["relatedSkills"] == ["TypeScript"]
    assert set(data["skill-react"]["associatedProjects"]) == {"devstock", "devstock-slug"}
    assert data["skill-react"]["categoryLabel"] == "Frontend"


def test_skills_category_filter(api_client):
    SkillFactory(id="a", category="frontend")
    SkillFactory(id="b", category="devops")
    res = api_client.get("/api/skills/?category=devops")
    assert [s["id"] for s in res.json()["results"]] == ["b"]


# ---------- Career ----------


def test_experiences_list(api_client):
    ExperienceFactory(organization="Volkeno", order=1)
    res = api_client.get("/api/experiences/")
    exp = res.json()["results"][0]
    assert exp["organization"] == "Volkeno"
    assert exp["period"] == "Dates à compléter"
    assert exp["startDate"] is None


def test_educations_list(api_client):
    EducationFactory(institution="UNIPRO", kind="degree")
    res = api_client.get("/api/educations/")
    edu = res.json()["results"][0]
    assert edu["institution"] == "UNIPRO" and edu["kind"] == "degree"


# ---------- Blog ----------


def test_articles_list_and_detail(api_client):
    ArticleFactory(slug="api-resiliente", title="API Résiliente")
    res = api_client.get("/api/articles/")
    art = res.json()["results"][0]
    assert art["slug"] == "api-resiliente"
    assert art["readTime"].endswith("de lecture")
    assert art["date"] == "Novembre 2026"
    assert "content" not in art

    res = api_client.get("/api/articles/api-resiliente/")
    assert res.status_code == 200 and "content" in res.json()


def test_article_search_and_draft_hidden(api_client):
    ArticleFactory(slug="a", title="Offline-first mobile")
    ArticleFactory(slug="b", title="Brouillon", published=False)
    assert len(api_client.get("/api/articles/?q=offline").json()["results"]) == 1
    assert api_client.get("/api/articles/b/").status_code == 404


# ---------- Services / testimonials / principles ----------


def test_services_testimonials_principles(api_client):
    ServiceFactory(slug="svc-web", title="Web app")
    TestimonialFactory(author="Mamadou")
    PrincipleFactory(number="01")
    assert api_client.get("/api/services/").json()["results"][0]["id"] == "svc-web"
    assert api_client.get("/api/testimonials/").json()["results"][0]["author"] == "Mamadou"
    assert api_client.get("/api/principles/").json()["results"][0]["number"] == "01"


# ---------- Traductions ----------


def test_lang_en_uses_translation_with_french_fallback(api_client):
    ProjectFactory(id="p", slug="p-slug", title="Titre", summary="Résumé FR", title_en="Title EN")
    res = api_client.get("/api/projects/p-slug/?lang=en")
    body = res.json()
    assert body["title"] == "Title EN"
    assert body["summary"] == "Résumé FR"  # EN vide → repli FR
    res = api_client.get("/api/projects/p-slug/?lang=de")  # langue inconnue → FR
    assert res.json()["title"] == "Titre"


def test_article_date_localized_in_english(api_client):
    ArticleFactory(slug="a")
    res = api_client.get("/api/articles/?lang=en")
    assert res.json()["results"][0]["date"] == "November 2026"
    assert res.json()["results"][0]["readTime"].endswith("min read")


# ---------- Sécurité : écriture publique refusée ----------


@pytest.mark.parametrize(
    "url",
    [
        "/api/projects/",
        "/api/skills/",
        "/api/articles/",
        "/api/services/",
    ],
)
def test_anonymous_cannot_write(api_client, url):
    assert api_client.post(url, {}, format="json").status_code in (403, 405)


@pytest.mark.django_db
def test_public_get_responses_are_cacheable(api_client):
    SiteSettingsFactory()
    for url in ("/api/settings/", "/api/projects/", "/api/skills/"):
        response = api_client.get(url)
        assert response.status_code == 200
        assert "public" in response["Cache-Control"]
        assert "max-age=60" in response["Cache-Control"]
        assert response.has_header("ETag")


@pytest.mark.django_db
def test_public_etag_returns_304(api_client):
    SiteSettingsFactory()
    first = api_client.get("/api/settings/")
    second = api_client.get("/api/settings/", HTTP_IF_NONE_MATCH=first["ETag"])
    assert second.status_code == 304


@pytest.mark.django_db
def test_admin_endpoints_are_not_publicly_cached(api_client):
    response = api_client.get("/api/admin/settings/")
    assert "public" not in response.get("Cache-Control", "")
