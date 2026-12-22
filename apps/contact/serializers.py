from rest_framework import serializers

from apps.contact.models import ContactMessage


class ContactCreateSerializer(serializers.ModelSerializer):
    website = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        help_text="Honeypot anti-spam — doit rester vide.",
    )

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message", "website")

    def validate_message(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError(
                "Un message de quelques lignes m'aide à vous répondre."
            )
        return value


class ContactMessageSerializer(serializers.ModelSerializer):
    date = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = ContactMessage
        fields = ("id", "name", "email", "subject", "message", "date", "read")
        read_only_fields = ("id", "name", "email", "subject", "message", "date")
