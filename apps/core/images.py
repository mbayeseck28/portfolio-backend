"""Conversion d'images en WebP à l'enregistrement.

Redimensionne au plus `IMAGE_MAX_DIMENSION` px (ratio conservé), corrige la
rotation EXIF et encode en WebP qualité `IMAGE_WEBP_QUALITY`.
"""

from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageOps


def image_to_webp(image_file, *, max_px=None, quality=None) -> ContentFile:
    """Convertit un fichier image en WebP et renvoie un ContentFile.

    `image_file` : FieldFile/UploadedFile ouvert en lecture. Le nom du fichier
    retourné reprend le nom d'origine avec l'extension `.webp`.
    """
    max_px = max_px or settings.IMAGE_MAX_DIMENSION
    quality = quality or settings.IMAGE_WEBP_QUALITY

    with Image.open(image_file) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.thumbnail((max_px, max_px), Image.LANCZOS)
        buffer = BytesIO()
        img.save(buffer, "WEBP", quality=quality)

    original = Path(image_file.name or "image").stem
    return ContentFile(buffer.getvalue(), name=f"{original}.webp")


def convert_field_to_webp(field_file) -> None:
    """Convertit en place un ImageField/FileField déjà ou pas encore sauvegardé.

    Ne fait rien si le champ est vide ou déjà en WebP. Utilisé dans `save()`
    des modèles : `convert_field_to_webp(self.cover_image)` avant `super().save()`.
    """
    if not field_file:
        return
    if field_file.name.lower().endswith(".webp"):
        return
    converted = image_to_webp(field_file)
    field_file.save(converted.name, converted, save=False)
