"""Build plan and architecture view (Part J, FR-018…FR-020): read-only.

``GET …/plan`` returns the accepted task DAG with its requirement coverage, whether the deterministic
template fallback was used (and why), the frozen contract files with their checksums, and any contract
rejections (for example stack drift) recorded by the orchestrator. Every value comes from SQLite records
written by code; the API never runs a graph or a model.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from devteam_api.deps import DbSession, ProjectUser, api_error, limit_rate
from devteam_api.routers.runs import RUN_PATH, load_run
from devteam_api.schemas import ERROR_RESPONSES, ErrorResponse
from devteam_state.models import AgentTaskRow, AuditEvent
from devteam_state.repositories import frozen as frozen_repo
from devteam_state.repositories import orchestration as orch
from devteam_state.repositories import spec_versions as specs

router = APIRouter(
    prefix="/api", tags=["plan"], dependencies=[Depends(limit_rate)], responses=ERROR_RESPONSES
)
_ERRORS: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse, "description": "Not found"}}


class PlanTaskOut(BaseModel):
    task_id: str
    agent_type: str
    operation_id: str
    objective: str
    requirement_ids: list[str]
    depends_on: list[str]
    status: str


class FrozenFileOut(BaseModel):
    path: str
    kind: str
    sha256: str
    frozen_at: str


class ContractEventOut(BaseModel):
    action: str
    at: str
    details: dict[str, Any] = Field(default_factory=dict)


class PlanOut(BaseModel):
    plan_id: str
    source: str
    fallback: bool
    fallback_reason: str | None = None
    spec_version_id: str
    tasks: list[PlanTaskOut]
    coverage: dict[str, list[str]]
    uncovered: list[str]
    frozen: list[FrozenFileOut]
    contract_events: list[ContractEventOut]


_CONTRACT_ACTIONS = ("contract.frozen", "contract.rejected", "contract.tampered")


@router.get(f"{RUN_PATH}/plan", response_model=PlanOut, name="run.plan", responses=_ERRORS)
def read_plan(project_id: str, run_id: str, db: DbSession, _: ProjectUser) -> PlanOut:
    run = load_run(db, project_id, run_id)
    plan = orch.latest_plan(db, project_id, run.id)
    if plan is None:
        raise api_error(status.HTTP_404_NOT_FOUND, "plan.not_found", "No build plan has been accepted yet.")
    spec = specs.get_spec_version(db, project_id, plan.spec_version_id)
    in_scope = [str(k) for k in (spec.payload.get("in_scope", []) if spec is not None else [])]
    statuses = {
        row.id: row.status for row in db.scalars(select(AgentTaskRow).where(AgentTaskRow.run_id == run.id))
    }
    tasks = [
        PlanTaskOut(
            task_id=t["task_id"],
            agent_type=t["agent_type"],
            operation_id=t["operation_id"],
            objective=t["objective"],
            requirement_ids=list(t.get("requirement_ids", [])),
            depends_on=list(t.get("depends_on", [])),
            status=statuses.get(t["task_id"], t.get("status", "pending")),
        )
        for t in plan.payload.get("tasks", [])
    ]
    coverage = {key: [t.task_id for t in tasks if key in t.requirement_ids] for key in in_scope}
    fallback = db.scalars(
        select(AuditEvent)
        .where(AuditEvent.action == "plan.template_fallback", AuditEvent.target_id == plan.id)
        .order_by(AuditEvent.ts.desc())
    ).first()
    events = db.scalars(
        select(AuditEvent)
        .where(
            AuditEvent.project_id == project_id,
            AuditEvent.target_id == run.id,
            AuditEvent.action.in_(_CONTRACT_ACTIONS),
        )
        .order_by(AuditEvent.ts)
    )
    return PlanOut(
        plan_id=plan.id,
        source=plan.source,
        fallback=fallback is not None,
        fallback_reason=None if fallback is None else str(fallback.details.get("reason", ""))[:300],
        spec_version_id=plan.spec_version_id,
        tasks=tasks,
        coverage=coverage,
        uncovered=[key for key, ids in coverage.items() if not ids],
        frozen=[
            FrozenFileOut(path=r.path, kind=r.kind, sha256=r.sha256, frozen_at=r.created_at.isoformat())
            for r in frozen_repo.for_run(db, project_id, run.id)
        ],
        contract_events=[
            ContractEventOut(action=e.action, at=e.ts.isoformat(), details=dict(e.details or {}))
            for e in events
        ],
    )
