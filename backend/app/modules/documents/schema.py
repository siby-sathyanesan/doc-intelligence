from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.documents.models.document import Document
from app.modules.organisations.models.tag import Tag


class TagBrief(BaseModel):
    uuid: str
    name: str
    slug: str
    model_config = ConfigDict(from_attributes=True)


class DocumentConstraintsResponse(BaseModel):
    max_upload_bytes: int
    allowed_extensions: list[str]


class DocumentPresignRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(default="application/octet-stream", max_length=127)
    size_bytes: int = Field(gt=0)


class DocumentPresignResponse(BaseModel):
    document_uuid: str
    upload_url: str
    headers: dict[str, str]


class DocumentCompleteRequest(DocumentPresignRequest):
    document_uuid: str = Field(min_length=36, max_length=36)


class DocumentResponse(BaseModel):
    uuid: str
    name: str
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
        name=document.name,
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
