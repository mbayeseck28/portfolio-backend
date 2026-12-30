"""Seed de production : contenu public canonique depuis la fixture versionnée.

Données : apps/core/fixtures/production_seed.json (généré par
seed/build_production_seed.py à partir de la base locale + corrections CV).

Sécurité :
- Transaction atomique ; aucun compte, session ou donnée interne n'est touché.
- Sans --overwrite, un objet dont le contenu diverge de la fixture est ignoré
  (modifications admin préservées). --overwrite exige une confirmation.
- --dry-run affiche le rapport sans rien écrire (base ni fichiers).
- Les expériences/formations hors fixture sont retirées : la fixture est
  canonique pour le parcours. Signalé dans le rapport.
- --cv-fr-path/--cv-en-path : refuse tout PDF contenant une séquence de type
  numéro de téléphone.
"""

import json
import re
import zlib
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.blog.models import Article
from apps.career.models import Education, Experience
from apps.projects.models import Project, ProjectImage
from apps.siteconfig.models import Principle, Service, SiteSettings
from apps.skills.models import Skill

BASE_DIR = Path(__file__).resolve().parents[4]
DEFAULT_DATA = BASE_DIR / "apps" / "core" / "fixtures" / "production_seed.json"
DEFAULT_MEDIA = BASE_DIR / "seed" / "media"

PHONE_RE = re.compile(rb"(?<!\d)\+?(?:\d[ .()-]*){8,14}\d(?!\d)")


