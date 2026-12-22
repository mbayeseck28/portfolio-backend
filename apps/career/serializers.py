from rest_framework import serializers

from apps.career.models import Education, Experience


def month_or_none(value):
    return value.strftime("%Y-%m") if value else None


class ExperienceSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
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

    def get_start_date(self, obj) -> str | None:
        return month_or_none(obj.start_date)

    def get_end_date(self, obj) -> str | None:
        return month_or_none(obj.end_date)

    def get_technologies(self, obj) -> list[str]:
        return [s.name for s in obj.technologies.all()]


class EducationSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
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

    def get_start_date(self, obj) -> str | None:
        return month_or_none(obj.start_date)

    def get_end_date(self, obj) -> str | None:
        return month_or_none(obj.end_date)
