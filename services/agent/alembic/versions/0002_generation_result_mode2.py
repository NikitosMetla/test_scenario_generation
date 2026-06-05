from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "generation_result",
        sa.Column("auto_test_code", sa.Text(), nullable=True),
        schema="agent",
    )
    op.add_column(
        "generation_result",
        sa.Column("test_framework", sa.String(128), nullable=True),
        schema="agent",
    )


def downgrade() -> None:
    op.drop_column("generation_result", "test_framework", schema="agent")
    op.drop_column("generation_result", "auto_test_code", schema="agent")
