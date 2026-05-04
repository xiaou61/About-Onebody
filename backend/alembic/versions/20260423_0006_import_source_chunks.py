"""add import source chunks

Revision ID: 20260423_0006
Revises: 20260423_0005
Create Date: 2026-04-23 10:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260423_0006"
down_revision = "20260423_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_source_chunks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("import_job_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("speaker", sa.String(length=120), nullable=False),
        sa.Column("content_text", sa.Text(), nullable=False),
        sa.Column("raw_timestamp", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["import_job_id"], ["import_jobs.id"]),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("import_job_id", "content_hash", name="uq_import_source_chunks_job_hash"),
    )
    op.create_index(op.f("ix_import_source_chunks_content_hash"), "import_source_chunks", ["content_hash"], unique=False)
    op.create_index(op.f("ix_import_source_chunks_import_job_id"), "import_source_chunks", ["import_job_id"], unique=False)
    op.create_index(op.f("ix_import_source_chunks_subject_id"), "import_source_chunks", ["subject_id"], unique=False)
    op.create_index(op.f("ix_import_source_chunks_user_id"), "import_source_chunks", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_import_source_chunks_user_id"), table_name="import_source_chunks")
    op.drop_index(op.f("ix_import_source_chunks_subject_id"), table_name="import_source_chunks")
    op.drop_index(op.f("ix_import_source_chunks_import_job_id"), table_name="import_source_chunks")
    op.drop_index(op.f("ix_import_source_chunks_content_hash"), table_name="import_source_chunks")
    op.drop_table("import_source_chunks")
