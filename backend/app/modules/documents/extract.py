from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


def extract_text(filename: str, data: bytes) -> tuple[str, int | None]:
    if Path(filename).suffix.lower() == ".pdf":
        reader = PdfReader(BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip(), len(reader.pages)
    return data.decode("utf-8", errors="replace").strip(), None
