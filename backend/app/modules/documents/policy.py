from app.core.config import settings


def allowed_extensions() -> set[str]:
    raw = settings.ALLOWED_DOCUMENT_EXTENSIONS
    return {
        ext if ext.startswith(".") else f".{ext}"
        for ext in (piece.strip().lower() for piece in raw.split(","))
        if ext
    }