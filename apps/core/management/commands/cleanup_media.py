"""Supprime les fichiers de MEDIA_ROOT non référencés par un FileField/ImageField.

Conserve les variantes `_w{width}.webp` dont le fichier parent est référencé.
Usage : python manage.py cleanup_media [--dry-run]
"""

from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import FileField


def referenced_media() -> set[str]:
    """Noms relatifs de tous les fichiers référencés en base."""
    names: set[str] = set()
    for model in apps.get_models():
        for field in model._meta.get_fields():
            if isinstance(field, FileField):
                for value in (
                    model._default_manager.exclude(**{f"{field.name}__isnull": True})
                    .exclude(**{field.name: ""})
                    .values_list(field.name, flat=True)
                ):
                    names.add(value)
    return names


class Command(BaseCommand):
    help = "Supprime les fichiers orphelins sous MEDIA_ROOT (non référencés en base)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        referenced = referenced_media()
        # Les variantes sont conservées si leur parent (`<stem>.webp`) est référencé.
        deleted, kept = 0, 0
        for path in Path(settings.MEDIA_ROOT).rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(settings.MEDIA_ROOT).as_posix()
            stem = rel.rsplit(".", 1)[0]
            parent = f"{stem.rsplit('_w', 1)[0]}.webp"
            if rel in referenced or parent in referenced:
                kept += 1
                continue
            if options["dry_run"]:
                self.stdout.write(f"[dry-run] supprimerait {rel}")
            else:
                path.unlink()
                self.stdout.write(f"supprimé {rel}")
            deleted += 1
        self.stdout.write(
            self.style.SUCCESS(f"{deleted} orphelin(s) supprimé(s), {kept} conservé(s).")
        )
