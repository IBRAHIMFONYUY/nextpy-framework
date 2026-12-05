"""
NextPy image pipeline — upload → validated, resized, WebP variants.

Usage from an API route or server action::

    from nextpy.utils import images

    result = await images.save_image(upload, directory="gallery")
    # result = {"url": "/uploads/gallery/abc.webp", "width": ..., "height": ...,
    #           "variants": [{"width": 400, "url": "..."}, ...]}

Variants are generated at the widths in ``widths`` (capped at the source
width) and served from the same ``/uploads`` static mount as regular files.
"""

import io
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from .file_upload import UPLOAD_DIR, _safe_filename, get_upload_url

IMAGE_CONTENT_TYPES = {
    "image/jpeg", "image/jpg", "image/png", "image/webp",
    "image/gif", "image/avif", "image/bmp", "image/tiff",
}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp", ".tif", ".tiff"}

DEFAULT_WIDTHS = (400, 800, 1600)
DEFAULT_MAX_WIDTH = 2048
WEBP_QUALITY = 82


def is_image(filename: str, content_type: str = "") -> bool:
    """Return True when the upload looks like a supported image."""
    if content_type and content_type.lower() in IMAGE_CONTENT_TYPES:
        return True
    return Path(filename or "").suffix.lower() in IMAGE_EXTENSIONS


async def save_image(
    upload: Any,
    directory: str = "images",
    *,
    max_width: int = DEFAULT_MAX_WIDTH,
    widths: tuple = DEFAULT_WIDTHS,
    quality: int = WEBP_QUALITY,
    keep_original: bool = False,
) -> Dict[str, Any]:
    """Stream an uploaded image to disk as WebP + responsive variants.

    ``upload`` is a FastAPI ``UploadFile`` (or any object with ``read``).
    Returns metadata including public URLs under ``/uploads``.
    """
    from PIL import Image, ImageOps

    filename = getattr(upload, "filename", None) or "image"
    content_type = getattr(upload, "content_type", "") or ""
    if not is_image(filename, content_type):
        raise ValueError(f"Not a supported image: {filename} ({content_type})")

    data = await upload.read()
    if not data:
        raise ValueError("Empty upload")

    try:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)
        img.load()
    except Exception as e:
        raise ValueError(f"Could not decode image: {e}")

    # Normalize to RGB/RGBA for WebP
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() or img.mode == "P" else "RGB")

    src_w, src_h = img.size
    target_w = min(src_w, max_width)
    if target_w != src_w:
        ratio = target_w / src_w
        img = img.resize((target_w, max(1, round(src_h * ratio))), Image.LANCZOS)

    directory = re.sub(r"[^A-Za-z0-9._-]", "_", directory or "images") or "images"
    out_dir = UPLOAD_DIR / directory / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    base = f"{uuid.uuid4().hex[:12]}"

    def _save(im: Image.Image, width: int) -> str:
        name = f"{base}-{width}.webp" if width != target_w else f"{base}.webp"
        path = out_dir / name
        im.save(path, "WEBP", quality=quality, method=6)
        return get_upload_url(f"{directory}/processed/{name}")

    main_url = _save(img, target_w)

    variants: List[Dict[str, Any]] = []
    for w in sorted(set(widths)):
        if w >= target_w:
            continue
        ratio = w / target_w
        small = img.resize((w, max(1, round(img.size[1] * ratio))), Image.LANCZOS)
        variants.append({"width": w, "url": _save(small, w)})

    result: Dict[str, Any] = {
        "url": main_url,
        "width": img.size[0],
        "height": img.size[1],
        "format": "webp",
        "variants": variants,
        "original_name": filename,
    }

    if keep_original:
        orig_dir = UPLOAD_DIR / directory
        orig_dir.mkdir(parents=True, exist_ok=True)
        orig_name = _safe_filename(Path(filename).stem + Path(filename).suffix.lower())
        orig_path = orig_dir / orig_name
        with open(orig_path, "wb") as f:
            f.write(data)
        result["original_url"] = get_upload_url(f"{directory}/{orig_name}")

    return result
