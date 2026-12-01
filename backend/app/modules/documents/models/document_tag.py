from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import String

from app.db.base import Base, TimestampMixin


class DocumentTag(Base, TimestampMixin):
    __tablename__ = "document_tags"
    __table_args__ = (
        UniqueConstraint(
            "document_id", "tag_id", name="uq_document_tags_document_id_tag_id"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    uuid: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"),
        nullable=False,
        index=True,
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("tags.id"), nullable=False, index=True
    )
