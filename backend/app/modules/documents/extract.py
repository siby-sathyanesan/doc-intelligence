from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from app.modules.documents.policy import allowed_extensions


def uses_text_pipeline(filename: str) -> bool:
    suffix = Path(filename).suffix.lower()
    return suffix in {".txt", ".pdf"}


def file_metadata_only(filename: str, data: bytes) -> dict[str, object]:
    suffix = Path(filename).suffix.lower()
    return {
        "filename": Path(filename).name,
        "extension": suffix,
        "size_bytes": len(data),
        "extracted_text": False,
    }


def extract_text(filename: str, data: bytes) -> tuple[str, int | None, dict[str, object]]:
    suffix = Path(filename).suffix.lower()
    extra: dict[str, object] = {}
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages).strip()
        if reader.metadata:
            if reader.metadata.title:
                extra["title"] = str(reader.metadata.title)
            if reader.metadata.author:
                extra["author"] = str(reader.metadata.author)
        return text, len(reader.pages), extra
    if suffix == ".txt":
        text = data.decode("utf-8", errors="replace").strip()
        extra["char_count"] = len(text)
        extra["line_count"] = len(text.splitlines()) if text else 0
        return text, None, extra
    if suffix in allowed_extensions() and not uses_text_pipeline(filename):
        return "", None, file_metadata_only(filename, data)
    return data.decode("utf-8", errors="replace").strip(), None, {}