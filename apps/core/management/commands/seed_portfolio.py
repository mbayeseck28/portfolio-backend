"""Importe les données actuelles du front (FR) de façon idempotente.

Usage :
    python manage.py seed_portfolio
    python manage.py seed_portfolio --data seed/portfolio_data.json \
        --media-dir ../portfolio-web/src/assets/images

Le JSON est produit par `scripts/dump-portfolio-data.mts` (portfolio-web).
Affiche un rapport : alias de technologies non résolus et écarts entre les
anciens `associatedProjects` et la relation M2M dérivée.
"""

import json
from datetime import date
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.blog.models import Article
from apps.career.models import Education, Experience
from apps.projects.models import Project, ProjectImage
from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial
from apps.skills.models import Skill

BASE_DIR = Path(__file__).resolve().parents[4]
DEFAULT_DATA = BASE_DIR / "seed" / "portfolio_data.json"
DEFAULT_MEDIA = BASE_DIR.parent / "portfolio-web" / "src" / "assets" / "images"

# Alias noms front -> slug de compétence (les listes techStack/technologies
# utilisent des noms courts qui ne correspondent pas toujours aux noms exacts).
TECH_ALIASES = {
    "react": "skill-react",
    "next.js": "skill-nextjs",
    "nextjs": "skill-nextjs",
    "typescript": "skill-typescript",
    "javascript": "skill-javascript",
    "tailwind css": "skill-tailwind",
    "html / css / tailwind css": "skill-tailwind",
    "html/css": "skill-tailwind",
    "redux toolkit": "skill-redux",
    "redux toolkit & rtk query": "skill-redux",
    "rtk query": "skill-redux",
    "node.js": "skill-nodejs",
    "express.js": "skill-nodejs",
    "node.js & express.js": "skill-nodejs",
    "node.js / express": "skill-nodejs",
    "python": "skill-python",
    "django": "skill-python",
    "python & django": "skill-python",
    "php": "skill-php",
    "laravel": "skill-php",
    "php & laravel": "skill-php",
    "rest api": "skill-rest",
    "rest apis": "skill-rest",
    "rest apis & authentification": "skill-rest",
    "react native": "skill-rn",
    "expo": "skill-expo",
    "postgresql": "skill-postgres",
    "mysql": "skill-mysql",
    "mongodb": "skill-mongo",
    "firebase": "skill-firebase",
    "git": "skill-git",
    "github": "skill-git",
    "git, github & gitlab": "skill-git",
    "docker": "skill-docker",
    "ci/cd": "skill-cicd",
    "ci/cd & outils ia": "skill-cicd",
}

MONTHS_FR = {
    "janvier": 1,
    "février": 2,
    "fevrier": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "août": 8,
    "aout": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "décembre": 12,
    "decembre": 12,
}


def parse_month_year(label: str) -> date | None:
    """'Novembre 2026' ou 'YYYY-MM' -> date au 1er du mois."""
    if not label:
        return None
    label = label.strip().lower()
    if len(label) == 7 and label[4] == "-":
        return date(int(label[:4]), int(label[5:7]), 1)
    parts = label.split()
    if len(parts) == 2 and parts[0] in MONTHS_FR:
        return date(int(parts[1]), MONTHS_FR[parts[0]], 1)
    return None


def norm(value: str) -> str:
    return value.strip().lower()


