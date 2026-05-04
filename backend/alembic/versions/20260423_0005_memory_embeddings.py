"""add memory embedding cache table

Revision ID: 20260423_0005
Revises: 20260422_0004
Create Date: 2026-04-23 09:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260423_0005"
down_revision = "20260422_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "memory_embeddings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("memory_id", sa.String(length=36), nullable=False),
        sa.Column("embedding_model", sa.String(length=120), nullable=False),
        sa.Column("summary_hash", sa.String(length=64), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("vector_json", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["memory_id"], ["memory_items.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("memory_id", "embedding_model", name="uq_memory_embeddings_memory_model"),
    )
    op.create_index(op.f("ix_memory_embeddings_embedding_model"), "memory_embeddings", ["embedding_model"], unique=False)
    op.create_index(op.f("ix_memory_embeddings_memory_id"), "memory_embeddings", ["memory_id"], unique=False)
    op.create_index(op.f("ix_memory_embeddings_summary_hash"), "memory_embeddings", ["summary_hash"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_memory_embeddings_summary_hash"), table_name="memory_embeddings")
    op.drop_index(op.f("ix_memory_embeddings_memory_id"), table_name="memory_embeddings")
    op.drop_index(op.f("ix_memory_embeddings_embedding_model"), table_name="memory_embeddings")
    op.drop_table("memory_embeddings")
