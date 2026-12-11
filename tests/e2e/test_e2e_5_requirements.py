"""E2E-5 (Part I): Spec §23 scenarios #3 to #8 through the compiled graph with a **fake model** (CI form).

Everything is the production path except two test doubles, both declared here:

* the BRD Analyst's stored output is a validated fixture analysis (as in the Part G/I graph tests, D-65);
* the local model server is a respx double on loopback: it answers the Requirements Finalizer's
  ``consolidate`` call (``ScopeDraft``) with "nothing excluded" and refuses every other model call with an
  out-of-memory error, so the build stops at the Head Agent's first model step (*waiting for resources*).

Feasibility, the Requirements Policy Engine, the clarification gate, answer merge, the source-tagged summary,
the Approval Service, the Spec Freeze service and the build-entry guard are all real. Scenarios #1 and #2
(extraction source references; analyst records with stable IDs) are covered by ``test_e2e_1_intake.py``
and the Part H real-model evaluation (``docs/evals/brd_analyst-v12.md``).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from sqlalchemy import select, text

from devteam_core.contracts.orchestration import NodeName
from devteam_core.contracts.records import ApprovalDecision, GapCategory
from devteam_core.contracts.statuses import GateName, RunStatus
from devteam_orchestration import commands
from devteam_orchestration import requirements as flow
from devteam_orchestration.execution import advance
from devteam_orchestration.graph import spec_problem
from devteam_services.spec_freeze import untagged_items
from devteam_state.models import AgentTaskRow, Run
from devteam_state.repositories import feasibility as feasibility_repo
from devteam_state.repositories import spec_versions as specs
from tests.fixtures.feasibility_engine import fixture, verify_kits
from tests.fixtures.orchestration import Env, assume_free_ram, make_env
from tests.integration.test_requirements_flow import TASK, _audits, _config, _resume, _review, to_finalizer

pytestmark = pytest.mark.integration
N = NodeName
BASE = "http://127.0.0.1:11434"
TAGS = {"models": [{"name": n, "digest": d * 64} for n, d in
                   (("qwen2.5:3b", "a"), ("qwen2.5-coder:3b", "b"), ("qwen2.5:1.5b", "c"))]}  # fmt: skip
OOM = {"error": "model requires more system memory (2.3 GiB)"}


def _chat(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    if (body.get("format") or {}).get("title") == "ScopeDraft":
        content = json.dumps({"excluded": [], "note": "Every accepted requirement stays in scope."})
        return httpx.Response(
            200,
            json={"model": body["model"], "message": {"role": "assistant", "content": content}, "done": True,
                  "done_reason": "stop", "prompt_eval_count": 120, "eval_count": 20},
        )  # fmt: skip
    return httpx.Response(500, json=OOM)


@pytest.fixture
def env(tmp_path: Path) -> Iterator[tuple[Env, respx.MockRouter]]:
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock:
        mock.get(f"{BASE}/api/tags").mock(return_value=httpx.Response(200, json=TAGS))
        mock.get(f"{BASE}/api/version").mock(return_value=httpx.Response(200, json={"version": "0.40.16"}))
        mock.get(f"{BASE}/api/ps").mock(return_value=httpx.Response(200, json={"models": []}))
        mock.post(f"{BASE}/api/generate").mock(return_value=httpx.Response(200, json={"done": True}))
        mock.post(f"{BASE}/api/chat").mock(side_effect=_chat)
        built = make_env(tmp_path, ollama_url=BASE, with_graph=True)
        assume_free_ram(built)
        try:
            yield built, mock
        finally:
            built.close()


def _status(env: Env) -> tuple[str, str | None]:
    with env.sessions() as session:
        run = session.get(Run, env.run_id)
        assert run is not None
        return run.status, run.pending_gate


def _approve(env: Env) -> Any:
    approval = commands.submit_gate_decision(
        env.sessions, env.rt.approvals, env.owner, project_id=env.project_id, run_id=env.run_id,
        gate=GateName.PROJECT_APPROVAL, decision=ApprovalDecision.APPROVED,
    )  # fmt: skip
    return approval, _resume(env, {"gate": "project_approval", "approval_id": approval.approval_id})


def _head_tasks(env: Env) -> list[AgentTaskRow]:
    with env.sessions() as session:
        return list(session.scalars(select(AgentTaskRow).where(AgentTaskRow.agent_type == "head")))


def test_scenario_3_power_apps_is_unsupported_with_affected_requirements(
    env: tuple[Env, respx.MockRouter],
) -> None:
    built, _mock = env
    verify_kits(built.settings, built.sessions)
    built.store_analysis(TASK, fixture("power_apps", built.project_id, built.run_id).model_dump(mode="json"))
    built.graph.update_state(
        _config(built),
        {"project_id": built.project_id, "run_id": built.run_id, "last_node": N.BRD_ANALYST.value,
         "services_done": [], "analysis_task_id": TASK},
        as_node=N.BRD_ANALYST.value,
    )  # fmt: skip
    with built.sessions.begin() as session:
        run = session.get(Run, built.run_id)
        assert run is not None
        run.status = RunStatus.RUNNING.value
    result = advance(built.rt, built.graph, project_id=built.project_id, run_id=built.run_id, kind="resume")
    assert result.pending_gate == "feasibility_decision"
    report_id = built.graph.get_state(_config(built)).values["feasibility_report_id"]
    with built.sessions() as session:
        stored = feasibility_repo.get_report(session, built.project_id, report_id)
    assert stored is not None
    power = [i for i in stored.items if "Power Apps" in i.subject_name]
    assert power and all(i.status.value == "not_supported" for i in power)
    assert all(i.requirement_ids for i in power)  # the affected requirements are named
    assert set(stored.report.blocked_keys) >= {k for i in power for k in i.requirement_ids}


def test_scenarios_4_5_7_8_incomplete_brd_one_form_summary_guarded_build_and_freeze(
    env: tuple[Env, respx.MockRouter],
) -> None:
    built, mock = env
    # #4: supported stack, a missing critical permission/rule → exactly one consolidated form
    result = to_finalizer(built, missing=(GapCategory.PERMISSIONS, GapCategory.RULES))
    assert (result.result, result.pending_gate) == ("waiting_for_human", "clarification_form")
    review = _review(built)
    assert review.needs_form and sorted(q["category"] for q in review.questions) == ["permissions", "rules"]
    by_category = {q["category"]: q for q in review.questions}
    perms, rules = by_category["permissions"], by_category["rules"]
    # #5: choices and free text → the Finalizer drafts a source-tagged Project Understanding summary
    answers = [
        {"question_id": rules["question_id"], "text": "A member may borrow at most five books at once"},
        {"question_id": perms["question_id"], "selected_options": perms["options"][:1],
         "text": "Librarians manage loans; members only view their own"},
    ]  # fmt: skip
    submission = flow.submit_clarification(
        built.sessions, built.owner, project_id=built.project_id, run_id=built.run_id, answers=answers
    )
    after = _resume(built, {"gate": "clarification_form", "submission_id": submission})
    assert (after.result, after.pending_gate) == ("waiting_for_human", "project_approval"), after
    scope_calls = [c for c in mock.calls if c.request.url.path == "/api/chat"]
    assert len(scope_calls) == 1  # the Finalizer's consolidate call, through the real gateway
    with built.sessions() as session:
        draft = commands.draft_spec_for(session, built.project_id, built.run_id)
        assert draft is not None
        payload = dict(draft.payload)
    summary = payload["summary"]
    assert untagged_items(summary) == []  # AC-I-04: every item carries a source tag
    answered = [i for i in summary["answers"] if i["source"] == "user_answer"]
    assert any("five books" in i["text"] for i in answered)
    assert any("Librarians manage loans" in i["text"] for i in answered)
    assert any(i["source"] == "brd" for i in summary["build"])
    assert payload["unresolved"] == []
    # #7: starting the build (architecture) without approval is rejected by the harness
    assert spec_problem(built.rt, built.project_id, built.run_id) is not None
    built.graph.update_state(
        _config(built), {"last_node": N.FREEZE_SPEC.value, "route": N.BUILD_ENTRY_GUARD.value},
        as_node=N.FREEZE_SPEC.value,
    )  # fmt: skip
    forced = advance(built.rt, built.graph, project_id=built.project_id, run_id=built.run_id, kind="resume")
    assert forced.result == "blocked", forced
    blocked = [r for r in _audits(built, "run.transitioned") if r.details.get("to") == "blocked"]
    assert blocked and blocked[-1].details["reason"] == "the specification was not frozen"
    assert not _audits(built, "build.entry_allowed") and _head_tasks(built) == []
    with built.sessions() as session:
        assert specs.get_spec_version(session, built.project_id, draft.id).status == specs.DRAFT  # type: ignore[union-attr]


def test_scenario_8_approval_freezes_with_checksum_version_and_approval_record(
    env: tuple[Env, respx.MockRouter],
) -> None:
    built, _mock = env
    to_finalizer(built, missing=(GapCategory.RULES,))
    (rules,) = _review(built).questions
    submission = flow.submit_clarification(
        built.sessions, built.owner, project_id=built.project_id, run_id=built.run_id,
        answers=[{"question_id": rules["question_id"], "text": "At most five active loans per member"}],
    )  # fmt: skip
    assert _resume(built, {"gate": "clarification_form", "submission_id": submission}).pending_gate == (
        "project_approval"
    )
    approval, result = _approve(built)
    # after the freeze the build starts and pauses at the Head Agent's first model call (fake OOM)
    assert result.result == "waiting_for_resources", result
    with built.sessions() as session:
        frozen = specs.get_spec_version(session, built.project_id, approval.spec_version_id)
        assert frozen is not None and frozen.status == specs.FROZEN
        assert frozen.version >= 1 and specs.checksum_matches(frozen)
        assert frozen.approved_by == built.owner.id and frozen.frozen_at is not None
        assert frozen.approval_id == approval.approval_id
        run = session.get(Run, built.run_id)
        assert run is not None and (run.spec_version_id, run.spec_checksum) == (frozen.id, frozen.checksum)
    confirmed = (
        built.rt.workspace(built.project_id) / "generated" / "spec" / "REQUIREMENTS_CONFIRMED.md"
    ).read_text(encoding="utf-8")
    assert frozen.checksum in confirmed and f"Specification version: {frozen.version}" in confirmed
    approver = next(line for line in confirmed.splitlines() if line.startswith("- Approved by: "))
    assert built.owner.id.split("_", 1)[1] in approver  # AC-I-03 (the ID is Markdown-escaped)
    assert "- Frozen at: 20" in confirmed
    assert _audits(built, "build.entry_allowed") and _head_tasks(built)
    # post-approval tamper (a file-level attacker who removed the trigger) → the guard refuses
    with built.sessions.begin() as session:
        session.execute(text("DROP TRIGGER IF EXISTS spec_versions_guard_update"))
        session.execute(
            text("UPDATE spec_versions SET payload = json_set(payload, '$.in_scope', json('[\"FR-999\"]')) "
                 "WHERE id = :i"),
            {"i": frozen.id},
        )  # fmt: skip
    assert spec_problem(built.rt, built.project_id, built.run_id) is not None


def test_scenario_6_complete_brd_skips_the_form_but_approval_stays_mandatory(
    env: tuple[Env, respx.MockRouter],
) -> None:
    built, _mock = env
    result = to_finalizer(built)
    assert (result.result, result.pending_gate) == ("waiting_for_human", "project_approval"), result
    review = _review(built)
    assert not review.needs_form and review.questions == []
    assert built.graph.get_state(_config(built)).values.get("clarification_submission_id") is None
    assert _status(built) == (RunStatus.WAITING_FOR_HUMAN.value, "project_approval")
    with built.sessions() as session:
        draft = commands.draft_spec_for(session, built.project_id, built.run_id)
        assert draft is not None and untagged_items(draft.payload["summary"]) == []
    assert not _audits(built, "build.entry_allowed") and _head_tasks(built) == []
    with pytest.raises(flow.RequirementsCommandError):  # no form exists to submit
        flow.submit_clarification(built.sessions, built.owner, project_id=built.project_id,
                                  run_id=built.run_id, answers=[])  # fmt: skip
