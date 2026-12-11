"""Part I: requirements review (policy items + questions), single clarification submission, resolutions.

Revision ID: 0012_requirements_review
Revises: 0011_brd_analysis
Create Date: 2026-12-11

* ``requirements_reviews``: one per run (unique ``run_id``): the Requirements Policy Engine's classified
  items and the question set built by code. Append-only.
* ``clarification_submissions``: unique ``review_id``: the form is submitted **once** (Spec §5.4,
  AC-I-01); the database refuses a second submission even if the API and graph checks were bypassed.
* ``requirement_resolutions``: inline edits on the approval screen (one per highlighted item), each a
  user decision record. Append-only.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012_requirements_review"
down_revision: str | None = "0011_brd_analysis"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = ("requirements_reviews", "clarification_submissions", "requirement_resolutions")


def upgrade() -> None:
    op.create_table(
        "requirements_reviews",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("project_id", sa.String(40), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("run_id", sa.String(40), sa.ForeignKey("runs.id"), nullable=False, unique=True),
        sa.Column("analysis_task_id", sa.String(40), nullable=False),
        sa.Column("items", sa.JSON, nullable=False),
        sa.Column("questions", sa.JSON, nullable=False),
        sa.Column("overflow", sa.JSON, nullable=False),
        sa.Column("needs_form", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "clarification_submissions",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("project_id", sa.String(40), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("run_id", sa.String(40), sa.ForeignKey("runs.id"), nullable=False, index=True),
        sa.Column(
            "review_id", sa.String(40), sa.ForeignKey("requirements_reviews.id"), nullable=False, unique=True
        ),
        sa.Column("submitted_by", sa.String(40), nullable=False),
        sa.Column("answers", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "requirement_resolutions",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("project_id", sa.String(40), sa.ForeignKey("projects.id"), nullable=False, index=True),
        sa.Column("run_id", sa.String(40), sa.ForeignKey("runs.id"), nullable=False, index=True),
        sa.Column("review_id", sa.String(40), sa.ForeignKey("requirements_reviews.id"), nullable=False),
        sa.Column("item_key", sa.String(40), nullable=False),
        sa.Column("action", sa.String(10), nullable=False),
        sa.Column("text", sa.String(1000), nullable=True),
        sa.Column("decided_by", sa.String(40), nullable=False),
        sa.Column("spec_version_id", sa.String(40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("review_id", "item_key", name="uq_requirement_resolutions_review_item"),
        sa.CheckConstraint("action IN ('answer', 'exclude')", name="action_values"),
    )
    for table in _TABLES:
        op.execute(
            f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
            f"BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END"
        )
        op.execute(
            f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} "
            f"BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END"
        )


def downgrade() -> None:
    for table in reversed(_TABLES):
        op.execute(f"DROP TRIGGER IF EXISTS {table}_no_delete")
        op.execute(f"DROP TRIGGER IF EXISTS {table}_no_update")
        op.drop_table(table)
