"""organisation_members_multi_org

Revision ID: 20261201143700
Revises: 20261130180055
Create Date: 2026-12-01 14:37:00.385838+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20261201143700"
down_revision: Union[str, Sequence[str], None] = "20261130180055"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "organisation_members",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("uuid", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organisation_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name=op.f("fk_organisation_members_organisation_id_organisations"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_organisation_members_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_organisation_members")),
        sa.UniqueConstraint(
            "user_id",
            "organisation_id",
            name="uq_organisation_members_user_id_organisation_id",
        ),
        sa.UniqueConstraint("uuid", name=op.f("uq_organisation_members_uuid")),
    )
    op.create_index(
        op.f("ix_organisation_members_organisation_id"),
        "organisation_members",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_organisation_members_user_id"),
        "organisation_members",
        ["user_id"],
        unique=False,
    )
    op.execute(
        """
        INSERT INTO organisation_members (uuid, user_id, organisation_id, role)
        SELECT
            gen_random_uuid()::text,
            u.id,
            u.organisation_id,
            CASE WHEN u.role IN ('member', 'viewer') THEN u.role ELSE 'member' END
        FROM users u
        WHERE u.organisation_id IS NOT NULL
        """
    )
    op.drop_index(
        op.f("uq_join_requests_user_pending"),
        table_name="join_requests",
        postgresql_where="((status)::text = 'pending'::text)",
    )
    op.create_index(
        "uq_join_requests_user_org_pending",
        "join_requests",
        ["user_id", "organisation_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.drop_index(op.f("ix_users_organisation_id"), table_name="users")
    op.drop_constraint(
        op.f("fk_users_organisation_id_organisations"), "users", type_="foreignkey"
    )
    op.drop_column("users", "organisation_id")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        "users",
        sa.Column("organisation_id", sa.INTEGER(), autoincrement=False, nullable=True),
    )
    op.execute(
        """
        UPDATE users u
        SET organisation_id = m.organisation_id
        FROM (
            SELECT DISTINCT ON (user_id) user_id, organisation_id
            FROM organisation_members
            ORDER BY user_id, id
        ) m
        WHERE u.id = m.user_id
        """
    )
    op.create_foreign_key(
        op.f("fk_users_organisation_id_organisations"),
        "users",
        "organisations",
        ["organisation_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_users_organisation_id"), "users", ["organisation_id"], unique=False
    )
    op.drop_index(
        "uq_join_requests_user_org_pending",
        table_name="join_requests",
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_index(
        op.f("uq_join_requests_user_pending"),
        "join_requests",
        ["user_id"],
        unique=True,
        postgresql_where="((status)::text = 'pending'::text)",
    )
    op.drop_index(
        op.f("ix_organisation_members_user_id"), table_name="organisation_members"
    )
    op.drop_index(
        op.f("ix_organisation_members_organisation_id"),
        table_name="organisation_members",
    )
    op.drop_table("organisation_members")
