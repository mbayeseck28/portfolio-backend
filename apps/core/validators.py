from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image

# Formats acceptés à la validation de contenu (le SVG est du XML, jamais accepté).
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
# Plafond de pixels décodés — protection decompression bomb.
MAX_PIXELS = 60_000_000


def validate_image_upload(file) -> None:
    """Taille puis contenu réel des images uploadées (pas seulement le MIME déclaré)."""
    if file.size > settings.IMAGE_MAX_BYTES:
        raise ValidationError("Image trop lourde (5 Mo maximum).")
    try:
        pos = file.tell() if hasattr(file, "tell") else None
        with Image.open(file) as img:
            fmt = img.format
            pixels = img.width * img.height
            img.verify()
    except (OSError, Image.DecompressionBombError, SyntaxError, ValueError) as exc:
        raise ValidationError("Fichier image illisible ou corrompu.") from exc
    finally:
        try:
            file.seek(0)
        except (OSError, AttributeError):
            pass
        if pos is not None:
            try:
                file.seek(pos)
            except (OSError, AttributeError):
                pass
    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError("Format d'image non supporté (JPEG, PNG, WebP ou GIF).")
    if pixels > MAX_PIXELS:
        raise ValidationError("Image trop grande (décompression déraisonnable).")


def validate_pdf_upload(file) -> None:
    if file.size > settings.IMAGE_MAX_BYTES:
        raise ValidationError("Fichier trop lourd (5 Mo maximum).")
    content_type = getattr(file, "content_type", "")
    if content_type and content_type != "application/pdf":
        raise ValidationError("Seuls les fichiers PDF sont acceptés.")
    # Magic bytes PDF
    try:
        pos = file.tell()
        head = file.read(5)
        file.seek(pos)
        if not head.startswith(b"%PDF-"):
            raise ValidationError("Le fichier n'est pas un PDF valide.")
    except (OSError, AttributeError):
        raise ValidationError("Fichier PDF illisible.") from None
