"""Secure file upload validation and storage service."""

from __future__ import annotations

import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps

from backend.config import PROJECT_ROOT, get_settings

ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}


async def validate_and_read_image(file: UploadFile) -> tuple[bytes, str, dict[str, int]]:
    """Validate extension, MIME type, byte size, and PIL pixel integrity of an uploaded image."""
    settings = get_settings()
    filename = Path(file.filename or "upload.jpg").name
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_image_extensions:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported file extension '{ext or 'none'}'. "
                f"Allowed: {', '.join(settings.allowed_image_extensions)}"
            ),
        )

    content_type = (file.content_type or "").lower()
    if content_type and not content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported Content-Type '{content_type}'. Must be an image.",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    raw_bytes = await file.read(max_bytes + 1)
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {settings.max_upload_mb} MB.",
        )

    try:
        buf = io.BytesIO(raw_bytes)
        with Image.open(buf) as im:
            fmt = (im.format or "").upper()
            im.verify()
        if fmt not in ALLOWED_PIL_FORMATS:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported image format '{fmt}'. Allowed: JPEG, PNG, WEBP.",
            )
        buf.seek(0)
        with Image.open(buf) as im:
            oriented = ImageOps.exif_transpose(im)
            width, height = oriented.size
            if width <= 0 or height <= 0:
                raise ValueError("Zero image dimensions")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Corrupted or invalid image file ({type(exc).__name__}).",
        ) from exc

    return raw_bytes, filename, {"width": width, "height": height}


def save_uploaded_image(raw_bytes: bytes, original_filename: str) -> str:
    """Persist validated upload bytes with a safe UUID filename and return workspace-relative path."""
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(original_filename).suffix.lower()
    if ext not in settings.allowed_image_extensions:
        ext = ".jpg"
    dest = settings.upload_dir / f"{uuid.uuid4().hex}{ext}"
    dest.write_bytes(raw_bytes)
    try:
        return str(dest.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(dest)
