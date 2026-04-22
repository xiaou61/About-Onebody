"""add runtime relationship and profile state tables

Revision ID: 20260422_0004
Revises: 20260421_0003
Create Date: 2026-04-22 20:10:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260422_0004"
down_revision = "20260421_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "relationship_states",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("agent_id", sa.String(length=36), nullable=False),
        sa.Column("session_id", sa.String(length=36), nullable=True),
        sa.Column("trust", sa.Float(), nullable=False),
        sa.Column("intimacy", sa.Float(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"]),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_id", name="uq_relationship_states_agent_id"),
    )
    op.create_index(
        op.f("ix_relationship_states_agent_id"),
        "relationship_states",
        ["agent_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_relationship_states_session_id"),
        "relationship_states",
        ["session_id"],
        unique=False,
    )

    op.create_table(
        "profile_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("agent_id", sa.String(length=36), nullable=False),
        sa.Column("session_id", sa.String(length=36), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("memory_count", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"]),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_id", name="uq_profile_snapshots_agent_id"),
    )
    op.create_index(op.f("ix_profile_snapshots_agent_id"), "profile_snapshots", ["agent_id"], unique=False)
    op.create_index(op.f("ix_profile_snapshots_session_id"), "profile_snapshots", ["session_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_profile_snapshots_session_id"), table_name="profile_snapshots")
    op.drop_index(op.f("ix_profile_snapshots_agent_id"), table_name="profile_snapshots")
    op.drop_table("profile_snapshots")
    op.drop_index(op.f("ix_relationship_states_session_id"), table_name="relationship_states")
    op.drop_index(op.f("ix_relationship_states_agent_id"), table_name="relationship_states")
    op.drop_table("relationship_states")
