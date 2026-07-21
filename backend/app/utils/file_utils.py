import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".csv", ".txt"}
MAX_FILE_SIZE_MB = 25


def validate_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    return ext


async def save_upload(file: UploadFile) -> tuple[Path, float]:
    """Streams an UploadFile to disk under a UUID-prefixed name. Returns (path, size_kb)."""
    ext = validate_extension(file.filename)
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = settings.upload_path / unique_name

    size_bytes = 0
    with open(dest, "wb") as out:
        while chunk := await file.read(1024 * 1024):
            size_bytes += len(chunk)
            if size_bytes > MAX_FILE_SIZE_MB * 1024 * 1024:
                out.close()
                dest.unlink(missing_ok=True)
                raise ValueError(f"File exceeds {MAX_FILE_SIZE_MB}MB limit")
            out.write(chunk)

    return dest, round(size_bytes / 1024, 2)
