import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

pytestmark = pytest.mark.django_db


def _count(client, path):
    with CaptureQueriesContext(connection) as ctx:
        res = client.get(path)
    assert res.status_code == 200
    return len(ctx)


def test_project_list_is_not_n_plus_one(client):
    from apps.projects.tests.factories import ProjectFactory

    for i in range(5):
        ProjectFactory(title_fr=f"P{i}")
    n = _count(client, "/api/projects/?page_size=50")
    # 1 count + 1 projets + 1 tech_stack + 1 screenshots (+ éventuels savepoints)
    assert n <= 6, f"{n} requêtes pour la liste projets"


def test_project_list_queries_do_not_grow(client):
    from apps.projects.tests.factories import ProjectFactory

    ProjectFactory(title_fr="A")
    n1 = _count(client, "/api/projects/?page_size=50")
    for i in range(5):
        ProjectFactory(title_fr=f"P{i}")
    n2 = _count(client, "/api/projects/?page_size=50")
    assert n2 <= n1 + 1, f"{n1} -> {n2} requêtes (N+1)"


def test_skill_list_is_not_n_plus_one(client):
    from apps.skills.tests.factories import SkillFactory  # noqa

    n = _count(client, "/api/skills/?page_size=50")
    assert n <= 6
