from django.db import models
from django.utils.text import slugify

from apps.core.images import convert_field_to_webp, save_image_variants
from apps.core.models import TimestampedModel
from apps.core.validators import validate_image_upload

WORDS_PER_MINUTE = 200


class Article(TimestampedModel):
    slug = models.SlugField(unique=True, blank=True)
    title = models.CharField(max_length=250)
    summary = models.TextField()
    category = models.CharField(max_length=80, db_index=True)
    tags = models.JSONField(default=list, blank=True)
    published_at = models.DateField(db_index=True)
    featured = models.BooleanField(default=False)
    published = models.BooleanField(default=True)
    content = models.TextField(help_text="Markdown")
    cover_image = models.ImageField(
        upload_to="articles/", blank=True, validators=[validate_image_upload]
    )
    views = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["-published_at", "-id"]
        indexes = [models.Index(fields=["published", "featured"])]

    @property
    def read_time_minutes(self):
        return max(1, round(len(self.content.split()) / WORDS_PER_MINUTE))

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        convert_field_to_webp(self.cover_image)
        super().save(*args, **kwargs)
        save_image_variants(self.cover_image)

    def __str__(self):
        return self.title
