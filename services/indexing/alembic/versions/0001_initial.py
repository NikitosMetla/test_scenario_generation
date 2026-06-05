from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "document",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_name", sa.String(512), nullable=False),
        sa.Column("doc_type", sa.String(128), nullable=False),
        sa.Column("sha256", sa.CHAR(64), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("is_actual", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("sha256", name="uq_document_sha256"),
        schema="indexing",
    )
    op.create_index("ix_document_doc_type", "document", ["doc_type"], schema="indexing")
    op.create_table(
        "ingest_job",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="queued"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["document_id"], ["indexing.document.id"], ondelete="CASCADE"
        ),
        schema="indexing",
    )
    op.create_index(
        "ix_ingest_job_document_id", "ingest_job", ["document_id"], schema="indexing"
    )
    op.create_index(
        "ix_ingest_job_status", "ingest_job", ["status"], schema="indexing"
    )


def downgrade() -> None:
    op.drop_table("ingest_job", schema="indexing")
    op.drop_table("document", schema="indexing")
