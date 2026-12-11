"""Part I: requirements review, one-round clarification and the Project Understanding draft (Spec §5.4).

Used by the ``requirements_finalizer`` node (graph) and by the run commands (API):

* :func:`ensure_review` runs the Requirements Policy Engine once per run (idempotent) and stores the
  classified items and the question set built by code.
* :func:`submit_clarification` records the **single** submission (API → here → unique DB row), audits it
  and queues the gate resume with the submission ID only (``GateResume``).
* :func:`compose_payload` turns the analysis, feasibility report and merged answers into the draft spec
  payload, including the source-tagged summary and the ``unresolved`` list that blocks approval.
* :func:`resolve_item` is the approval-screen inline edit: it re-runs the deterministic checks and
  creates a **new** draft spec version (versions are never rewritten); approval binds to the latest draft.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from devteam_core.clock import Clock, system_clock
from devteam_core.contracts.catalog import CapabilityCategory
from devteam_core.contracts.records import GapCategory, GapKind
from devteam_core.contracts.statuses import GateName, RunStatus
from devteam_harness.iam import Principal
from devteam_services import requirements_policy as rp
from devteam_services.catalog import CatalogError, load_catalog
from devteam_services.spec_freeze import build_summary
from devteam_state.models import AgentOutputRow, RequirementsReviewRow, Run
from devteam_state.repositories import analysis as analysis_repo
from devteam_state.repositories import audit
from devteam_state.repositories import feasibility as feasibility_repo
from devteam_state.repositories import orchestration as orch
from devteam_state.repositories import requirements as req_repo
from devteam_state.repositories import spec_versions as specs

_CATALOG_FOR: Mapping[GapCategory, tuple[CapabilityCategory, ...]] = {
    GapCategory.LOGIN: (CapabilityCategory.AUTH,),
    GapCategory.TECHNOLOGY: (
        CapabilityCategory.FRONTEND,
        CapabilityCategory.BACKEND,
        CapabilityCategory.DATABASE,
    ),
    GapCategory.DEPLOYMENT: (CapabilityCategory.DEPLOYMENT,),
    GapCategory.INTEGRATIONS: (CapabilityCategory.INTEGRATION,),
}
_SUPPORTED = {"supported", "supported_for_local_testing", "supported_for_static_frontend"}


class RequirementsCommandError(RuntimeError):
    def __init__(self, code: str, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def catalog_options() -> dict[GapCategory, tuple[str, ...]]:
    """Catalog-approved choices per topic (the only options offered for technology-like questions)."""
    try:
        catalog = load_catalog().catalog
    except CatalogError:
        return {}  # fail closed: no options offered; free text ("Other") remains
    return {
        topic: tuple(
            e.key.value for e in catalog.entries if e.category in cats and e.status.value in _SUPPORTED
        )
        for topic, cats in _CATALOG_FOR.items()
    }


def feasibility_inputs(
    session: Session, project_id: str, report_id: str | None
) -> list[rp.FeasibilityGapInput]:
    """Feasibility gaps and offered substitutions become critical items (D-01: accepted in Part I's form)."""
    if not report_id:
        return []
    stored = feasibility_repo.get_report(session, project_id, report_id)
    if stored is None:
        return []
    out: list[rp.FeasibilityGapInput] = []
    for item in stored.items:
        refs = tuple(r.model_dump(mode="json") for r in item.source_refs)
        if item.gap is not None:
            out.append(
                rp.FeasibilityGapInput(
                    item.item_id, item.gap.category, item.gap.kind, item.gap.description,
                    item.alternative.value if item.alternative else None, refs,
                )
            )  # fmt: skip
        elif item.substitution.value == "offered" and item.alternative is not None:
            out.append(
                rp.FeasibilityGapInput(
                    item.item_id,
                    GapCategory.TECHNOLOGY,
                    GapKind.UNCLEAR,
                    f"{item.subject_name} is not supported; use {item.alternative.value} instead?",
                    item.alternative.value,
                    refs,
                )
            )
    return out


def ensure_review(
    sessions: sessionmaker[Session],
    *,
    project_id: str,
    run_id: str,
    analysis_task_id: str,
    analysis: Mapping[str, Any],
    feasibility_report_id: str | None,
    clock: Clock = system_clock,
) -> RequirementsReviewRow:
    with sessions.begin() as session:
        existing = req_repo.review_for_run(session, project_id, run_id)
        if existing is not None:
            return existing
        items = rp.classify(
            analysis,
            feasibility_inputs(session, project_id, feasibility_report_id),
            options_by_category=catalog_options(),
        )
        qs = rp.build_questions(items)
        row = req_repo.create_review(
            session,
            project_id=project_id,
            run_id=run_id,
            analysis_task_id=analysis_task_id,
            items=[i.to_json() for i in items],
            questions=[q.to_json() for q in qs.questions],
            overflow=list(qs.overflow),
            clock=clock,
        )
        audit.append(
            session,
            action="requirements.reviewed",
            outcome="success",
            principal_id="service:requirements_policy",
            project_id=project_id,
            target_type="requirements_review",
            target_id=row.id,
            details={
                "run_id": run_id,
                "critical": sum(i.criticality.value == "critical" for i in items),
                "minor": sum(i.criticality.value == "minor" for i in items),
                "questions": len(qs.questions),
                "overflow": len(qs.overflow),
            },
            clock=clock,
        )
        session.expunge(row)
        return row


def merged_for(session: Session, review: RequirementsReviewRow) -> tuple[rp.MergedItem, ...]:
    items = rp.items_from_json(review.items)
    qs = rp.questions_from_json(review.questions, review.overflow)
    submission = req_repo.submission_for_review(session, review.id)
    answers = [_answer(a) for a in (submission.answers if submission else [])]
    return rp.merge_answers(items, qs, answers)


def _answer(raw: Mapping[str, Any]) -> rp.Answer:
    return rp.Answer(
        question_id=str(raw["question_id"]),
        selected_options=tuple(raw.get("selected_options", ())),
        text=raw.get("text"),
        not_needed=bool(raw.get("not_needed", False)),
    )


def compose_payload(
    session: Session,
    *,
    project_id: str,
    base: Mapping[str, Any],
    merged: Sequence[rp.MergedItem],
) -> dict[str, Any]:
    """``base`` holds the scope keys and references; the summary is rebuilt from the stored records."""
    analysis = _analysis(session, project_id, str(base["analysis_task_id"]))
    feasibility_items: list[dict[str, Any]] = []
    report_id = base.get("feasibility_report_id")
    if report_id:
        stored = feasibility_repo.get_report(session, project_id, str(report_id))
        if stored is not None:
            feasibility_items = [i.model_dump(mode="json") for i in stored.items]
    merged_json = [m.to_json() for m in merged]
    payload = dict(base)
    payload["merged"] = merged_json
    payload["unresolved"] = list(rp.unresolved(merged))
    payload["summary"] = build_summary(
        analysis,
        in_scope=list(base.get("in_scope", [])),
        excluded=list(base.get("excluded", [])),
        blocked_by_feasibility=list(base.get("blocked_by_feasibility", [])),
        feasibility_items=feasibility_items,
        merged=merged_json,
    )
    return payload


def _analysis(session: Session, project_id: str, analysis_task_id: str) -> dict[str, Any]:
    row = analysis_repo.get(session, project_id, analysis_task_id)
    if row is not None:
        return analysis_repo.load_output(row).model_dump(mode="json")
    output = session.get(AgentOutputRow, analysis_task_id)
    return dict(output.payload) if output is not None and output.project_id == project_id else {}


# ------------------------------------------------------------------------------------------- commands


def _waiting_run(session: Session, project_id: str, run_id: str, gate: GateName) -> Run:
    run = session.get(Run, run_id)
    if run is None or run.project_id != project_id:
        raise RequirementsCommandError("run.not_found", "Run not found.", 404)
    if run.status != RunStatus.WAITING_FOR_HUMAN.value or run.pending_gate != gate.value:
        raise RequirementsCommandError("gate.not_pending", f"The run is not waiting at {gate.value}.")
    return run


def submit_clarification(
    sessions: sessionmaker[Session],
    principal: Principal,
    *,
    project_id: str,
    run_id: str,
    answers: Sequence[Mapping[str, Any]],
    clock: Clock = system_clock,
) -> str:
    """Record the one submission and queue the clarification gate resume. Returns the submission ID."""
    try:
        with sessions.begin() as session:
            _waiting_run(session, project_id, run_id, GateName.CLARIFICATION_FORM)
            review = req_repo.review_for_run(session, project_id, run_id)
            if review is None or not review.needs_form:
                raise RequirementsCommandError("clarification.no_form", "This run has no clarification form.")
            if req_repo.submission_for_review(session, review.id) is not None:
                raise RequirementsCommandError(
                    "clarification.already_submitted", "The clarification form can be submitted only once."
                )
            parsed = [_answer(a) for a in answers]
            try:
                rp.check_answers(rp.questions_from_json(review.questions, review.overflow).questions, parsed)
            except rp.AnswerError as exc:
                raise RequirementsCommandError("clarification.bad_answer", str(exc), 422) from None
            clean = [
                {
                    "question_id": a.question_id,
                    "selected_options": list(a.selected_options),
                    "text": a.text.strip() if a.text else None,
                    "not_needed": a.not_needed,
                }
                for a in parsed
            ]
            try:
                row = req_repo.submit(
                    session, review=review, submitted_by=principal.id, answers=clean, clock=clock
                )
            except req_repo.RequirementsRecordError as exc:
                raise RequirementsCommandError("clarification.already_submitted", str(exc)) from None
            audit.append(
                session,
                action="clarification.submitted",
                outcome="success",
                principal_id=principal.id,
                project_id=project_id,
                target_type="clarification_submission",
                target_id=row.id,
                details={"run_id": run_id, "answered": len(clean), "questions": len(review.questions)},
                clock=clock,
            )
            orch.enqueue_job(
                session,
                project_id=project_id,
                run_id=run_id,
                kind="gate_decision",
                payload={
                    "run_id": run_id,
                    "gate": GateName.CLARIFICATION_FORM.value,
                    "submission_id": row.id,
                },
                clock=clock,
            )
            return row.id
    except RequirementsCommandError as exc:
        if exc.code == "clarification.already_submitted":  # audited in its own transaction (kept on refusal)
            _refused(sessions, principal, project_id, run_id, exc.code, clock)
        raise


def _refused(  # noqa: PLR0917 - private helper; every argument is required context
    sessions: sessionmaker[Session],
    principal: Principal,
    project_id: str,
    run_id: str,
    code: str,
    clock: Clock,
) -> None:
    """Audit a refused attempt in a separate transaction: the refused one is rolled back."""
    with sessions.begin() as session:
        audit.append(
            session,
            action="requirements.refused",
            outcome="denied",
            principal_id=principal.id,
            project_id=project_id,
            target_type="run",
            target_id=run_id,
            details={"run_id": run_id, "code": code},
            clock=clock,
        )


def resolve_item(
    sessions: sessionmaker[Session],
    principal: Principal,
    *,
    project_id: str,
    run_id: str,
    item_key: str,
    text: str | None,
    exclude: bool,
    clock: Clock = system_clock,
) -> tuple[str, list[str]]:
    """Inline edit: returns the new draft spec version ID and the remaining unresolved keys."""
    from devteam_orchestration.commands import draft_spec_for  # noqa: PLC0415 - avoid an import cycle

    with sessions.begin() as session:
        _waiting_run(session, project_id, run_id, GateName.PROJECT_APPROVAL)
        draft = draft_spec_for(session, project_id, run_id)
        review = req_repo.review_for_run(session, project_id, run_id)
        if draft is None or review is None or "merged" not in draft.payload:
            raise RequirementsCommandError(
                "requirements.no_draft", "There is no specification draft to edit."
            )
        try:
            merged = rp.resolve(
                rp.merged_from_json(draft.payload["merged"]), item_key, text=text, exclude=exclude
            )
        except rp.AnswerError as exc:
            raise RequirementsCommandError("requirements.bad_resolution", str(exc), 422) from None
        base = {k: v for k, v in draft.payload.items() if k not in {"merged", "unresolved", "summary"}}
        payload = compose_payload(session, project_id=project_id, base=base, merged=merged)
        new = specs.create_draft(session, project_id=project_id, run_id=run_id, payload=payload, clock=clock)
        try:
            req_repo.add_resolution(
                session, review=review, item_key=item_key, action="exclude" if exclude else "answer",
                text=(text or "").strip()[:1000] or None, decided_by=principal.id, spec_version_id=new.id,
                clock=clock,
            )  # fmt: skip
        except req_repo.RequirementsRecordError as exc:
            raise RequirementsCommandError("requirements.already_resolved", str(exc)) from None
        audit.append(
            session,
            action="requirements.item_resolved",
            outcome="success",
            principal_id=principal.id,
            project_id=project_id,
            target_type="spec_version",
            target_id=new.id,
            details={"run_id": run_id, "item_key": item_key, "action": "exclude" if exclude else "answer",
                     "previous_spec_version_id": draft.id},
            clock=clock,
        )  # fmt: skip
        return new.id, list(payload["unresolved"])
