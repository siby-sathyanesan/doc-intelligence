from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.modules.documents.models.document import Document
from app.modules.organisations.models.tag import Tag


class TagBrief(BaseModel):
    uuid: str
    name: str
    slug: str
    model_config = ConfigDict(from_attributes=True)


class DocumentResponse(BaseModel):
    uuid: str
    filename: str
    content_type: str
    size_bytes: int
    status: str
    summary: str | None
    metadata: dict[str, object] | None
    error: str | None
    tags: list[TagBrief]
    created_at: datetime


def document_response(document: Document, tags: list[Tag]) -> DocumentResponse:
    return DocumentResponse(
        uuid=document.uuid,
        filename=document.filename,
        content_type=document.content_type,
        size_bytes=document.size_bytes,
        status=document.status,
        summary=document.summary,
        metadata=document.extracted_metadata,
        error=document.error_message,
        tags=[TagBrief.model_validate(tag) for tag in tags],
        created_at=document.created_at,
    )
