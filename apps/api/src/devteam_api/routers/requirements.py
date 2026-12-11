"""Requirements review, one-round clarification form and approval-screen inline edits (Part I, Spec §5.4).

* ``GET  …/requirements``: the classified items (criticality decided by code), the question set, whether the
  form was submitted, and the current draft's source-tagged Project Understanding summary.
* ``POST …/clarification``: the **single** submission (refused if repeated: API, unique DB row, gate).
* ``POST …/requirements/items/{item_key}/resolution``: decide or exclude one highlighted item; creates a
  new draft spec version (the approval binds to the latest draft). Approval itself stays on the gate route
  and is refused server-side while any critical item is unresolved.

The API never runs a graph or a model: it records the human input and queues the gate resume.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from devteam_api.deps import Audit, DbSession, ProjectUser, api_error, limit_rate
from devteam_api.routers.runs import RUN_PATH, load_run
from devteam_api.schemas import ERROR_RESPONSES, ErrorResponse
from devteam_orchestration import commands
from devteam_orchestration import requirements as flow
from devteam_state.repositories import requirements as req_repo

router = APIRouter(
    prefix="/api", tags=["requirements"], dependencies=[Depends(limit_rate)], responses=ERROR_RESPONSES
)
_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Not found"},
    409: {"model": ErrorResponse, "description": "Not allowed in the run's current state"},
    422: {"model": ErrorResponse, "description": "Answer does not fit the question"},
}
_STRICT = ConfigDict(extra="forbid")


class PolicyItemOut(BaseModel):
    key: str
    category: str
    kind: str
    criticality: str
    rule: str
    origin: str
    description: str
    options: list[str]


class QuestionOut(BaseModel):
    question_id: str
    item_keys: list[str]
    category: str
    kind: str
    prompt: str
    reason: str
    options: list[str]
    allow_other: bool
    allow_not_needed: bool
    impact_rank: int
    evidence: list[str]


class SummaryItemOut(BaseModel):
    text: str
    source: str
    source_ref: str | None = None
    key: str | None = None


class MergedItemOut(BaseModel):
    key: str
    outcome: str
    category: str
    criticality: str
    description: str
    decision: str | None = None
    source: str


class RequirementsOut(BaseModel):
    review_id: str
    needs_form: bool
    submitted: bool
    items: list[PolicyItemOut]
    questions: list[QuestionOut]
    overflow: list[str]
    spec_version_id: str | None = None
    spec_checksum: str | None = None
    unresolved: list[str] = Field(default_factory=list)
    merged: list[MergedItemOut] = Field(default_factory=list)
    summary: dict[str, list[SummaryItemOut]] = Field(default_factory=dict)


class AnswerIn(BaseModel):
    model_config = _STRICT
    question_id: str = Field(max_length=40)
    selected_options: list[str] = Field(default_factory=list, max_length=20)
    text: str | None = Field(default=None, max_length=1000)
    not_needed: bool = False


class ClarificationIn(BaseModel):
    model_config = _STRICT
    answers: list[AnswerIn] = Field(max_length=100)


class ClarificationOut(BaseModel):
    run_id: str
    submission_id: str


class ResolutionIn(BaseModel):
    model_config = _STRICT
    text: str | None = Field(default=None, max_length=1000)
    exclude: bool = False


class ResolutionOut(BaseModel):
    run_id: str
    spec_version_id: str
    unresolved: list[str]


def _evidence(refs: list[dict[str, Any]]) -> list[str]:
    out = []
    for ref in refs[:5]:
        label = str(ref.get("quote") or ref.get("chunk_id", ""))
        if ref.get("section"):
            label = f"{ref['section']}: {label}"
        out.append(label[:300])
    return out


@router.get(
    f"{RUN_PATH}/requirements", response_model=RequirementsOut, name="run.requirements", responses=_ERRORS
)
def read_requirements(project_id: str, run_id: str, db: DbSession, _: ProjectUser) -> RequirementsOut:
    load_run(db, project_id, run_id)
    review = req_repo.review_for_run(db, project_id, run_id)
    if review is None:
        raise api_error(status.HTTP_404_NOT_FOUND, "requirements.not_found", "No requirements review yet.")
    out = RequirementsOut(
        review_id=review.id,
        needs_form=review.needs_form,
        submitted=req_repo.submission_for_review(db, review.id) is not None,
        items=[
            PolicyItemOut(**{k: v for k, v in i.items() if k in PolicyItemOut.model_fields})
            for i in review.items
        ],
        questions=[
            QuestionOut(
                **{k: v for k, v in q.items() if k in QuestionOut.model_fields and k != "evidence"},
                evidence=_evidence(q.get("source_refs", [])),
            )
            for q in review.questions
        ],
        overflow=list(review.overflow),
    )
    draft = commands.draft_spec_for(db, project_id, run_id)
    if draft is not None and "summary" in draft.payload:
        out.spec_version_id, out.spec_checksum = draft.id, draft.checksum
        out.unresolved = list(draft.payload.get("unresolved", []))
        out.merged = [
            MergedItemOut(**{k: v for k, v in m.items() if k in MergedItemOut.model_fields})
            for m in draft.payload.get("merged", [])
        ]
        out.summary = {
            section: [SummaryItemOut(**i) for i in items]
            for section, items in draft.payload["summary"].items()
        }
    return out


@router.post(
    f"{RUN_PATH}/clarification",
    response_model=ClarificationOut,
    status_code=status.HTTP_201_CREATED,
    name="run.clarification_submit",
    responses=_ERRORS,
)
def submit_clarification(  # noqa: PLR0917 - FastAPI injects every parameter
    project_id: str,
    run_id: str,
    body: ClarificationIn,
    request: Request,
    db: DbSession,
    scope: Audit,
    principal: ProjectUser,
) -> ClarificationOut:
    load_run(db, project_id, run_id)
    scope.set(target_type="run", target_id=run_id, answers=len(body.answers))
    db.commit()  # release the read transaction: the submission is recorded in its own transaction
    try:
        submission_id = flow.submit_clarification(
            request.app.state.session_factory,
            principal,
            project_id=project_id,
            run_id=run_id,
            answers=[a.model_dump() for a in body.answers],
        )
    except flow.RequirementsCommandError as exc:
        raise api_error(exc.status, exc.code, exc.message) from None
    scope.set(submission_id=submission_id)
    return ClarificationOut(run_id=run_id, submission_id=submission_id)


@router.post(
    f"{RUN_PATH}/requirements/items/{{item_key}}/resolution",
    response_model=ResolutionOut,
    name="run.requirement_resolve",
    responses=_ERRORS,
)
def resolve_item(  # noqa: PLR0917 - FastAPI injects every parameter
    project_id: str,
    run_id: str,
    item_key: str,
    body: ResolutionIn,
    request: Request,
    db: DbSession,
    scope: Audit,
    principal: ProjectUser,
) -> ResolutionOut:
    load_run(db, project_id, run_id)
    scope.set(target_type="run", target_id=run_id, item_key=item_key[:40], exclude=body.exclude)
    db.commit()
    try:
        version_id, unresolved = flow.resolve_item(
            request.app.state.session_factory,
            principal,
            project_id=project_id,
            run_id=run_id,
            item_key=item_key[:40],
            text=body.text,
            exclude=body.exclude,
        )
    except flow.RequirementsCommandError as exc:
        raise api_error(exc.status, exc.code, exc.message) from None
    scope.set(spec_version_id=version_id)
    return ResolutionOut(run_id=run_id, spec_version_id=version_id, unresolved=unresolved)
