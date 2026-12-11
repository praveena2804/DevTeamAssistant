"""Part J: frozen artifacts (the API contract and the architecture package), append-only.

Revision ID: 0013_contract_freeze
Revises: 0012_requirements_review
Create Date: 2026-12-11

* ``frozen_artifacts``: one row per frozen file version: workspace path, SHA-256 of the exact bytes,
  the spec version it was built from and who froze it. The file service refuses agent writes to every
  frozen path of the project (HC-06, AC-J-04); a changed file is detected by its checksum. A path is
  frozen once per run (unique ``run_id`` + ``path``). Append-only: a freeze cannot be undone by editing.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013_contract_freeze"
down_revision: str | None = "0012_requirements_review"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLE = "frozen_artifacts"


def upgrade() -> None:
    op.create_table(
        _TABLE,
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("project_id", sa.String(40), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("run_id", sa.String(40), sa.ForeignKey("runs.id"), nullable=False, index=True),
        sa.Column("spec_version_id", sa.String(40), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("path", sa.String(300), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("frozen_by", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("run_id", "path", name="uq_frozen_artifacts_run_path"),
        sa.CheckConstraint("kind IN ('api_contract', 'architecture')", name="kind_values"),
    )
    op.execute(
        f"CREATE TRIGGER {_TABLE}_no_update BEFORE UPDATE ON {_TABLE} "
        f"BEGIN SELECT RAISE(ABORT, '{_TABLE} is append-only'); END"
    )
    op.execute(
        f"CREATE TRIGGER {_TABLE}_no_delete BEFORE DELETE ON {_TABLE} "
        f"BEGIN SELECT RAISE(ABORT, '{_TABLE} is append-only'); END"
    )


def downgrade() -> None:
    op.execute(f"DROP TRIGGER IF EXISTS {_TABLE}_no_delete")
    op.execute(f"DROP TRIGGER IF EXISTS {_TABLE}_no_update")
    op.drop_table(_TABLE)
