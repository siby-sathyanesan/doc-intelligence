import re

from app.core.exceptions import BadRequestError


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    if not slug:
        raise BadRequestError("Name must contain letters or numbers")
    return slug[:200]
