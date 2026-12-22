from django.db import models

from apps.core.models import OrderedModel


class Skill(OrderedModel):
    """Compétence technique. `id` est un contrat front (ex. 'skill-react')."""

    class Category(models.TextChoices):
        FRONTEND = "frontend", "Frontend"
        BACKEND = "backend", "Backend"
        MOBILE = "mobile", "Mobile"
        DATABASE = "database", "Base de données"
        DEVOPS = "devops", "DevOps & Tools"

    id = models.SlugField(primary_key=True, help_text="Stable : ex. skill-react (logos front)")
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices, db_index=True)
    category_label = models.CharField(max_length=60)
    description = models.TextField()
    icon = models.CharField(max_length=40, blank=True)
    related_skills = models.ManyToManyField("self", blank=True, symmetrical=False)
    published = models.BooleanField(default=True)

    def __str__(self):
        return self.name