class Command(BaseCommand):
    help = "Importe les données du front (FR) : settings, skills, projets, carrière, blog."

    def add_arguments(self, parser):
        parser.add_argument("--data", default=str(DEFAULT_DATA))
        parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA))

    def handle(self, *args, **options):
        self.data = json.loads(Path(options["data"]).read_text(encoding="utf-8"))
        self.media_dir = Path(options["media_dir"])
        self.unresolved: list[str] = []
        self.created = {"created": 0, "updated": 0}

        overrides = self.data.get("overrides") or {}
        self._seed_settings(overrides.get("settings") or {})
        self._seed_skills()
        self._seed_projects(overrides.get("projects") or {})
        self._seed_services(overrides.get("services"))
        self._seed_testimonials(overrides.get("testimonials"))
        self._seed_career()
        self._seed_articles()
        self._seed_principles()
        self._report()

    # ---------- helpers ----------

    def _up(self, obj, created):
        self.created["created" if created else "updated"] += 1

    def _resolve_skill(self, name: str, context: str) -> Skill | None:
        """id, alias ou nom exact (insensible à la casse) -> Skill."""
        candidate = norm(name)
        skill_id = name if Skill.objects.filter(pk=name).exists() else TECH_ALIASES.get(candidate)
        if skill_id is None:
            match = [s for s in Skill.objects.all() if norm(s.name) == candidate]
            skill_id = match[0].pk if match else None
        if skill_id is None:
            self.unresolved.append(f"{context}: {name!r}")
            return None
        return Skill.objects.get(pk=skill_id)

    def _resolve_project(self, ref: str) -> Project | None:
        return Project.objects.filter(pk=ref).first() or Project.objects.filter(slug=ref).first()

    def _save_image(self, field, value: str, label: str):
        """Copie une image du dossier assets front dans le FileField."""
        if not value or value.startswith(("http://", "https://", "data:")):
            return
        src = self.media_dir / Path(value).name
        if not src.exists():
            self.unresolved.append(f"{label}: fichier image introuvable {src.name!r}")
            return
        if field and field.name:
            if Path(field.name).name == src.name:
                return
            field.delete(save=False)  # re-upload déterministe : même nom, pas de doublon
        with src.open("rb") as fh:
            field.save(src.name, File(fh), save=True)

    # ---------- seeds ----------

    def _seed_settings(self, ov: dict):
        info = {**self.data["personalInfo"], **ov}
        obj, created = SiteSettings.objects.update_or_create(
            pk=1,
            defaults={
                "name": info["name"],
                "role": info["role"],
                "focus": info["focus"],
                "email": info["email"],
                "github": info.get("github", ""),
                "linkedin": info.get("linkedin", ""),
                "location": info["location"],
                "availability_status": info["availability"]["status"],
                "availability_badge": info["availability"]["badge"],
                "availability_label": info["availability"]["label"],
                "availability_details": info["availability"].get("details", ""),
                "biography": info["biography"],
                "hero_greeting": info.get("heroGreeting", ""),
                "hero_title": info.get("heroTitle", ""),
                "hero_presentation": info.get("heroPresentation", ""),
                "hero_secondary": info.get("heroSecondary", ""),
                "hero_specialties": self.data.get("heroSpecialties", []),
                "footer_bio": info.get("footerBio", ""),
            },
        )
        self._up(obj, created)
        self._save_image(
            obj.portrait, ov.get("portraitUrl") or info.get("portraitUrl"), "settings.portrait"
        )

    def _seed_skills(self):
        for i, item in enumerate(self.data["techStack"]):
            _, created = Skill.objects.update_or_create(
                pk=item.get("id") or f"skill-{slugify(item['name'])}",
                defaults={
                    "name": item["name"],
                    "category": item["category"],
                    "category_label": item["categoryLabel"],
                    "description": item["description"],
                    "icon": item.get("icon", ""),
                    "order": i,
                },
            )
            self._up(_, created)
        # related_skills après que toutes les compétences existent
        for item in self.data["techStack"]:
            item_id = item.get("id") or f"skill-{slugify(item['name'])}"
            skill = Skill.objects.get(pk=item_id)
            targets = [
                s
                for ref in item.get("relatedSkills") or []
                if (s := self._resolve_skill(ref, f"{item_id}.relatedSkills"))
            ]
            skill.related_skills.set(targets)

    def _seed_projects(self, overrides: dict):
        for i, item in enumerate(self.data["projects"]):
            item = {**item, **(overrides.get(item["id"]) or {})}
            defaults = {
                "slug": item["slug"],
                "category": item["category"],
                "project_type": item.get("projectType", ""),
                "organization": item["organization"],
                "period": item["period"],
                "featured": item.get("featured", False),
                "published": item.get("published", True),
                "title_fr": item["title"],
                "tagline_fr": item["tagline"],
                "summary_fr": item["summary"],
                "context_fr": item["context"],
                "objectives_fr": item.get("objectives", []),
                "role_fr": item["role"],
                "architecture_description_fr": item.get("architectureDescription", ""),
                "architecture_nodes": item.get("architectureNodes", []),
                "key_features_fr": item.get("keyFeatures", []),
                "challenges_fr": item.get("challenges", []),
                "code_snippet": item.get("codeSnippet"),
                "metrics_verified": item.get("metricsVerified", []),
                "github_url": item.get("githubUrl", ""),
                "demo_url": item.get("demoUrl", ""),
                "accent": item.get("accent", "#00e599"),
                "has_case_study": item.get("hasCaseStudy", False),
                "order": i,
                "title_en": item.get("titleEn", ""),
                "tagline_en": item.get("taglineEn", ""),
                "summary_en": item.get("summaryEn", ""),
                "role_en": item.get("roleEn", ""),
            }
            if item.get("views"):
                defaults["views"] = item["views"]
            project, created = Project.objects.update_or_create(pk=item["id"], defaults=defaults)
            self._up(project, created)
            project.tech_stack.set(
                s
                for ref in item.get("techStack", [])
                if (s := self._resolve_skill(ref, f"{item['id']}.techStack"))
            )
            self._save_image(
                project.cover_image, item.get("coverImage"), f"{item['id']}.coverImage"
            )
            for j, shot in enumerate(item.get("screenshots") or []):
                name = Path(shot).name
                img, created = ProjectImage.objects.get_or_create(
                    project=project, order=j, defaults={"caption": ""}
                )
                self._save_image(img.image, name, f"{item['id']}.screenshots[{j}]")

    def _seed_services(self, override):
        for i, item in enumerate(override or self.data["services"]):
            _, created = Service.objects.update_or_create(
                slug=item["id"],
                defaults={
                    "title_fr": item["title"],
                    "description_fr": item["description"],
                    "tag_fr": item["tag"],
                    "order": i,
                },
            )
            self._up(_, created)

    def _seed_testimonials(self, override):
        for i, item in enumerate(override or self.data["testimonials"]):
            _, created = Testimonial.objects.update_or_create(
                author=item["author"],
                quote_fr=item["quote"],
                defaults={
                    "role_fr": item.get("role", ""),
                    "company": item.get("company", ""),
                    "order": i,
                },
            )
            self._up(_, created)

    def _seed_career(self):
        for i, item in enumerate(self.data["experiences"]):
            exp, created = Experience.objects.update_or_create(
                organization=item["organization"],
                role_fr=item["role"],
                defaults={
                    "location": item["location"],
                    "contract_type": item.get("contractType", ""),
                    "start_date": parse_month_year(item.get("startDate", "")),
                    "end_date": parse_month_year(item.get("endDate", "")),
                    "period_label": item.get("period", ""),
                    "type": item.get("type", ""),
                    "description_fr": item["description"],
                    "highlights_fr": item.get("highlights", []),
                    "achievements_fr": item.get("achievements", []),
                    "order": item.get("order", i),
                },
            )
            self._up(exp, created)
            exp.technologies.set(
                s
                for ref in item.get("technologies", [])
                if (s := self._resolve_skill(ref, f"{item['id']}.technologies"))
            )
            self._save_image(exp.logo, item.get("logoUrl"), f"{item['id']}.logoUrl")
        for i, item in enumerate(self.data["educations"]):
            _, created = Education.objects.update_or_create(
                institution=item["institution"],
                degree_fr=item["degree"],
                defaults={
                    "kind": item.get("kind", ""),
                    "field_fr": item.get("field", ""),
                    "location": item["location"],
                    "start_date": parse_month_year(item.get("startDate", "")),
                    "end_date": parse_month_year(item.get("endDate", "")),
                    "period_label": item.get("period", ""),
                    "description_fr": item.get("description", ""),
                    "topics_fr": item.get("topics", []),
                    "order": i,
                },
            )
            self._up(_, created)
            self._save_image(_.logo, item.get("logoUrl"), f"{item['id']}.logoUrl")

    def _seed_articles(self):
        for item in self.data["articles"]:
            published_at = parse_month_year(item.get("date", "")) or date.today()
            art, created = Article.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title_fr": item["title"],
                    "summary_fr": item["summary"],
                    "category": item["category"],
                    "tags": item.get("tags", []),
                    "published_at": published_at,
                    "featured": item.get("featured", False),
                    "published": item.get("published", True),
                    "content_fr": item["content"],
                },
            )
            self._up(art, created)
            if created and item.get("views"):
                Article.objects.filter(pk=art.pk).update(views=item["views"])

    def _seed_principles(self):
        for i, item in enumerate(self.data["principles"]):
            _, created = Principle.objects.update_or_create(
                number=item["number"],
                defaults={
                    "title_fr": item["title"],
                    "tagline_fr": item["tagline"],
                    "description_fr": item["description"],
                    "concrete_application_fr": item["concreteApplication"],
                    "order": i,
                },
            )
            self._up(_, created)

    # ---------- rapport ----------

    def _report(self):
        created, updated = self.created["created"], self.created["updated"]
        self.stdout.write(
            self.style.SUCCESS(f"Seed terminé : {created} créés, {updated} mis à jour.")
        )
        if self.unresolved:
            self.stdout.write(self.style.WARNING("\nRéférences non résolues :"))
            for line in sorted(set(self.unresolved)):
                self.stdout.write(f"  - {line}")
        else:
            self.stdout.write("Aucune référence non résolue.")

        self.stdout.write("\nÉcarts associatedProjects (hérité) vs M2M dérivé :")
        diff_found = False
        for item in self.data["techStack"]:
            item_id = item.get("id") or f"skill-{slugify(item['name'])}"
            skill = Skill.objects.get(pk=item_id)
            legacy = {
                p.pk
                for ref in item.get("associatedProjects") or []
                if (p := self._resolve_project(ref))
            }
            missing_refs = [
                ref
                for ref in item.get("associatedProjects") or []
                if not self._resolve_project(ref)
            ]
            for ref in missing_refs:
                self.stdout.write(f"  - {item_id}: projet hérité introuvable {ref!r}")
            derived = set(skill.projects.values_list("pk", flat=True))
            for extra in sorted(derived - legacy):
                diff_found = True
                self.stdout.write(f"  - {item_id}: +{extra} (dérivé, absent de l'hérité)")
            for gone in sorted(legacy - derived):
                diff_found = True
                self.stdout.write(f"  - {item_id}: -{gone} (hérité, sans techStack)")
        if not diff_found:
            self.stdout.write("  Aucun écart.")
