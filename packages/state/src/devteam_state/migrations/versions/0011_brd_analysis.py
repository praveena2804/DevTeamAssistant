"""Part H: completed source-grounded BRD analyses and deterministic report checksums.

Revision ID: 0011_brd_analysis
Revises: 0010_feasibility
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_brd_analysis"
down_revision: str | None = "0010_feasibility"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "brd_analyses",
        sa.Column("id", sa.String(40), sa.ForeignKey("agent_tasks.id"), primary_key=True),
        sa.Column("project_id", sa.String(40), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("run_id", sa.String(40), sa.ForeignKey("runs.id"), nullable=False, index=True),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.Column("source_chunk_ids", sa.JSON, nullable=False),
        sa.Column("report_path", sa.String(240), nullable=False),
        sa.Column("report_checksum", sa.String(64), nullable=False),
        sa.Column("payload_checksum", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.execute(
        "CREATE TRIGGER brd_analyses_no_update BEFORE UPDATE ON brd_analyses "
        "BEGIN SELECT RAISE(ABORT, 'brd_analyses is append-only'); END"
    )
    op.execute(
        "CREATE TRIGGER brd_analyses_no_delete BEFORE DELETE ON brd_analyses "
        "BEGIN SELECT RAISE(ABORT, 'brd_analyses is append-only'); END"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS brd_analyses_no_delete")
    op.execute("DROP TRIGGER IF EXISTS brd_analyses_no_update")
    op.drop_table("brd_analyses")
