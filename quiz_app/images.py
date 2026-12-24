"""Validate and load uploaded note images."""

from __future__ import annotations

import io
from typing import BinaryIO

from PIL import Image, UnidentifiedImageError

MAX_IMAGES = 3
MAX_IMAGE_MB = 10
ALLOWED_TYPES = ("jpg", "jpeg", "png", "webp")


class ImageValidationError(ValueError):
    """Raised when uploads can't be used."""


def load_images(files: list[BinaryIO]) -> list[Image.Image]:
    """Check count, size and format, and return RGB PIL images."""
    if not files:
        raise ImageValidationError("Upload at least one image of your notes.")
    if len(files) > MAX_IMAGES:
        raise ImageValidationError(f"Upload at most {MAX_IMAGES} images.")

    images: list[Image.Image] = []
    for f in files:
        name = getattr(f, "name", "image")
        data = f.getvalue() if hasattr(f, "getvalue") else f.read()
        if len(data) > MAX_IMAGE_MB * 1024 * 1024:
            raise ImageValidationError(f"{name} is larger than {MAX_IMAGE_MB} MB.")
        try:
            img = Image.open(io.BytesIO(data))
            img.load()
        except (UnidentifiedImageError, OSError) as exc:
            raise ImageValidationError(f"{name} is not a readable image.") from exc
        images.append(img.convert("RGB"))
    return images
