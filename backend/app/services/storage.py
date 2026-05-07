# File storage abstraction — local filesystem for dev, S3-compatible for production.
import os
import uuid
from pathlib import Path

import structlog

from app.config import settings

logger = structlog.get_logger()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".pdf"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


def _local_base() -> Path:
    base = Path(settings.LOCAL_STORAGE_PATH)
    base.mkdir(parents=True, exist_ok=True)
    return base


# Magic-byte signatures keyed by extension. We check the actual content prefix
# rather than trusting the filename — defends against a renamed `.exe` posing as
# `.jpg`. Each value is a list of accepted byte prefixes for that type.
_MAGIC_BYTES: dict[str, list[bytes]] = {
    ".jpg":  [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".png":  [b"\x89PNG\r\n\x1a\n"],
    ".pdf":  [b"%PDF-"],
    # HEIC/HEIF: ISO base-media-format box "ftyp" at offset 4, brand "heic"/"heix"/"mif1" etc.
    # We check the generic "ftyp" marker; brand validation is best-effort.
    ".heic": [b"ftyp"],  # checked at offset 4, see _matches_magic
}


def _matches_magic(content: bytes, ext: str) -> bool:
    """Return True if the file's first bytes match the expected signature for ext."""
    sigs = _MAGIC_BYTES.get(ext)
    if not sigs:
        return False
    if ext == ".heic":
        return len(content) >= 12 and content[4:8] == b"ftyp"
    return any(content.startswith(sig) for sig in sigs)


def validate_upload(filename: str, size: int, content: bytes | None = None) -> None:
    """Validate filename extension, size, and (when given) content magic bytes.

    Raises ValueError on any failure. `content` is optional only for legacy
    callers — production code should always pass it so a renamed binary cannot
    bypass the extension allowlist.
    """
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"File type '{ext}' not allowed. Accepted: {', '.join(ALLOWED_EXTENSIONS)}")
    if size > MAX_FILE_SIZE:
        raise ValueError(f"File too large ({size // (1024*1024)} MB). Max is 20 MB.")
    if size <= 0:
        raise ValueError("Empty file")
    if content is not None and not _matches_magic(content, ext):
        raise ValueError(
            f"File contents do not match the '{ext}' extension. "
            f"Refusing the upload as a security precaution."
        )


def save_upload(content: bytes, original_filename: str, submission_id: uuid.UUID, page_number: int) -> tuple[str, str]:
    """
    Persist uploaded bytes to storage.
    Returns (storage_key, absolute_path).
    storage_key is a relative path usable regardless of backend.
    """
    ext = Path(original_filename).suffix.lower()
    storage_key = f"submissions/{submission_id}/page_{page_number:03d}{ext}"

    if settings.STORAGE_BACKEND == "local":
        dest = _local_base() / storage_key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        abs_path = str(dest.resolve())
        logger.info("file_saved_local", storage_key=storage_key, size=len(content))
        return storage_key, abs_path

    # S3 / MinIO path (Phase 4+)
    raise NotImplementedError("S3 storage not wired up yet — set STORAGE_BACKEND=local")
