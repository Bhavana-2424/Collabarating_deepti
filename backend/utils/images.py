"""Validate and re-encode private JPEG/PNG/WebP uploads without source metadata."""
import base64
from io import BytesIO

from fastapi import HTTPException
from PIL import Image, ImageOps


def decode_jpeg(encoded: str, *, max_bytes: int, max_side: int) -> bytes:
    try:
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > max_bytes:
            raise ValueError("File too large")
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError("Image exceeds 16 megapixels")
            normalized = ImageOps.exif_transpose(image).convert("RGB")
            normalized.thumbnail((max_side, max_side))
            normalized.info.clear()
            output = BytesIO()
            normalized.save(output, format="JPEG", quality=88)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(422, f"Use a JPEG, PNG or WebP image under {max_bytes // 1_000_000} MB and up to 16 megapixels") from error
    return output.getvalue()
