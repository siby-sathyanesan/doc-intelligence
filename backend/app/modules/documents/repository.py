from collections.abc import Sequence
from uuid import uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models.document import Document, DocumentStatus
from app.modules.documents.models.document_tag import DocumentTag
from app.modules.organisations.models.tag import Tag


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        document_uuid: str,
        organisation_id: int,
        uploaded_by_id: int,
        name: str,
        filename: str,
        content_type: str,
        storage_key: str,
        size_bytes: int,
    ) -> Document:
        document = Document(
            uuid=document_uuid,
            organisation_id=organisation_id,
            uploaded_by_id=uploaded_by_id,
            name=name,
            filename=filename,
            content_type=content_type,
            storage_key=storage_key,
            size_bytes=size_bytes,
            status=DocumentStatus.PENDING,
        )
        self.session.add(document)
        await self.session.flush()
        await self.session.refresh(document)
        return document

    async def get_by_uuid(self, document_uuid: str) -> Document | None:
        result = await self.session.execute(
            select(Document).where(Document.uuid == document_uuid)
        )
        return result.scalar_one_or_none()

    async def list_for_organisations(
        self,
        organisation_ids: list[int],
        skip: int,
        limit: int,
    ) -> Sequence[Document]:
        if not organisation_ids:
            return []
        result = await self.session.execute(
            select(Document)
            .where(Document.organisation_id.in_(organisation_ids))
            .order_by(Document.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def count_for_organisations(self, organisation_ids: list[int]) -> int:
        if not organisation_ids:
            return 0
        result = await self.session.execute(
            select(func.count())
            .select_from(Document)
            .where(Document.organisation_id.in_(organisation_ids))
        )
        return int(result.scalar_one())

    async def claim_pending(self, document_uuid: str) -> Document | None:
        result = await self.session.execute(
            update(Document)
            .where(
                Document.uuid == document_uuid,
                Document.status == DocumentStatus.PENDING,
            )
            .values(status=DocumentStatus.PROCESSING)
            .returning(Document.id)
        )
        document_id = result.scalar_one_or_none()
        await self.session.flush()
        if document_id is None:
            return None
        return await self.session.get(Document, document_id)

    async def tags_for_documents(self, document_ids: list[int]) -> dict[int, list[Tag]]:
        if not document_ids:
            return {}
        result = await self.session.execute(
            select(DocumentTag.document_id, Tag)
            .join(Tag, Tag.id == DocumentTag.tag_id)
            .where(DocumentTag.document_id.in_(document_ids))
            .order_by(Tag.name)
        )
        grouped: dict[int, list[Tag]] = {
            document_id: [] for document_id in document_ids
        }
        for document_id, tag in result.tuples().all():
            grouped.setdefault(document_id, []).append(tag)
        return grouped

    async def replace_tags(self, document_id: int, tag_ids: list[int]) -> None:
        await self.session.execute(
            delete(DocumentTag).where(DocumentTag.document_id == document_id)
        )
        for tag_id in tag_ids:
            self.session.add(
                DocumentTag(uuid=str(uuid4()), document_id=document_id, tag_id=tag_id)
            )
        await self.session.flush()

    async def count_tag_links(self, tag_id: int) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(DocumentTag)
            .where(DocumentTag.tag_id == tag_id)
        )
        return int(result.scalar_one())
