"""document name column

Revision ID: 20261211200000
Revises: 20261201193000
Create Date: 2026-12-11 20:00:00.000000+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261211200000"
down_revision: str | Sequence[str] | None = "20261201193000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("name", sa.String(length=200), nullable=True),
    )
    op.execute("UPDATE documents SET name = filename WHERE name IS NULL")
    op.alter_column("documents", "name", nullable=False)


def downgrade() -> None:
    op.drop_column("documents", "name")