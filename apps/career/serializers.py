from rest_framework import serializers

from apps.career.models import Education, Experience
from apps.core.fields import MonthDateField
from apps.core.images import image_srcset
from apps.skills.models import Skill


def month_or_none(value):
    return value.strftime("%Y-%m") if value else None


class ExperienceSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    logo_srcset = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    period = serializers.CharField(source="period_label")
    technologies = serializers.SerializerMethodField()

    class Meta:
        model = Experience
        fields = (
            "id",
            "organization",
            "logo_url",
            "logo_srcset",
            "role",
            "location",
            "contract_type",
            "start_date",
            "end_date",
            "period",
            "type",
            "description",
            "highlights",
            "achievements",
            "technologies",
            "order",
        )

    def get_logo_url(self, obj) -> str:
        return obj.logo.url if obj.logo else ""

    def get_logo_srcset(self, obj) -> str:
        return image_srcset(obj.logo)

    def get_start_date(self, obj) -> str | None:
        return month_or_none(obj.start_date)

    def get_end_date(self, obj) -> str | None:
        return month_or_none(obj.end_date)

    def get_technologies(self, obj) -> list[str]:
        return [s.name for s in obj.technologies.all()]


class EducationSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    logo_srcset = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    period = serializers.CharField(source="period_label")

    class Meta:
        model = Education
        fields = (
            "id",
            "kind",
            "institution",
            "logo_url",
            "logo_srcset",
            "degree",
            "field",
            "location",
            "start_date",
            "end_date",
            "period",
            "description",
            "topics",
        )

    def get_logo_url(self, obj) -> str:
        return obj.logo.url if obj.logo else ""

    def get_logo_srcset(self, obj) -> str:
        return image_srcset(obj.logo)

    def get_start_date(self, obj) -> str | None:
        return month_or_none(obj.start_date)

    def get_end_date(self, obj) -> str | None:
        return month_or_none(obj.end_date)


# ---------- Admin ----------


class AdminExperienceSerializer(serializers.ModelSerializer):
    start_date = MonthDateField(required=False, allow_null=True)
    end_date = MonthDateField(required=False, allow_null=True)
    technologies = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Skill.objects.all(), required=False
    )

    class Meta:
        model = Experience
        fields = (
            "id",
            "organization",
            "logo",
            "start_date",
            "end_date",
            "technologies",
            "order",
            "published",
            "role_fr",
            "role_en",
            "location_fr",
            "location_en",
            "contract_type_fr",
            "contract_type_en",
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
        )
        read_only_fields = ("id",)


class AdminEducationSerializer(serializers.ModelSerializer):
    start_date = MonthDateField(required=False, allow_null=True)
    end_date = MonthDateField(required=False, allow_null=True)

    class Meta:
        model = Education
        fields = (
            "id",
            "kind",
            "institution",
            "logo",
            "start_date",
            "end_date",
            "order",
            "published",
            "degree_fr",
            "degree_en",
            "field_fr",
            "field_en",
            "location_fr",
            "location_en",
            "period_label_fr",
            "period_label_en",
            "description_fr",
            "description_en",
            "topics_fr",
            "topics_en",
        )
        read_only_fields = ("id",)
