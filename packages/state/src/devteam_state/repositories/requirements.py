"""Part I records: requirements review, the single clarification submission, inline resolutions.

All three tables are append-only (database triggers). The unique ``review_id`` on submissions is the
database layer of the single-submission rule (Spec §5.4); the API and the clarification gate check first.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from devteam_core.clock import Clock, system_clock
from devteam_core.ids import new_id
from devteam_state.models import ClarificationSubmissionRow, RequirementResolutionRow, RequirementsReviewRow


class RequirementsRecordError(ValueError):
    """A requirements record operation was refused (second submission, unknown review, ...)."""


def create_review(
    session: Session,
    *,
    project_id: str,
    run_id: str,
    analysis_task_id: str,
    items: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    overflow: list[str],
    clock: Clock = system_clock,
) -> RequirementsReviewRow:
    row = RequirementsReviewRow(
        id=new_id("rrv", clock),
        project_id=project_id,
        run_id=run_id,
        analysis_task_id=analysis_task_id,
        items=items,
        questions=questions,
        overflow=overflow,
        needs_form=bool(questions),
        created_at=clock.now(),
    )
    session.add(row)
    session.flush()
    return row


def review_for_run(session: Session, project_id: str, run_id: str) -> RequirementsReviewRow | None:
    return session.scalars(
        select(RequirementsReviewRow).where(
            RequirementsReviewRow.project_id == project_id, RequirementsReviewRow.run_id == run_id
        )
    ).first()


def get_review(session: Session, project_id: str, review_id: str) -> RequirementsReviewRow | None:
    row = session.get(RequirementsReviewRow, review_id)
    return row if row is not None and row.project_id == project_id else None


def submit(
    session: Session,
    *,
    review: RequirementsReviewRow,
    submitted_by: str,
    answers: list[dict[str, Any]],
    clock: Clock = system_clock,
) -> ClarificationSubmissionRow:
    """Record the one submission for ``review``. A second one is refused (also by the unique index)."""
    if not review.needs_form:
        raise RequirementsRecordError("this run has no clarification form")
    if submission_for_review(session, review.id) is not None:
        raise RequirementsRecordError("the clarification form was already submitted")
    row = ClarificationSubmissionRow(
        id=new_id("cls", clock),
        project_id=review.project_id,
        run_id=review.run_id,
        review_id=review.id,
        submitted_by=submitted_by,
        answers=answers,
        created_at=clock.now(),
    )
    session.add(row)
    try:
        session.flush()
    except IntegrityError:
        raise RequirementsRecordError("the clarification form was already submitted") from None
    return row


def submission_for_review(session: Session, review_id: str) -> ClarificationSubmissionRow | None:
    return session.scalars(
        select(ClarificationSubmissionRow).where(ClarificationSubmissionRow.review_id == review_id)
    ).first()


def get_submission(
    session: Session, project_id: str, submission_id: str
) -> ClarificationSubmissionRow | None:
    row = session.get(ClarificationSubmissionRow, submission_id)
    return row if row is not None and row.project_id == project_id else None


def add_resolution(
    session: Session,
    *,
    review: RequirementsReviewRow,
    item_key: str,
    action: str,
    text: str | None,
    decided_by: str,
    spec_version_id: str,
    clock: Clock = system_clock,
) -> RequirementResolutionRow:
    row = RequirementResolutionRow(
        id=new_id("rres", clock),
        project_id=review.project_id,
        run_id=review.run_id,
        review_id=review.id,
        item_key=item_key,
        action=action,
        text=text,
        decided_by=decided_by,
        spec_version_id=spec_version_id,
        created_at=clock.now(),
    )
    session.add(row)
    try:
        session.flush()
    except IntegrityError:
        raise RequirementsRecordError("this item was already resolved") from None
    return row


def resolutions(session: Session, review_id: str) -> list[RequirementResolutionRow]:
    return list(
        session.scalars(
            select(RequirementResolutionRow)
            .where(RequirementResolutionRow.review_id == review_id)
            .order_by(RequirementResolutionRow.created_at)
        )
    )
