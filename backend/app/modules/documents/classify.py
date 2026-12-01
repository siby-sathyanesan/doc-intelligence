import json

import httpx

from app.core.config import settings


def parse_classification(raw: str, allowed: set[str]) -> tuple[str, list[str]]:
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("model returned no JSON")
    data = json.loads(raw[start : end + 1])
    if not isinstance(data, dict):
        raise TypeError("model returned no JSON object")
    summary = str(data.get("summary") or "").strip()
    if not summary:
        raise ValueError("model returned an empty summary")
    slugs: list[str] = []
    tag_slugs = data.get("tag_slugs") or []
    if not isinstance(tag_slugs, list):
        raise TypeError("model returned invalid tag_slugs")
    for slug in tag_slugs:
        if isinstance(slug, str) and slug in allowed and slug not in slugs:
            slugs.append(slug)
    return summary, slugs


async def summarise(text: str, allowed: set[str]) -> tuple[str, list[str]]:
    clipped = text[: settings.TEXT_CHAR_LIMIT]
    slug_list = ", ".join(sorted(allowed)) or "(none)"
    prompt = (
        "Classify the document. Reply with JSON only, using this shape: "
        '{"summary": "one paragraph", "tag_slugs": ["slug"]}. '
        f"tag_slugs may only contain these slugs: {slug_list}. "
        "Use an empty list when none fit.\n\n"
        f"Document:\n{clipped}"
    )
    payload = {
        "model": settings.OLLAMA_MODEL,
        "stream": False,
        "format": "json",
        "think": False,
        "messages": [
            {"role": "system", "content": "Reply with JSON only."},
            {"role": "user", "content": prompt},
        ],
    }
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat"
    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        content = response.json().get("message", {}).get("content")
    if not isinstance(content, str):
        raise TypeError("model returned no text")
    return parse_classification(content, allowed)
