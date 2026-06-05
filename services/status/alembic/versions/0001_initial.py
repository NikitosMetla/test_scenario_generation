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
        "operation_status",
        sa.Column("request_id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("current_kind", sa.String(64), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        schema="status",
    )
    op.create_table(
        "status_event",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("request_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("progress", sa.Double(), nullable=True),
        sa.Column(
            "ts",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        schema="status",
    )
    op.create_index(
        "ix_status_event_request_id_ts",
        "status_event",
        ["request_id", "ts"],
        schema="status",
    )


def downgrade() -> None:
    op.drop_index("ix_status_event_request_id_ts", "status_event", schema="status")
    op.drop_table("status_event", schema="status")
    op.drop_table("operation_status", schema="status")
