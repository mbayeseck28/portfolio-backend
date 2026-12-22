"""Conversion d'images en WebP à l'enregistrement.

Redimensionne au plus `IMAGE_MAX_DIMENSION` px (ratio conservé), corrige la
rotation EXIF et encode en WebP qualité `IMAGE_WEBP_QUALITY`.
"""

from io import BytesIO
from uuid import uuid4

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

    # Nom aléatoire : pas de fuite du nom d'origine ni de collision.
    return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.webp")


# Largeurs des variantes générées (px) pour le srcset côté front.
IMAGE_VARIANT_WIDTHS = (400, 800, 1600)


def _variant_name(original_name: str, width: int) -> str:
    stem = original_name.rsplit(".", 1)[0]
    return f"{stem}_w{width}.webp"


def save_image_variants(field_file) -> None:
    """Génère les variantes `_w{400,800,1600}.webp` à côté du fichier WebP final."""
    if not field_file or not field_file.name.lower().endswith(".webp"):
        return
    field_file.open("rb")
    try:
        try:
            img = Image.open(field_file)
        except Exception:
            # Fichier illisible (seed factice, fixture) : pas de variantes.
            return
        with img:
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            for width in IMAGE_VARIANT_WIDTHS:
                if img.width <= width:
                    continue
                if field_file.storage.exists(_variant_name(field_file.name, width)):
                    continue
                variant = img.copy()
                variant.thumbnail((width, width), Image.LANCZOS)
                buf = BytesIO()
                variant.save(buf, "WEBP", quality=settings.IMAGE_WEBP_QUALITY)
                field_file.storage.save(
                    _variant_name(field_file.name, width),
                    ContentFile(buf.getvalue()),
                )
    finally:
        # Repositionne au début au lieu de fermer : un upload non persisté
        # doit rester lisible pour le storage.save() ultérieur du champ.
        try:
            field_file.seek(0)
        except (ValueError, AttributeError):
            pass


def image_srcset(field_file) -> str:
    """Retourne la chaîne `srcset` des variantes existantes ("" si aucune)."""
    if not field_file:
        return ""
    parts = []
    for width in IMAGE_VARIANT_WIDTHS:
        name = _variant_name(field_file.name, width)
        if field_file.storage.exists(name):
            parts.append(f"{field_file.storage.url(name)} {width}w")
    return ", ".join(parts)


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
