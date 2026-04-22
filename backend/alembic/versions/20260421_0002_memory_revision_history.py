"""add memory revision history

Revision ID: 20260421_0002
Revises: 20260420_0001
Create Date: 2026-04-21 18:05:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260421_0002"
down_revision = "20260420_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "memory_items",
        sa.Column("created_at", sa.DateTime(), nullable=True, server_default=sa.text("CURRENT_TIMESTAMP")),
    )

    op.create_table(
        "memory_revisions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("memory_id", sa.String(length=36), nullable=False),
        sa.Column("editor", sa.String(length=50), nullable=False),
        sa.Column("before_summary", sa.Text(), nullable=False),
        sa.Column("after_summary", sa.Text(), nullable=False),
        sa.Column("before_importance", sa.Float(), nullable=False),
        sa.Column("after_importance", sa.Float(), nullable=False),
        sa.Column("before_confidence", sa.Float(), nullable=False),
        sa.Column("after_confidence", sa.Float(), nullable=False),
        sa.Column("before_status", sa.String(length=50), nullable=False),
        sa.Column("after_status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["memory_id"], ["memory_items.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_memory_revisions_memory_id"), "memory_revisions", ["memory_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_memory_revisions_memory_id"), table_name="memory_revisions")
    op.drop_table("memory_revisions")
    op.drop_column("memory_items", "created_at")
