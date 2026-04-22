"""add memory evidence links

Revision ID: 20260421_0003
Revises: 20260421_0002
Create Date: 2026-04-21 18:25:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260421_0003"
down_revision = "20260421_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "memory_evidences",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("memory_id", sa.String(length=36), nullable=False),
        sa.Column("evidence_type", sa.String(length=50), nullable=False),
        sa.Column("source_id", sa.String(length=36), nullable=True),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["memory_id"], ["memory_items.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_memory_evidences_memory_id"), "memory_evidences", ["memory_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_memory_evidences_memory_id"), table_name="memory_evidences")
    op.drop_table("memory_evidences")
