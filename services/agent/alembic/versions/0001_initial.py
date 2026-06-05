from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "generation_request",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("request_uuid", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("component_id", sa.String(255), nullable=False),
        sa.Column("component_description", sa.Text(), nullable=False),
        sa.Column(
            "params",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("initiator", sa.String(128), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="queued"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint(
            "request_uuid", name="uq_generation_request_request_uuid"
        ),
        schema="agent",
    )
    op.create_index(
        "ix_generation_request_status",
        "generation_request",
        ["status"],
        schema="agent",
    )
    op.create_table(
        "generation_result",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("request_id", sa.BigInteger(), nullable=False),
        sa.Column("test_cases", postgresql.JSONB(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column(
            "finished_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["request_id"], ["agent.generation_request.id"], ondelete="CASCADE"
        ),
        schema="agent",
    )
    op.create_index(
        "ix_generation_result_request_id",
        "generation_result",
        ["request_id"],
        schema="agent",
    )
    op.create_table(
        "agent_iteration",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("request_id", sa.BigInteger(), nullable=False),
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("tool", sa.String(128), nullable=True),
        sa.Column("input", postgresql.JSONB(), nullable=True),
        sa.Column("output", postgresql.JSONB(), nullable=True),
        sa.Column(
            "ts",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["request_id"], ["agent.generation_request.id"], ondelete="CASCADE"
        ),
        schema="agent",
    )
    op.create_index(
        "ix_agent_iteration_request_id",
        "agent_iteration",
        ["request_id"],
        schema="agent",
    )


def downgrade() -> None:
    op.drop_table("agent_iteration", schema="agent")
    op.drop_table("generation_result", schema="agent")
    op.drop_table("generation_request", schema="agent")
