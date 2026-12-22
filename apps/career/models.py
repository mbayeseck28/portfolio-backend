from django.db import models

from apps.core.images import convert_field_to_webp, save_image_variants
from apps.core.models import OrderedModel
from apps.core.validators import validate_image_upload


class Experience(OrderedModel):
    organization = models.CharField(max_length=160)
    logo = models.ImageField(upload_to="logos/", blank=True, validators=[validate_image_upload])
    role = models.CharField(max_length=200)
    location = models.CharField(max_length=120)
    contract_type = models.CharField(max_length=120, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True, help_text="Vide = en cours")
    period_label = models.CharField(
        max_length=120, blank=True, help_text="Libellé affiché si les dates manquent"
    )
    type = models.CharField(max_length=120, default="Expérience professionnelle")
    description = models.TextField()
    highlights = models.JSONField(default=list, blank=True)
    achievements = models.JSONField(default=list, blank=True)
    technologies = models.ManyToManyField("skills.Skill", related_name="experiences", blank=True)
    published = models.BooleanField(default=True)

    class Meta(OrderedModel.Meta):
        ordering = ["-start_date", "-order", "-id"]

    def save(self, *args, **kwargs):
        convert_field_to_webp(self.logo)
        super().save(*args, **kwargs)
        save_image_variants(self.logo)

    def __str__(self):
        return f"{self.role} — {self.organization}"


class Education(OrderedModel):
    class Kind(models.TextChoices):
        DEGREE = "degree", "Diplôme"
        CERTIFICATION = "certification", "Certification"

    kind = models.CharField(max_length=20, choices=Kind.choices, blank=True)
    institution = models.CharField(max_length=160)
    logo = models.ImageField(upload_to="logos/", blank=True, validators=[validate_image_upload])
    degree = models.CharField(max_length=200)
    field = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=120)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    period_label = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    topics = models.JSONField(default=list, blank=True)
    published = models.BooleanField(default=True)

    class Meta(OrderedModel.Meta):
        ordering = ["-start_date", "-order", "-id"]

    def save(self, *args, **kwargs):
        convert_field_to_webp(self.logo)
        super().save(*args, **kwargs)
        save_image_variants(self.logo)

    def __str__(self):
        return f"{self.degree} — {self.institution}"
