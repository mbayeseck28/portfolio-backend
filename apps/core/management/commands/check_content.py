"""Garde-fou de contenu : bloque la mise en ligne si des champs publics
sont vides ou contiennent le marqueur « [À COMPLÉTER] ».

Usage : python manage.py check_content
Sortie : code 1 + liste des violations, sinon 0.
"""

from django.core.management.base import BaseCommand, CommandError

PLACEHOLDERS = ("[à compléter]", "à compléter", "lorem ipsum", "todo")

# Champs SiteSettings requis pour un site public présentable.
REQUIRED_SETTINGS = ("name", "email", "role", "location", "biography")

# Champs obligatoires par modèle publié (titre + résumé/tagline au minimum).
REQUIRED_BY_MODEL = {
    "projects.Project": ("title", "tagline", "summary"),
    "blog.Article": ("title", "summary"),
    "skills.Skill": ("name",),
    "career.Experience": ("organization", "role"),
    "career.Education": ("institution", "degree"),
    "siteconfig.Service": ("title", "description"),
    "siteconfig.Testimonial": ("quote", "author"),
    "siteconfig.Principle": ("title", "description"),
}


class Command(BaseCommand):
    help = "Vérifie que le contenu public est complet (pas de vide ni de [À COMPLÉTER])."

    def handle(self, *args, **options):
        from django.apps import apps

        problems: list[str] = []

        settings_obj = apps.get_model("siteconfig", "SiteSettings").objects.first()
        if settings_obj is None:
            problems.append("SiteSettings absent — lancer `manage.py seed_portfolio`.")
        else:
            for field in REQUIRED_SETTINGS:
                value = getattr(settings_obj, field, "") or ""
                if not str(value).strip():
                    problems.append(f"SiteSettings.{field} est vide.")
            problems += self._placeholders(settings_obj, "SiteSettings")

        for label, required in REQUIRED_BY_MODEL.items():
            model = apps.get_model(label)
            for obj in model._default_manager.all():
                if getattr(obj, "published", True) is False:
                    continue
                name = getattr(obj, "title", None) or getattr(obj, "name", None) or f"#{obj.pk}"
                for field in required:
                    value = getattr(obj, field, "") or ""
                    if not str(value).strip():
                        problems.append(f"{label} «{name}» : {field} vide.")
                problems += self._placeholders(obj, f"{label} «{name}»")

        if problems:
            for p in problems:
                self.stderr.write(f"  ✗ {p}")
            raise CommandError(f"{len(problems)} champ(s) public(s) à compléter.")
        self.stdout.write(self.style.SUCCESS("Contenu public complet — rien à compléter."))

    @staticmethod
    def _placeholders(obj, label: str) -> list[str]:
        from django.db.models import fields as model_fields

        out = []
        for f in obj._meta.get_fields():
            if isinstance(f, (model_fields.CharField, model_fields.TextField)):
                value = getattr(obj, f.name, "") or ""
                low = str(value).lower()
                for marker in PLACEHOLDERS:
                    if marker in low:
                        out.append(f"{label}.{f.name} contient « {marker.strip(' []')} ».")
                        break
        return out
