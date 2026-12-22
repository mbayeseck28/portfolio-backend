"""Logique TOTP : enrôlement, vérification login, codes de secours."""

import base64
from io import BytesIO
from urllib.parse import quote

import qrcode
from django.conf import settings
from django_otp.plugins.otp_static.models import StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice  # noqa: F401

BACKUP_CODE_COUNT = 10


def user_totp_device(user):
    return user.totpdevice_set.filter(confirmed=True).first()


def verify_otp(user, code: str) -> bool:
    """Vérifie un TOTP ou un code de secours (consommé à l'usage)."""
    for device in user.totpdevice_set.filter(confirmed=True):
        if device.verify_token(code):
            return True
    for device in user.staticdevice_set.all():
        if device.verify_token(code):
            return True
    return False


def provisioning_uri(device: TOTPDevice, username: str) -> str:
    secret = base64.b32encode(device.bin_key).decode().rstrip("=")
    issuer = getattr(settings, "OTP_TOTP_ISSUER", "Portfolio")
    label = f"{issuer}:{username}"
    return (
        f"otpauth://totp/{quote(label)}?secret={secret}"
        f"&issuer={quote(issuer)}&algorithm=SHA1&digits=6&period=30"
    )


def qr_data_uri(uri: str) -> str:
    img = qrcode.make(uri)
    buf = BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def get_or_create_unconfirmed_device(user) -> TOTPDevice:
    device = user.totpdevice_set.filter(confirmed=False).first()
    if device is None:
        device = user.totpdevice_set.create(name="default", confirmed=False)
    return device


def generate_backup_codes(user) -> list[str]:
    device, _ = user.staticdevice_set.get_or_create(name="backup")
    device.token_set.all().delete()
    codes = [StaticToken.random_token() for _ in range(BACKUP_CODE_COUNT)]
    device.token_set.bulk_create(StaticToken(device=device, token=c) for c in codes)
    return codes