def _json_safe(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


class Command(BaseCommand):
    help = "Importe le contenu public de production (idempotent, sûr)."

    def add_arguments(self, parser):
        parser.add_argument("--data", default=str(DEFAULT_DATA))
        parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA))
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--overwrite", action="store_true")
        parser.add_argument("--no-input", action="store_true")
        parser.add_argument("--cv-fr-path", default="")
        parser.add_argument("--cv-en-path", default="")

    # ------------------------------------------------------------ helpers

    def _check_no_phone(self, path: Path) -> None:
        raw = path.read_bytes()
        if PHONE_RE.search(raw):
            raise CommandError(
                f"{path.name} : séquence de type téléphone détectée — refus de publication."
            )
        for match in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.DOTALL):
            try:
                if PHONE_RE.search(zlib.decompress(match.group(1))):
                    raise CommandError(
                        f"{path.name} : séquence de type téléphone détectée dans le contenu PDF."
                    )
            except zlib.error:
                continue

    def _write_media(self, rel_name: str, media_dir: Path, dry_run: bool) -> bool:
        """Copie le fichier seed/media/<rel> vers le storage si besoin."""
        if not rel_name:
            return False
        src = media_dir / rel_name
        if not src.is_file():
            raise CommandError(f"Média introuvable : {src}")
        if dry_run:
            return True
        from django.core.files.storage import default_storage

        if default_storage.exists(rel_name):
            with default_storage.open(rel_name, "rb") as existing:
                if existing.read() == src.read_bytes():
                    return False
        default_storage.save(rel_name, ContentFile(src.read_bytes()))
        return True

    def _diff_fields(self, obj, data, field_names) -> bool:
        """True si au moins un champ diffère de la fixture."""
        for f in field_names:
            current = getattr(obj, f)
            wanted = data.get(f)
            if f.endswith("_date") and wanted:
                wanted = str(wanted)[:10]
                current = str(current)[:10] if current else None
            if _json_safe(current) != _json_safe(wanted):
                return True
        return False

    def _apply(self, obj, data, field_names):
        for f in field_names:
            setattr(obj, f, data.get(f))

    # -------------------------------------------------------------- handle

    def handle(self, *args, **options):
        data_path = Path(options["data"])
        media_dir = Path(options["media_dir"])
        dry_run = options["dry_run"]
        overwrite = options["overwrite"]

        payload = json.loads(data_path.read_text(encoding="utf-8"))

        if options["cv_fr_path"]:
            self._check_no_phone(Path(options["cv_fr_path"]))
        if options["cv_en_path"]:
            self._check_no_phone(Path(options["cv_en_path"]))

        if overwrite and not dry_run and not options["no_input"]:
            answer = input(
                "Les contenus divergents seront écrasés par la fixture. Confirmer ? [y/N] "
            )
            if answer.strip().lower() != "y":
                raise CommandError("Abandon.")

        self.counts = {"created": 0, "updated": 0, "ignored": 0, "unchanged": 0, "deleted": 0}

        try:
            with transaction.atomic():
                self._seed(payload, media_dir, dry_run, overwrite)
                if options["cv_fr_path"] or options["cv_en_path"]:
                    self._seed_cv(options, dry_run)
                if dry_run:
                    transaction.set_rollback(True)
        except CommandError:
            raise

        c = self.counts
        prefix = "[DRY-RUN] " if dry_run else ""
        self.stdout.write(
            f"{prefix}{c['created']} créés, {c['updated']} mis à jour, "
            f"{c['ignored']} ignorés (modifiés hors fixture), "
            f"{c['unchanged']} inchangés, {c['deleted']} retirés."
        )
        if dry_run:
            self.stdout.write("Aucune écriture effectuée.")

    # ---------------------------------------------------------------- seed

    def _upsert(self, model, lookup, data, fields_, overwrite, label=""):
        obj = model._default_manager.filter(**lookup).first()
        if obj is None:
            self.counts["created"] += 1
            if not self._dry_creates:
                obj = model(**lookup)
                self._apply(obj, data, fields_)
                obj.save()
                return obj
            return None
        if self._diff_fields(obj, data, fields_):
            if overwrite:
                self._apply(obj, data, fields_)
                obj.save()
                self.counts["updated"] += 1
            else:
                self.counts["ignored"] += 1
                self.stdout.write(f"  Ignoré (divergent) : {label or obj}")
            return obj
        self.counts["unchanged"] += 1
        return obj

    def _seed(self, payload, media_dir, dry_run, overwrite):
        self._dry_creates = dry_run

        # ---- SiteSettings (singleton pk=1)
        s = payload["site_settings"]
        settings_fields = [f for f in s if f not in ("portrait", "resume", "resume_file_name")]
        site_obj = SiteSettings.objects.first()
        if site_obj is None:
            if not dry_run:
                site_obj = SiteSettings(**{f: s[f] for f in settings_fields})
                if s.get("portrait"):
                    self._write_media(s["portrait"], media_dir, dry_run)
                    site_obj.portrait = s["portrait"]
                site_obj.save()
            self.counts["created"] += 1
        else:
            if self._diff_fields(site_obj, s, settings_fields):
                if overwrite:
                    self._apply(site_obj, s, settings_fields)
                    if s.get("portrait"):
                        self._write_media(s["portrait"], media_dir, dry_run)
                        site_obj.portrait = s["portrait"]
                    site_obj.save()
                    self.counts["updated"] += 1
                else:
                    self.counts["ignored"] += 1
                    self.stdout.write("  Ignoré (divergent) : SiteSettings")
            else:
                if s.get("portrait") and str(site_obj.portrait) != s["portrait"]:
                    self._write_media(s["portrait"], media_dir, dry_run)
                    site_obj.portrait = s["portrait"]
                    site_obj.save()
                    self.counts["updated"] += 1
                else:
                    self.counts["unchanged"] += 1
                    self._write_media(s.get("portrait", ""), media_dir, dry_run)

        # ---- Services / Principles
        svc_fields = [
            "title_fr",
            "title_en",
            "description_fr",
            "description_en",
            "tag_fr",
            "tag_en",
            "order",
            "published",
        ]
        for item in payload["services"]:
            self._upsert(Service, {"slug": item["slug"]}, item, svc_fields, overwrite, item["slug"])

        pr_fields = [
            "title_fr",
            "title_en",
            "tagline_fr",
            "tagline_en",
            "description_fr",
            "description_en",
            "concrete_application_fr",
            "concrete_application_en",
            "order",
            "published",
        ]
        for item in payload["principles"]:
            self._upsert(
                Principle, {"number": item["number"]}, item, pr_fields, overwrite, item["number"]
            )

        # ---- Skills
        skill_fields = [
            "name",
            "category",
            "category_label_fr",
            "category_label_en",
            "description_fr",
            "description_en",
            "order",
            "published",
        ]
        for item in payload["skills"]:
            self._upsert(Skill, {"pk": item["id"]}, item, skill_fields, overwrite, item["id"])

        # ---- Experiences / Educations (fixture canonique : purge du reste)
        exp_fields = [
            "organization",
            "role_fr",
            "role_en",
            "location_fr",
            "location_en",
            "contract_type_fr",
            "contract_type_en",
            "start_date",
            "end_date",
            "period_label_fr",
            "period_label_en",
            "type_fr",
            "type_en",
            "description_fr",
            "description_en",
            "highlights_fr",
            "highlights_en",
            "achievements_fr",
            "achievements_en",
            "order",
            "published",
        ]
        kept_exp = set()
        for item in payload["experiences"]:
            org, start = item["natural_key"]
            start_date = f"{start}-01" if len(start) == 7 else start
            data = dict(item, start_date=start_date)
            data.pop("natural_key")
            obj = self._upsert(
                Experience,
                {"organization": org, "start_date": start_date},
                data,
                exp_fields,
                overwrite,
                f"{org} ({start})",
            )
            if obj is not None:
                kept_exp.add(obj.pk)
                tech_ids = item.get("technologies", [])
                obj.technologies.set(Skill.objects.filter(pk__in=tech_ids))
        if not dry_run:
            removed, _ = Experience.objects.exclude(pk__in=kept_exp).delete()
            self.counts["deleted"] += removed

        edu_fields = [
            "kind",
            "institution",
            "degree_fr",
            "degree_en",
            "field_fr",
            "field_en",
            "location_fr",
            "location_en",
            "start_date",
            "end_date",
            "period_label_fr",
            "period_label_en",
            "description_fr",
            "description_en",
            "topics_fr",
            "topics_en",
            "order",
            "published",
        ]
        kept_edu = set()
        for item in payload["educations"]:
            inst, key = item["natural_key"]
            data = dict(item)
            data.pop("natural_key")
            obj = self._upsert(
                Education,
                {"institution": inst, "degree_fr": data["degree_fr"]},
                data,
                edu_fields,
                overwrite,
                f"{inst} ({key})",
            )
            if obj is not None:
                kept_edu.add(obj.pk)
        if not dry_run:
            removed, _ = Education.objects.exclude(pk__in=kept_edu).delete()
            self.counts["deleted"] += removed

        # ---- Projects + screenshots
        proj_fields = [
            "slug",
            "title_fr",
            "title_en",
            "tagline_fr",
            "tagline_en",
            "category",
            "project_type_fr",
            "project_type_en",
            "organization",
            "period_fr",
            "period_en",
            "featured",
            "published",
            "summary_fr",
            "summary_en",
            "context_fr",
            "context_en",
            "objectives_fr",
            "objectives_en",
            "role_fr",
            "role_en",
            "architecture_description_fr",
            "architecture_description_en",
            "architecture_nodes_fr",
            "architecture_nodes_en",
            "key_features_fr",
            "key_features_en",
            "challenges_fr",
            "challenges_en",
            "code_snippet",
            "metrics_verified_fr",
            "metrics_verified_en",
            "github_url",
            "demo_url",
            "accent",
            "has_case_study",
            "order",
        ]
        for item in payload["projects"]:
            shots = item.pop("screenshots", [])
            obj = self._upsert(
                Project,
                {"pk": item["id"]},
                item,
                proj_fields,
                overwrite,
                item["id"],
            )
            if obj is None:
                continue
            obj.tech_stack.set(Skill.objects.filter(pk__in=item["tech_stack"]))
            if item.get("cover_image"):
                self._write_media(item["cover_image"], media_dir, dry_run)
                if not dry_run and str(obj.cover_image) != item["cover_image"]:
                    obj.cover_image = item["cover_image"]
                    obj.save()
            for shot in shots:
                img = ProjectImage.objects.filter(project=obj, order=shot["order"]).first()
                if img is None:
                    if not dry_run:
                        self._write_media(shot["image"], media_dir, dry_run)
                        img = ProjectImage(
                            project=obj,
                            order=shot["order"],
                            image=shot["image"],
                            caption_fr=shot["caption_fr"],
                            caption_en=shot["caption_en"],
                        )
                        img.save()
                    self.counts["created"] += 1
                else:
                    changed = (
                        img.caption_fr != shot["caption_fr"] or img.caption_en != shot["caption_en"]
                    )
                    if changed and overwrite:
                        img.caption_fr = shot["caption_fr"]
                        img.caption_en = shot["caption_en"]
                        img.save()
                        self.counts["updated"] += 1
                    elif changed:
                        self.counts["ignored"] += 1
                    else:
                        self.counts["unchanged"] += 1
                        self._write_media(shot["image"], media_dir, dry_run)

        # ---- Articles
        art_fields = [
            "title_fr",
            "title_en",
            "summary_fr",
            "summary_en",
            "category_fr",
            "category_en",
            "tags_fr",
            "tags_en",
            "published_at",
            "featured",
            "published",
            "content_fr",
            "content_en",
        ]
        for item in payload["articles"]:
            self._upsert(Article, {"slug": item["slug"]}, item, art_fields, overwrite, item["slug"])

    def _seed_cv(self, options, dry_run):
        site_obj = SiteSettings.objects.first()
        if site_obj is None:
            raise CommandError("SiteSettings absent — impossible d'attacher le CV.")
        for opt, field in (("cv_fr_path", "resume_fr"), ("cv_en_path", "resume_en")):
            path = Path(options[opt]) if options[opt] else None
            if not path:
                continue
            if not path.is_file():
                raise CommandError(f"CV introuvable : {path}")
            rel = f"cv/{path.name}"
            if not dry_run:
                from django.core.files.storage import default_storage

                if not (default_storage.exists(rel)):
                    default_storage.save(rel, ContentFile(path.read_bytes()))
                setattr(site_obj, field, rel)
        if not dry_run:
            site_obj.resume_file_name = site_obj.resume_file_name or "CV-Mbaye-Seck.pdf"
            site_obj.save()
        self.counts["updated"] += 1
