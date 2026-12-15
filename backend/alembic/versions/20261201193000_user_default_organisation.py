"""user_default_organisation

Revision ID: 20261201193000
Revises: 20261201143700
Create Date: 2026-12-01 19:30:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261201193000"
down_revision: Union[str, Sequence[str], None] = "20261201143700"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("default_organisation_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_users_default_organisation_id_organisations"),
        "users",
        "organisations",
        ["default_organisation_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_users_default_organisation_id"),
        "users",
        ["default_organisation_id"],
        unique=False,
    )
    op.execute(
        """
        UPDATE users u
        SET default_organisation_id = m.organisation_id
        FROM (
            SELECT DISTINCT ON (user_id) user_id, organisation_id
            FROM organisation_members
            ORDER BY user_id, id
        ) m
        WHERE u.id = m.user_id
        """
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_users_default_organisation_id"), table_name="users")
    op.drop_constraint(
        op.f("fk_users_default_organisation_id_organisations"),
        "users",
        type_="foreignkey",
    )
    op.drop_column("users", "default_organisation_id")