from django.db import models

from apps.core.images import convert_field_to_webp, save_image_variants
from apps.core.models import OrderedModel, TimestampedModel
from apps.core.validators import validate_image_upload, validate_pdf_upload


class SiteSettings(TimestampedModel):
    """Paramètres globaux du site — singleton (pk=1)."""

    class Availability(models.TextChoices):
        AVAILABLE = "available", "Disponible"
        BOOKED = "booked", "Complet"
        SELECTIVE = "selective", "Sélectif"

    name = models.CharField(max_length=120)
    role = models.CharField(max_length=200)
    focus = models.CharField(max_length=200)
    email = models.EmailField()
    github = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    location = models.CharField(max_length=120)
    availability_status = models.CharField(
        max_length=20, choices=Availability.choices, default=Availability.AVAILABLE
    )
    availability_badge = models.CharField(max_length=120)
    availability_label = models.CharField(max_length=200)
    availability_details = models.TextField(blank=True)
    biography = models.TextField()
    hero_greeting = models.CharField(max_length=200, blank=True)
    hero_title = models.CharField(max_length=200, blank=True)
    hero_presentation = models.TextField(blank=True)
    hero_secondary = models.TextField(blank=True)
    hero_specialties = models.JSONField(default=list, blank=True)
    footer_bio = models.TextField(blank=True)
    portrait = models.ImageField(upload_to="site/", blank=True, validators=[validate_image_upload])
    resume = models.FileField(upload_to="cv/", blank=True, validators=[validate_pdf_upload])
    resume_file_name = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Paramètres du site"
        verbose_name_plural = "Paramètres du site"

    def save(self, *args, **kwargs):
        self.pk = 1
        convert_field_to_webp(self.portrait)
        super().save(*args, **kwargs)
        save_image_variants(self.portrait)

    @classmethod
    def load(cls):
        return cls.objects.first()

    def __str__(self):
        return self.name


class Service(OrderedModel):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    tag = models.CharField(max_length=120)
    published = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class Principle(OrderedModel):
    number = models.CharField(max_length=8)
    title = models.CharField(max_length=160)
    tagline = models.CharField(max_length=300)
    description = models.TextField()
    concrete_application = models.TextField()
    published = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.number} — {self.title}"


class Testimonial(OrderedModel):
    quote = models.TextField()
    author = models.CharField(max_length=120)
    role = models.CharField(max_length=120, blank=True)
    company = models.CharField(max_length=120, blank=True)
    published = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.author} — {self.company}"
