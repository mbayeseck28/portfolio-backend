from django.utils import translation
from django.utils.formats import date_format
from rest_framework import serializers

from apps.blog.models import Article
from apps.core.images import image_srcset


def localized_date(value) -> str:
    """'Novembre 2026' / 'November 2026' selon la langue active."""
    return date_format(value, "F Y").capitalize()


def localized_read_time(minutes: int) -> str:
    if translation.get_language() == "en":
        return f"{minutes} min read"
    return f"{minutes} min de lecture"


class ArticleListSerializer(serializers.ModelSerializer):
    read_time = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()
    cover_image = serializers.SerializerMethodField()
    cover_srcset = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = (
            "id",
            "slug",
            "title",
            "summary",
            "read_time",
            "date",
            "category",
            "tags",
            "featured",
            "views",
            "cover_image",
            "cover_srcset",
        )

    def get_read_time(self, obj) -> str:
        return localized_read_time(obj.read_time_minutes)

    def get_date(self, obj) -> str:
        return localized_date(obj.published_at)

    def get_cover_image(self, obj) -> str:
        return obj.cover_image.url if obj.cover_image else ""

    def get_cover_srcset(self, obj) -> str:
        return image_srcset(obj.cover_image)


class ArticleDetailSerializer(ArticleListSerializer):
    class Meta(ArticleListSerializer.Meta):
        fields = (*ArticleListSerializer.Meta.fields, "content")


# ---------- Admin ----------


class AdminArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = (
            "id",
            "slug",
            "published_at",
            "featured",
            "published",
            "cover_image",
            "views",
            "title_fr",
            "title_en",
            "summary_fr",
            "summary_en",
            "category_fr",
            "category_en",
            "tags_fr",
            "tags_en",
            "content_fr",
            "content_en",
        )
        read_only_fields = ("id", "views")
