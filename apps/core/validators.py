from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_MIMETYPES = {"image/jpeg", "image/png", "image/webp"}


def validate_image_upload(file) -> None:
    """Type et taille (5 Mo max) des images uploadées via l'API admin."""
    if file.size > settings.IMAGE_MAX_BYTES:
        raise ValidationError("Image trop lourde (5 Mo maximum).")
    content_type = getattr(file, "content_type", "")
    if content_type and content_type not in ALLOWED_IMAGE_MIMETYPES:
        raise ValidationError("Format d'image non supporté (JPEG, PNG ou WebP).")


def validate_pdf_upload(file) -> None:
    if file.size > settings.IMAGE_MAX_BYTES:
        raise ValidationError("Fichier trop lourd (5 Mo maximum).")
    content_type = getattr(file, "content_type", "")
    if content_type and content_type != "application/pdf":
        raise ValidationError("Seuls les fichiers PDF sont acceptés.")
