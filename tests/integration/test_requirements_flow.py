"""Part I through the compiled graph: policy review, one-round clarification, approval blocking, freeze.

A **test-only BRD Analyst double** stores a validated fixture analysis (as in the Part G graph tests, D-65);
runs never do this (D-38). Everything after it is real: feasibility, the Requirements Policy Engine, the
clarification gate, the run commands, the Approval Service and the Spec Freeze service. The local model is
offline, so the Requirements Finalizer's model step ends *waiting for resources*; the approval tests then
continue from a draft composed by the same production function (``compose_payload``) the node uses.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select

from devteam_core.contracts.agents import ChecklistStatus
from devteam_core.contracts.orchestration import NodeName
from devteam_core.contracts.records import ApprovalDecision, GapCategory
from devteam_core.contracts.statuses import GateName, RunStatus
from devteam_orchestration import commands
from devteam_orchestration import requirements as flow
from devteam_orchestration.execution import advance
from devteam_services.spec_freeze import untagged_items
from devteam_state.models import AuditEvent, ClarificationSubmissionRow, Run
from devteam_state.repositories import requirements as req_repo
from devteam_state.repositories import spec_versions as specs
from tests.fixtures.feasibility_engine import fixture, verify_kits
from tests.fixtures.orchestration import Env, closed_port, make_env

pytestmark = pytest.mark.integration
N = NodeName
TASK = "tsk_01KFE0000000000000000000T1"


@pytest.fixture
def env(tmp_path: Path) -> Iterator[Env]:
    environment = make_env(tmp_path, ollama_url=f"http://127.0.0.1:{closed_port()}", with_graph=True)
    yield environment
    environment.close()


def _config(env: Env) -> dict[str, Any]:
    return {"configurable": {"thread_id": env.run_id}}


def _analysis(env: Env, missing: tuple[GapCategory, ...] = ()) -> dict[str, Any]:
    analysis = fixture("all_supported", env.project_id, env.run_id)
    checklist = tuple(
        item.model_copy(update={"status": ChecklistStatus.MISSING_OR_UNCLEAR, "source_refs": ()})
        if item.category in missing
        else item
        for item in analysis.checklist
    )
    return analysis.model_copy(update={"checklist": checklist}).model_dump(mode="json")


def to_finalizer(env: Env, missing: tuple[GapCategory, ...] = ()) -> Any:
    """Store the analysis, pass the real feasibility gate, then let the graph reach the Finalizer."""
    verify_kits(env.settings, env.sessions)
    env.store_analysis(TASK, _analysis(env, missing))
    env.graph.update_state(
        _config(env),
        {"project_id": env.project_id, "run_id": env.run_id, "last_node": N.BRD_ANALYST.value,
         "services_done": [], "analysis_task_id": TASK},
        as_node=N.BRD_ANALYST.value,
    )  # fmt: skip
    with env.sessions.begin() as session:
        run = session.get(Run, env.run_id)
        assert run is not None
        run.status = RunStatus.RUNNING.value
    first = advance(env.rt, env.graph, project_id=env.project_id, run_id=env.run_id, kind="resume")
    assert first.pending_gate == "feasibility_decision"
    approval = commands.submit_gate_decision(
        env.sessions, env.rt.approvals, env.owner, project_id=env.project_id, run_id=env.run_id,
        gate=GateName.FEASIBILITY_DECISION, decision=ApprovalDecision.APPROVED,
    ).approval_id  # fmt: skip
    return _resume(env, {"gate": "feasibility_decision", "approval_id": approval})


def _resume(env: Env, payload: dict[str, Any]) -> Any:
    return advance(env.rt, env.graph, project_id=env.project_id, run_id=env.run_id, kind="gate_decision",
                   payload={"run_id": env.run_id, **payload})  # fmt: skip


def _review(env: Env) -> Any:
    with env.sessions() as session:
        review = req_repo.review_for_run(session, env.project_id, env.run_id)
        assert review is not None
        session.expunge(review)
        return review


def _audits(env: Env, action: str) -> list[AuditEvent]:
    with env.sessions() as session:
        return list(session.scalars(select(AuditEvent).where(AuditEvent.action == action)))


# ----------------------------------------------------------------------------------- AC-I-01 two paths


def test_complete_brd_skips_the_form(env: Env) -> None:
    result = to_finalizer(env)
    review = _review(env)
    assert not review.needs_form and review.questions == []
    assert result.result == "waiting_for_resources"  # went straight to the Finalizer's (offline) model step
    assert env.graph.get_state(_config(env)).values.get("clarification_submission_id") is None


def test_incomplete_brd_shows_exactly_one_form_and_accepts_one_submission(env: Env) -> None:
    result = to_finalizer(env, missing=(GapCategory.RULES, GapCategory.LOGIN))
    assert (result.result, result.pending_gate) == ("waiting_for_human", "clarification_form")
    review = _review(env)
    assert review.needs_form and [q["category"] for q in review.questions] == ["rules", "login"]
    rules, login = review.questions
    assert rules["reason"] and login["options"]  # why it matters; catalog-approved choices
    answers = [
        {"question_id": rules["question_id"], "text": "A member may have at most five active loans"},
        {"question_id": login["question_id"], "selected_options": [login["options"][0]]},
    ]
    submission = flow.submit_clarification(
        env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id, answers=answers
    )
    with pytest.raises(flow.RequirementsCommandError) as second:  # API/command layer
        flow.submit_clarification(env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id,
                                  answers=answers)  # fmt: skip
    assert second.value.code in {"clarification.already_submitted", "gate.not_pending"}
    after = _resume(env, {"gate": "clarification_form", "submission_id": submission})
    assert after.result == "waiting_for_resources"  # back in the Finalizer with answers_submitted
    values = env.graph.get_state(_config(env)).values
    assert values["clarification_submission_id"] == submission
    assert len(_audits(env, "clarification.submitted")) == 1


def test_second_submission_is_refused_by_the_database(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.RULES,))
    review = _review(env)
    flow.submit_clarification(env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id,
                              answers=[])  # fmt: skip
    conn = sqlite3.connect(env.settings.state_db_path)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO clarification_submissions (id, project_id, run_id, review_id, submitted_by, answers,"
            " created_at) VALUES ('cls_x', ?, ?, ?, 'prn_x', '[]', '2026-12-11')",
            (env.project_id, env.run_id, review.id),
        )
    conn.close()


def test_a_forged_submission_reference_is_refused_and_audited(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.RULES,))
    result = _resume(env, {"gate": "clarification_form", "submission_id": "cls_01KFE0000000000000000000X1"})
    assert result.result == "blocked"
    assert _audits(env, "gate.refused")[0].details["code"] == "gate.bad_submission"


def test_unknown_options_are_refused(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.LOGIN,))
    (login,) = _review(env).questions
    with pytest.raises(flow.RequirementsCommandError) as refused:
        flow.submit_clarification(
            env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id,
            answers=[{"question_id": login["question_id"], "selected_options": ["power_apps_magic"]}],
        )  # fmt: skip
    assert refused.value.status == 422
    with env.sessions() as session:
        assert session.scalars(select(ClarificationSubmissionRow)).first() is None


# ---------------------------------------------------------------------- AC-I-02/03/04 approval + freeze


def _draft_at_approval(env: Env, answers: list[dict[str, Any]]) -> str:
    """Submit, then compose the draft exactly as the Finalizer node does and park the run at approval."""
    flow.submit_clarification(env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id,
                              answers=answers)  # fmt: skip
    review = _review(env)
    state = env.graph.get_state(_config(env)).values
    with env.sessions.begin() as session:
        stored = req_repo.get_review(session, env.project_id, review.id)
        assert stored is not None
        base = {
            "in_scope": ["FR-001"], "excluded": [], "analysis_task_id": TASK, "finalizer_task_id": TASK,
            "blocked_by_feasibility": [], "feasibility_report_id": state.get("feasibility_report_id"),
            "requirements_review_id": review.id,
        }  # fmt: skip
        payload = flow.compose_payload(
            session, project_id=env.project_id, base=base, merged=flow.merged_for(session, stored)
        )
        draft = specs.create_draft(session, project_id=env.project_id, run_id=env.run_id, payload=payload)
        draft_id, checksum = draft.id, draft.checksum
        run = session.get(Run, env.run_id)
        assert run is not None
        run.status, run.pending_gate = RunStatus.WAITING_FOR_HUMAN.value, GateName.PROJECT_APPROVAL.value
    env.graph.update_state(
        _config(env),
        {
            "draft_spec_version_id": draft_id,
            "draft_spec_checksum": checksum,
            "route": N.PROJECT_APPROVAL.value,
        },
        as_node=N.REQUIREMENTS_FINALIZER.value,
    )
    return draft_id


def test_unsure_answer_blocks_approval_until_resolved_then_freezes(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.RULES,))
    (rules,) = _review(env).questions
    _draft_at_approval(env, [{"question_id": rules["question_id"], "text": "not sure yet"}])
    with env.sessions() as session:
        draft = commands.draft_spec_for(session, env.project_id, env.run_id)
        assert draft is not None
        (key,) = draft.payload["unresolved"]
        assert untagged_items(draft.payload["summary"]) == []  # AC-I-04
    with pytest.raises(commands.CommandError) as blocked:  # AC-I-02: no approval while unresolved
        commands.submit_gate_decision(
            env.sessions, env.rt.approvals, env.owner, project_id=env.project_id, run_id=env.run_id,
            gate=GateName.PROJECT_APPROVAL, decision=ApprovalDecision.APPROVED,
        )  # fmt: skip
    assert blocked.value.code == "approval.unresolved_critical"
    assert _audits(env, "approval.unresolved_critical_refused")
    with pytest.raises(flow.RequirementsCommandError):  # still unsure: re-checked deterministically
        flow.resolve_item(env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id,
                          item_key=key, text="maybe five?", exclude=False)  # fmt: skip
    new_id, remaining = flow.resolve_item(
        env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id, item_key=key,
        text="At most five active loans per member", exclude=False,
    )  # fmt: skip
    assert remaining == []
    approval = commands.submit_gate_decision(
        env.sessions, env.rt.approvals, env.owner, project_id=env.project_id, run_id=env.run_id,
        gate=GateName.PROJECT_APPROVAL, decision=ApprovalDecision.APPROVED,
    )  # fmt: skip
    assert approval.spec_version_id == new_id  # bound to the latest draft, not the superseded one
    result = _resume(env, {"gate": "project_approval", "approval_id": approval.approval_id})
    assert result.result != "blocked", result
    with env.sessions() as session:
        frozen = specs.get_spec_version(session, env.project_id, new_id)
        assert frozen is not None and frozen.status == specs.FROZEN  # AC-I-03
        assert frozen.approved_by == env.owner.id and frozen.frozen_at is not None
        assert specs.checksum_matches(frozen)
    confirmed = (
        env.rt.workspace(env.project_id) / "generated" / "spec" / "REQUIREMENTS_CONFIRMED.md"
    ).read_text(encoding="utf-8")
    assert new_id.startswith("spv_") and frozen.checksum in confirmed
    assert "At most five active loans per member *[User answer" in confirmed


def test_approval_recorded_around_the_command_is_refused_at_the_gate(env: Env) -> None:
    """Defence in depth: even an approval forced through the Approval Service cannot pass unresolved items."""
    to_finalizer(env, missing=(GapCategory.RULES,))
    (rules,) = _review(env).questions
    draft_id = _draft_at_approval(env, [{"question_id": rules["question_id"], "text": "TBD"}])
    with env.sessions() as session:
        draft = specs.get_spec_version(session, env.project_id, draft_id)
        assert draft is not None
        checksum = draft.checksum
    from devteam_core.contracts.statuses import ApprovalType  # noqa: PLC0415

    forced = env.approve(ApprovalType.SPEC_APPROVAL, spec_version_id=draft_id, spec_checksum=checksum)
    result = _resume(env, {"gate": "project_approval", "approval_id": forced})
    assert result.result == "blocked"
    with env.sessions() as session:
        assert specs.get_spec_version(session, env.project_id, draft_id).status == specs.DRAFT  # type: ignore[union-attr]


def test_unanswered_critical_is_excluded_and_does_not_block(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.RULES,))
    _draft_at_approval(env, [])
    with env.sessions() as session:
        draft = commands.draft_spec_for(session, env.project_id, env.run_id)
        assert draft is not None
        assert draft.payload["unresolved"] == []
        assert [m["outcome"] for m in draft.payload["merged"]] == ["excluded"]
        assert draft.payload["summary"]["excluded"][0]["source"] == "assumption"


# ------------------------------------------------------------------------------------------ cancel path


def test_cancel_at_the_clarification_form_ends_the_run_and_refuses_later_answers(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.RULES,))
    (rules,) = _review(env).questions
    with env.sessions.begin() as session:
        run = commands.request_cancel(
            session, project_id=env.project_id, run_id=env.run_id, actor=env.owner.id
        )
        assert run.status == RunStatus.CANCELLED.value and run.pending_gate is None
    with pytest.raises(flow.RequirementsCommandError) as late:
        flow.submit_clarification(
            env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id,
            answers=[{"question_id": rules["question_id"], "text": "five"}],
        )  # fmt: skip
    assert late.value.code == "gate.not_pending"
    with env.sessions() as session:
        assert session.scalars(select(ClarificationSubmissionRow)).first() is None
        assert commands.draft_spec_for(session, env.project_id, env.run_id) is None  # nothing drafted


def test_cancel_at_approval_leaves_the_draft_unfrozen(env: Env) -> None:
    to_finalizer(env, missing=(GapCategory.RULES,))
    (rules,) = _review(env).questions
    draft_id = _draft_at_approval(
        env, [{"question_id": rules["question_id"], "text": "Five loans per member"}]
    )
    with env.sessions.begin() as session:
        commands.request_cancel(session, project_id=env.project_id, run_id=env.run_id, actor=env.owner.id)
    with pytest.raises(commands.CommandError):
        commands.submit_gate_decision(
            env.sessions, env.rt.approvals, env.owner, project_id=env.project_id, run_id=env.run_id,
            gate=GateName.PROJECT_APPROVAL, decision=ApprovalDecision.APPROVED,
        )  # fmt: skip
    with env.sessions() as session:
        draft = specs.get_spec_version(session, env.project_id, draft_id)
        assert draft is not None and draft.status == specs.DRAFT
