"""add import source chunk embedding cache

Revision ID: 20260423_0007
Revises: 20260423_0006
Create Date: 2026-04-23 11:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260423_0007"
down_revision = "20260423_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_source_chunk_embeddings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_chunk_id", sa.String(length=36), nullable=False),
        sa.Column("embedding_model", sa.String(length=120), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("vector_json", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["source_chunk_id"], ["import_source_chunks.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_chunk_id",
            "embedding_model",
            name="uq_import_source_chunk_embeddings_chunk_model",
        ),
    )
    op.create_index(
        op.f("ix_import_source_chunk_embeddings_content_hash"),
        "import_source_chunk_embeddings",
        ["content_hash"],
        unique=False,
    )
    op.create_index(
        op.f("ix_import_source_chunk_embeddings_embedding_model"),
        "import_source_chunk_embeddings",
        ["embedding_model"],
        unique=False,
    )
    op.create_index(
        op.f("ix_import_source_chunk_embeddings_source_chunk_id"),
        "import_source_chunk_embeddings",
        ["source_chunk_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_import_source_chunk_embeddings_source_chunk_id"), table_name="import_source_chunk_embeddings")
    op.drop_index(op.f("ix_import_source_chunk_embeddings_embedding_model"), table_name="import_source_chunk_embeddings")
    op.drop_index(op.f("ix_import_source_chunk_embeddings_content_hash"), table_name="import_source_chunk_embeddings")
    op.drop_table("import_source_chunk_embeddings")
