from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    otp = serializers.CharField(required=False, allow_blank=True, write_only=True)


class OtpConfirmSerializer(serializers.Serializer):
    otp = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    is_staff = serializers.BooleanField(read_only=True)
    otp_enabled = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "is_staff", "otp_enabled")
        read_only_fields = fields

    def get_otp_enabled(self, obj) -> bool:
        return obj.totpdevice_set.filter(confirmed=True).exists()
