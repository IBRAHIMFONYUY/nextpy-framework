"""
NextPy File Upload Utilities
Handle file uploads with validation, streaming storage, and management
"""

import re
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import UploadFile


UPLOAD_DIR = Path("uploads")
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".pdf", ".txt", ".doc", ".docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
CHUNK_SIZE = 1024 * 1024  # 1MB streaming chunks — never loads whole file in memory


def _safe_filename(filename: str) -> str:
    """Strip path components and unsafe characters; prefix a short uuid
    so uploads never overwrite each other or escape the target directory."""
    name = Path(filename or "file").name
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    if not name or name.startswith("."):
        name = "file"
    return f"{uuid.uuid4().hex[:8]}_{name}"


def _resolve_inside_upload_dir(relative: str) -> Path:
    """Resolve ``relative`` (e.g. 'avatars/x.png') inside UPLOAD_DIR,
    rejecting path traversal."""
    base = UPLOAD_DIR.resolve()
    target = (base / relative).resolve()
    if base != target and base not in target.parents:
        raise ValueError("Invalid file path")
    return target


async def upload_file(
    file: UploadFile,
    directory: str = "general",
    max_size: int = MAX_FILE_SIZE,
) -> Optional[str]:
    """Stream an upload to disk with validation.

    Returns the path relative to ``UPLOAD_DIR`` (e.g. ``"avatars/x.png"``)
    suitable for :func:`get_upload_url` and :func:`delete_file`.
    """
    # Validate extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"File type {ext} not allowed")

    # Sanitize the directory segment too (no traversal via 'directory')
    directory = re.sub(r"[^A-Za-z0-9._-]", "_", directory or "general") or "general"

    upload_path = UPLOAD_DIR / directory
    upload_path.mkdir(parents=True, exist_ok=True)

    file_path = upload_path / _safe_filename(file.filename)
    relative = file_path.relative_to(UPLOAD_DIR).as_posix()

    total = 0
    try:
        with open(file_path, "wb") as f:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_size:
                    raise ValueError(f"File too large (max {max_size} bytes)")
                f.write(chunk)
        return relative
    except Exception:
        if file_path.exists():
            file_path.unlink()
        raise


async def delete_file(file_path: str) -> bool:
    """Delete an uploaded file. Accepts a path relative to ``UPLOAD_DIR``
    (as returned by :func:`upload_file`) or an absolute path inside it."""
    try:
        path = Path(file_path)
        if not path.is_absolute():
            path = _resolve_inside_upload_dir(file_path)
        else:
            base = UPLOAD_DIR.resolve()
            resolved = path.resolve()
            if base != resolved and base not in resolved.parents:
                return False
            path = resolved
        if path.exists() and path.is_file():
            path.unlink()
            return True
        return False
    except Exception:
        return False


def list_uploads(directory: str = "") -> List[dict]:
    """List uploaded files under ``UPLOAD_DIR`` (optionally a subdirectory).

    Returns dicts with ``path`` (relative), ``url``, ``filename``, ``size``
    (bytes) and ``modified`` (ISO timestamp).
    """
    from datetime import datetime

    base = _resolve_inside_upload_dir(directory) if directory else UPLOAD_DIR.resolve()
    if not base.exists() or not base.is_dir():
        return []

    items = []
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(UPLOAD_DIR.resolve()).as_posix()
        stat = path.stat()
        items.append({
            "path": relative,
            "url": get_upload_url(relative),
            "filename": path.name,
            "size": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        })
    return items


def get_upload_url(file_path: str) -> str:
    """Get public URL for an uploaded file (served from ``/uploads``)."""
    return f"/uploads/{file_path.lstrip('/')}"
