import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.core.images import image_to_webp
from apps.core.validators import validate_image_upload


def make_image(fmt="PNG", size=(800, 600), mode="RGB", color=(255, 0, 0)):
    buf = io.BytesIO()
    Image.new(mode, size, color).save(buf, fmt)
    return buf.getvalue()


def upload(name, data, content_type):
    return SimpleUploadedFile(name, data, content_type=content_type)


def test_random_name_each_conversion():
    a = image_to_webp(upload("a.png", make_image(), "image/png"))
    b = image_to_webp(upload("a.png", make_image(), "image/png"))
    assert a.name != b.name
    assert a.name.endswith(".webp") and "/" not in a.name


def test_gif_converted_to_webp():
    converted = image_to_webp(upload("anim.gif", make_image("GIF"), "image/gif"))
    with Image.open(converted) as img:
        assert img.format == "WEBP"


def test_transparent_png_converted():
    converted = image_to_webp(upload("t.png", make_image(mode="RGBA"), "image/png"))
    with Image.open(converted) as img:
        assert img.format == "WEBP"


def test_exif_stripped_on_conversion():
    buf = io.BytesIO()
    img = Image.new("RGB", (10, 10))
    exif = img.getexif()
    exif[0x010F] = "UnitTest"  # Make
    img.save(buf, "JPEG", exif=exif)
    converted = image_to_webp(upload("cam.jpg", buf.getvalue(), "image/jpeg"))
    with Image.open(converted) as out:
        assert dict(out.getexif()) == {}


def test_svg_rejected_by_content():
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    with pytest.raises(ValidationError):
        validate_image_upload(upload("x.svg", svg, "image/svg+xml"))


def test_corrupted_file_rejected():
    with pytest.raises(ValidationError):
        validate_image_upload(upload("bad.png", b"\x89PNG garbage not an image", "image/png"))


def test_oversized_file_rejected(settings):
    settings.IMAGE_MAX_BYTES = 100
    with pytest.raises(ValidationError):
        validate_image_upload(upload("big.png", make_image(), "image/png"))


def test_disguised_executable_rejected():
    exe = b"MZ\x90\x00" + b"\x00" * 200  # PE header sous extension .png
    with pytest.raises(ValidationError):
        validate_image_upload(upload("evil.png", exe, "image/png"))


def test_decompression_bomb_rejected(settings, monkeypatch):
    monkeypatch.setattr("apps.core.validators.MAX_PIXELS", 100)
    with pytest.raises(ValidationError):
        validate_image_upload(upload("huge.png", make_image(size=(800, 600)), "image/png"))


@pytest.mark.django_db
def test_variants_and_srcset(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    from apps.core.images import image_srcset
    from apps.projects.tests.factories import ProjectFactory

    project = ProjectFactory(
        cover_image=upload("c.png", make_image(size=(2400, 1800)), "image/png")
    )
    assert project.cover_image.name.endswith(".webp")
    srcset = image_srcset(project.cover_image)
    assert "_w400.webp" in srcset and "400w" in srcset


@pytest.mark.django_db
def test_cleanup_media_removes_orphans(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    (tmp_path / "junk").mkdir()
    orphan = tmp_path / "junk" / "orphan.webp"
    orphan.write_bytes(b"x")

    from django.core.management import call_command

    from apps.projects.tests.factories import ProjectFactory

    project = ProjectFactory(cover_image=upload("c.png", make_image(size=(500, 400)), "image/png"))
    call_command("cleanup_media")
    assert not orphan.exists()
    assert (tmp_path / project.cover_image.name).exists()


@pytest.mark.django_db
def test_variants_generated_for_webp_upload(tmp_path, settings):
    """Un upload déjà WebP doit quand même produire les variantes _w*.webp."""
    settings.MEDIA_ROOT = tmp_path
    from apps.core.images import image_srcset
    from apps.projects.tests.factories import ProjectFactory

    project = ProjectFactory(
        cover_image=upload("cover.webp", make_image(size=(2400, 1800), fmt="WEBP"), "image/webp")
    )
    srcset = image_srcset(project.cover_image)
    assert "400w" in srcset, srcset
