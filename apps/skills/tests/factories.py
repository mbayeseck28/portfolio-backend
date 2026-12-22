import factory

from apps.skills.models import Skill


class SkillFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Skill
        django_get_or_create = ("id",)

    id = factory.Sequence(lambda n: f"skill-{n}")
    name = factory.Sequence(lambda n: f"Skill {n}")
    category = "frontend"
    category_label = "Frontend"
    description = "Une compétence."
    icon = "Atom"
