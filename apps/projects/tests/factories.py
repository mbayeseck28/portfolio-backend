import factory

from apps.projects.models import Project, ProjectImage


class ProjectFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Project
        django_get_or_create = ("id",)

    id = factory.Sequence(lambda n: f"project-{n}")
    slug = factory.Sequence(lambda n: f"project-{n}-slug")
    title = factory.Sequence(lambda n: f"Projet {n}")
    tagline = "Une tagline."
    category = "fullstack"
    organization = "Org"
    period = "2024"
    featured = False
    published = True
    summary = "Résumé."
    context = "Contexte."
    role = "Développeur"
    architecture_description = "Archi."
    accent = "#00e599"


class ProjectImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProjectImage

    project = factory.SubFactory(ProjectFactory)
    caption = "Capture"
