from django.core.exceptions import ValidationError
from django_otp.admin import OTPAdminAuthenticationForm

from apps.notifications.services import record_login_failure


class NotifyingOTPAdminAuthenticationForm(OTPAdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        try:
            return super().confirm_login_allowed(user)
        except ValidationError:
            record_login_failure(self.request, user.get_username())
            raise

    def clean_otp(self, user):
        try:
            return super().clean_otp(user)
        except ValidationError:
            if (
                user
                and self.cleaned_data.get("otp_token")
                and not self.cleaned_data.get("otp_challenge")
            ):
                record_login_failure(self.request, user.get_username())
            raise
