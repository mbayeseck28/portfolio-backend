from django.core.validators import RegexValidator
from django.db import models
from django.utils.text import slugify

from apps.core.images import convert_field_to_webp, save_image_variants
from apps.core.models import OrderedModel
from apps.core.validators import validate_image_upload

hex_color = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Format attendu : #RRGGBB.")


class Project(OrderedModel):
    """Projet du portfolio. `id` est un contrat front (ex. 'devstock')."""

    class Category(models.TextChoices):
        FULLSTACK = "fullstack", "Full Stack"
        MOBILE = "mobile", "Mobile"
        WEB = "web", "Web"
        BACKEND = "backend", "Backend"

    id = models.SlugField(primary_key=True, help_text="Stable : ex. devstock")
    slug = models.SlugField(unique=True, blank=True)
    title = models.CharField(max_length=200)
    tagline = models.CharField(max_length=300)
    category = models.CharField(max_length=20, choices=Category.choices, db_index=True)
    project_type = models.CharField(max_length=200, blank=True)
    organization = models.CharField(max_length=160)
    period = models.CharField(max_length=120)
    featured = models.BooleanField(default=False)
    published = models.BooleanField(default=True)
    cover_image = models.ImageField(
        upload_to="projects/", blank=True, validators=[validate_image_upload]
    )
    summary = models.TextField()
    context = models.TextField()
    objectives = models.JSONField(default=list, blank=True)
    role = models.CharField(max_length=160)
    architecture_description = models.TextField()
    architecture_nodes = models.JSONField(default=list, blank=True)
    tech_stack = models.ManyToManyField("skills.Skill", related_name="projects", blank=True)
    key_features = models.JSONField(default=list, blank=True)
    challenges = models.JSONField(default=list, blank=True)
    code_snippet = models.JSONField(null=True, blank=True)
    metrics_verified = models.JSONField(default=list, blank=True)
    github_url = models.URLField(blank=True)
    demo_url = models.URLField(blank=True)
    accent = models.CharField(max_length=7, default="#00e599", validators=[hex_color])
    views = models.PositiveIntegerField(default=0, editable=False)
    has_case_study = models.BooleanField(default=False)

    class Meta(OrderedModel.Meta):
        indexes = [models.Index(fields=["published", "featured"])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        convert_field_to_webp(self.cover_image)
        super().save(*args, **kwargs)
        save_image_variants(self.cover_image)

    def __str__(self):
        return self.title


class ProjectImage(OrderedModel):
    project = models.ForeignKey(Project, related_name="screenshots", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="projects/screenshots/", validators=[validate_image_upload])
    caption = models.CharField(max_length=200, blank=True)

    def save(self, *args, **kwargs):
        convert_field_to_webp(self.image)
        super().save(*args, **kwargs)
        save_image_variants(self.image)

    def __str__(self):
        return f"{self.project_id} · {self.caption or self.image.name}"
