"""Part J through the compiled graph: model plan or disclosed fallback, contract freeze, frozen files.

The local model server is a respx double on loopback. It answers the Head Agent's ``plan_tasks``
(``PlanDraft``) with a scripted plan, its summary (``SummaryDraft``) and the Architect's design notes
(the first ``DocumentDraft``); every later model call gets an out-of-memory error, so the run pauses
(*waiting for resources*) right after the architecture step. Everything else is real: build-entry guard,
plan validator, executor, tool layer and policy engine, Architecture & Contract service, freeze records.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from sqlalchemy import select

from devteam_core.contracts.orchestration import NodeName
from devteam_core.contracts.statuses import ApprovalType, RunStatus
from devteam_core.ids import new_id
from devteam_orchestration import services
from devteam_orchestration.execution import advance
from devteam_state.models import AgentTaskRow, AuditEvent, Run
from devteam_state.repositories import frozen as frozen_repo
from devteam_state.repositories import orchestration as orch
from devteam_state.repositories import runs
from devteam_state.repositories import spec_versions as specs
from tests.fixtures.feasibility_engine import fixture
from tests.fixtures.orchestration import Env, assume_free_ram, make_env

pytestmark = pytest.mark.integration
N = NodeName
BASE = "http://127.0.0.1:11434"
TAGS = {"models": [{"name": n, "digest": d * 64} for n, d in
                   (("qwen2.5:3b", "a"), ("qwen2.5-coder:3b", "b"), ("qwen2.5:1.5b", "c"))]}  # fmt: skip
SCOPE = ("FR-001", "FR-002", "NFR-001")
ANALYSIS_TASK = "tsk_01KFE0000000000000000000A1"
GOOD_PLAN = {
    "summary": "Build the library application.",
    "steps": [
        {"agent": "architect", "requirement_ids": list(SCOPE), "after": []},
        {"agent": "database_developer", "requirement_ids": ["FR-001", "FR-002"], "after": [0]},
        {"agent": "backend_developer", "requirement_ids": ["FR-001", "FR-002"], "after": [1]},
        {"agent": "frontend_developer", "requirement_ids": list(SCOPE), "after": [2]},
        {"agent": "tester", "requirement_ids": list(SCOPE), "after": [3]},
    ],
}
CYCLIC_PLAN = {**GOOD_PLAN, "steps": [{**GOOD_PLAN["steps"][0], "after": [1]}, *GOOD_PLAN["steps"][1:]]}


class FakeModel:
    def __init__(self, plan: dict[str, Any]) -> None:
        self.plan = plan
        self.titles: list[str] = []
        self.documents = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        title = (body.get("format") or {}).get("title", "")
        self.titles.append(title)
        if title == "PlanDraft":
            return self._reply(body, self.plan)
        if title == "SummaryDraft":
            return self._reply(body, {"summary": "Build the approved library scope."})
        if title == "DocumentDraft" and self.documents == 0:
            self.documents += 1
            return self._reply(body, {"title": "Design notes", "content": "Three layers: UI, API, database."})
        return httpx.Response(500, json={"error": "model requires more system memory (2.3 GiB)"})

    @staticmethod
    def _reply(body: dict[str, Any], answer: dict[str, Any]) -> httpx.Response:
        return httpx.Response(200, json={
            "model": body["model"], "message": {"role": "assistant", "content": json.dumps(answer)},
            "done": True, "done_reason": "stop", "prompt_eval_count": 100, "eval_count": 50,
        })  # fmt: skip


def _analysis(env: Env) -> dict[str, Any]:
    analysis = fixture("all_supported", env.project_id, env.run_id).model_dump(mode="json")
    refs = analysis["requirements"][0]["source_refs"]
    analysis["requirements"] = [r for r in analysis["requirements"] if r["requirement_id"] in set(SCOPE)]
    for record in analysis["requirements"]:
        if record["requirement_id"] == "FR-001":
            record["description"] = "Members can borrow a book."
        elif record["requirement_id"] == "FR-002":
            record["description"] = "Members can return a book."
    analysis["entities"] = [
        {"entity_id": new_id("ent"), "project_id": env.project_id, "name": "Book", "provenance": "brd_fact",
         "source_refs": refs, "attributes": [{"name": "Title", "data_type": "text", "required": True}]},
        {"entity_id": new_id("ent"), "project_id": env.project_id, "name": "Shelf", "provenance": "brd_fact",
         "source_refs": refs},
    ]  # fmt: skip
    return analysis


def _frozen_spec(env: Env) -> tuple[str, str]:
    env.store_analysis(ANALYSIS_TASK, _analysis(env))
    with env.sessions.begin() as session:
        draft = specs.create_draft(
            session, project_id=env.project_id, run_id=env.run_id,
            payload={"in_scope": list(SCOPE), "excluded": [], "analysis_task_id": ANALYSIS_TASK,
                     "finalizer_task_id": None},
        )  # fmt: skip
        spec_id, checksum = draft.id, draft.checksum
    approval = env.approve(ApprovalType.SPEC_APPROVAL, spec_version_id=spec_id, spec_checksum=checksum)
    services.freeze_spec(env.sessions, env.rt.approvals, project_id=env.project_id, run_id=env.run_id,
                         spec_version_id=spec_id, approval_id=approval)  # fmt: skip
    with env.sessions.begin() as session:
        run = runs.get_run(session, env.project_id, env.run_id)
        assert run is not None
        run.spec_version_id, run.spec_checksum = spec_id, checksum
        run.status = RunStatus.RUNNING.value
    env.graph.update_state(
        {"configurable": {"thread_id": env.run_id}},
        {"project_id": env.project_id, "run_id": env.run_id, "last_node": N.BUILD_ENTRY_GUARD.value,
         "route": N.HEAD.value, "spec_version_id": spec_id, "spec_checksum": checksum},
        as_node=N.BUILD_ENTRY_GUARD.value,
    )  # fmt: skip
    return spec_id, checksum


@pytest.fixture
def make(tmp_path: Path) -> Iterator[Callable[[dict[str, Any]], tuple[Env, FakeModel]]]:
    built: list[Env] = []
    with respx.mock(assert_all_mocked=True, assert_all_called=False) as mock:
        mock.get(f"{BASE}/api/tags").mock(return_value=httpx.Response(200, json=TAGS))
        mock.get(f"{BASE}/api/version").mock(return_value=httpx.Response(200, json={"version": "0.40.16"}))
        mock.get(f"{BASE}/api/ps").mock(return_value=httpx.Response(200, json={"models": []}))
        mock.post(f"{BASE}/api/generate").mock(return_value=httpx.Response(200, json={"done": True}))

        def factory(plan: dict[str, Any]) -> tuple[Env, FakeModel]:
            model = FakeModel(plan)
            mock.post(f"{BASE}/api/chat").mock(side_effect=model)
            env = make_env(tmp_path, ollama_url=BASE, with_graph=True)
            assume_free_ram(env)
            built.append(env)
            return env, model

        try:
            yield factory
        finally:
            for env in built:
                env.close()


def _audits(env: Env, action: str) -> list[AuditEvent]:
    with env.sessions() as session:
        return list(session.scalars(select(AuditEvent).where(AuditEvent.action == action)))


def _run(env: Env) -> Any:
    return advance(env.rt, env.graph, project_id=env.project_id, run_id=env.run_id, kind="resume")


def test_a_valid_model_plan_is_used_and_the_contract_is_frozen(
    make: Callable[[dict[str, Any]], tuple[Env, FakeModel]],
) -> None:
    env, model = make(GOOD_PLAN)
    spec_id, _ = _frozen_spec(env)
    result = _run(env)
    assert result.result == "waiting_for_resources", result  # paused after the architecture step
    assert model.titles[0] == "PlanDraft"
    with env.sessions() as session:
        plan = orch.latest_plan(session, env.project_id, env.run_id)
        assert plan is not None and plan.source == "model"
        tasks = plan.payload["tasks"]
        assert [t["agent_type"] for t in tasks] == [
            "architect", "database_developer", "backend_developer", "frontend_developer", "tester",
        ]  # fmt: skip
        assert {k for t in tasks for k in t["requirement_ids"]} == set(SCOPE)  # AC-J-01: full coverage
        frozen = {r.path: r for r in frozen_repo.for_run(session, env.project_id, env.run_id)}
    assert set(frozen) == {"generated/contracts/openapi.json", "generated/docs/ARCHITECTURE.md"}
    assert frozen["generated/contracts/openapi.json"].spec_version_id == spec_id
    generated = env.rt.workspace(env.project_id) / "generated"
    contract = json.loads((generated / "contracts" / "openapi.json").read_text(encoding="utf-8"))
    assert contract["openapi"] == "3.1.0"
    assert contract["paths"]["/api/books"]["post"]["x-requirement-ids"] == ["FR-001", "FR-002"]
    assert "/api/shelves" not in contract["paths"]  # no in-scope requirement mentions shelves
    architecture = (generated / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    assert "| POST | `/api/books` | FR-001, FR-002 |" in architecture and "Shelf: not exposed" in architecture
    assert (generated / "docs" / "DESIGN_NOTES.md").is_file()  # the model's notes, separate from the contract
    [event] = _audits(env, "contract.frozen")
    assert event.details["sha256"] == frozen["generated/contracts/openapi.json"].sha256
    assert not _audits(env, "plan.template_fallback")
    [accepted] = _audits(env, "plan.accepted")
    assert accepted.details == {**accepted.details, "source": "model", "fallback": False}


def test_an_invalid_model_plan_is_retried_then_the_template_fallback_is_disclosed(
    make: Callable[[dict[str, Any]], tuple[Env, FakeModel]],
) -> None:
    env, model = make(CYCLIC_PLAN)
    _frozen_spec(env)
    _run(env)
    attempts = model.titles.count("PlanDraft")
    assert attempts >= 2  # the harness asked again with the problems as feedback
    [fallback] = _audits(env, "plan.template_fallback")
    assert "without a usable plan" in fallback.details["reason"]
    with env.sessions() as session:
        plan = orch.latest_plan(session, env.project_id, env.run_id)
        assert plan is not None and plan.source == "template"
    [accepted] = _audits(env, "plan.accepted")
    assert accepted.details["source"] == "template" and accepted.details["fallback"] is True


def test_agent_writes_to_the_frozen_contract_are_refused_and_tampering_is_detected(
    make: Callable[[dict[str, Any]], tuple[Env, FakeModel]], monkeypatch: pytest.MonkeyPatch
) -> None:
    env, model = make(GOOD_PLAN)
    _frozen_spec(env)
    _run(env)
    with env.sessions() as session:
        assert frozen_repo.frozen_paths(session, env.project_id) >= {"generated/contracts/openapi.json"}
    # A second architecture task tries to (re)write the frozen contract through the normal tool path.
    from devteam_agents.architect import behaviour as architect  # noqa: PLC0415
    from devteam_core.contracts.statuses import AgentRole, Stage  # noqa: PLC0415
    from devteam_core.contracts.tasks import AgentTask  # noqa: PLC0415
    from devteam_orchestration.graph import BUILD_INPUTS  # noqa: PLC0415
    from devteam_orchestration.steps import run_task  # noqa: PLC0415

    monkeypatch.setattr(architect, "DOCUMENT_PATH", "generated/contracts/openapi.json")
    model.documents = 0  # the double answers one more document
    with env.sessions.begin() as session:
        run = session.get(Run, env.run_id)
        assert run is not None
        task = AgentTask(
            task_id=new_id("tsk"), project_id=env.project_id, run_id=env.run_id,
            agent_type=AgentRole.ARCHITECT,
            operation_id="architect.design", objective="Rewrite the contract", requirement_ids=("FR-001",),
            permitted_paths=("generated/docs/", "generated/contracts/"), done_criteria=("written",),
            spec_version_id=run.spec_version_id,
        )  # fmt: skip
        runs.add_task(session, task)
        spec_id = run.spec_version_id
    before = (env.rt.workspace(env.project_id) / "generated/contracts/openapi.json").read_bytes()
    given = BUILD_INPUTS[AgentRole.ARCHITECT](
        project_id=env.project_id, run_id=env.run_id, task=task, spec_version_id=spec_id
    )
    outcome = run_task(env.rt, project_id=env.project_id, task_id=task.task_id, stage=Stage.BUILD,
                       given=given, spec_approved=True)  # fmt: skip
    assert (env.rt.workspace(env.project_id) / "generated/contracts/openapi.json").read_bytes() == before
    denied = [e for e in _audits(env, "policy.denied") if e.details.get("rule") == "deny.path_frozen"
              or "path_frozen" in json.dumps(e.details)]  # fmt: skip
    assert denied, "the write to the frozen contract was not refused by the policy engine"
    assert outcome.output is None or not outcome.output.get("files")
    # Tampering on disk (outside every tool) is detected at the next task verification
    path = env.rt.workspace(env.project_id) / "generated/contracts/openapi.json"
    path.write_text(path.read_text(encoding="utf-8").replace("3.1.0", "3.0.0"), encoding="utf-8")
    from devteam_orchestration.graph import Nodes  # noqa: PLC0415

    nodes = Nodes(env.rt)
    state = env.graph.get_state({"configurable": {"thread_id": env.run_id}}).values
    with env.sessions() as session:
        any_task = session.scalars(
            select(AgentTaskRow.id).where(AgentTaskRow.agent_type == "architect")
        ).first()
    assert nodes._contract_step(state, str(any_task)) == "contract.tampered"
    assert _audits(env, "contract.tampered")
