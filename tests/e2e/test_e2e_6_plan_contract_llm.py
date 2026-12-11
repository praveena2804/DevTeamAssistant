"""E2E-6 (Part J), real-model form: scenarios #9 and #10 (approved spec → real plan → frozen contract).

The production graph runs from the build-entry guard with the Head Agent planning on a real local Ollama
(``DEVTEAM_E2E_OLLAMA_URL``, default ``http://127.0.0.1:11434``; loopback only) and the Architecture Agent
writing its design notes with the same model. The spec is the same approved fixture as the integration test
(``test_architecture_flow``). The run is paused after every step and stopped as soon as the contract is
frozen, so no later build agent runs. Whether the model's plan is used or the disclosed template fallback is
taken is recorded, not assumed: both are valid outcomes of the D-05 design, and AC-J-01 is checked on
whichever plan was accepted. A sampler fails the test below the approved 1,933 MB free-RAM safeguard,
and the gateway admission margin is set to the safeguard (KI-061).
"""

from __future__ import annotations

import dataclasses
import json
import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from devteam_agents.head import behaviour as head_behaviour
from devteam_agents.head import planner
from devteam_orchestration.execution import advance
from devteam_state.models import Run
from devteam_state.repositories import frozen as frozen_repo
from devteam_state.repositories import orchestration as orch
from tests.e2e.test_e2e_5_requirements_llm import MIN_FREE_MB, RamWatch
from tests.fixtures.orchestration import Env, make_env
from tests.integration.test_architecture_flow import SCOPE, _audits, _frozen_spec

pytestmark = [pytest.mark.llm, pytest.mark.slow]
CONTRACT = "generated/contracts/openapi.json"
MAX_STEPS = 12


@pytest.fixture
def env(tmp_path: Path) -> Iterator[Env]:
    url = os.environ.get("DEVTEAM_E2E_OLLAMA_URL", "http://127.0.0.1:11434")
    assert url.startswith(("http://127.0.0.1:", "http://localhost:")), "loopback only"
    built = make_env(tmp_path, ollama_url=url, with_graph=True)
    assert built.rt.gateway is not None
    gateway = built.rt.gateway
    gateway._options = dataclasses.replace(gateway._options, ram_margin_mb=MIN_FREE_MB)
    try:
        yield built
    finally:
        built.close()


def _frozen(env: Env) -> set[str]:
    with env.sessions() as session:
        return {r.path for r in frozen_repo.for_run(session, env.project_id, env.run_id)}


def test_real_model_plan_then_frozen_contract(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def spy(draft: planner.PlanDraft, keys: object) -> list[str]:  # evidence only: the real check decides
        problems = planner.draft_problems(draft, keys)  # type: ignore[arg-type]
        seen.append(problems)
        return problems

    monkeypatch.setattr(head_behaviour, "draft_problems", spy)
    started = time.monotonic()
    with RamWatch() as ram:
        _frozen_spec(env)
        results = []
        for _ in range(MAX_STEPS):  # one graph step at a time; stop once the contract is frozen
            with env.sessions.begin() as session:
                run = session.get(Run, env.run_id)
                assert run is not None
                run.control_request = "pause"
            result = advance(env.rt, env.graph, project_id=env.project_id, run_id=env.run_id, kind="resume")
            results.append(result.result)
            if CONTRACT in _frozen(env) or result.result not in {"paused", "running"}:
                break
    elapsed = time.monotonic() - started
    with env.sessions() as session:
        plan = orch.latest_plan(session, env.project_id, env.run_id)
        assert plan is not None, results
        tasks = plan.payload["tasks"]
    covered = {k for t in tasks for k in t["requirement_ids"]}
    assert covered >= set(SCOPE), "AC-J-01: every in-scope requirement is covered"
    assert {t["agent_type"] for t in tasks} == {
        "architect",
        "database_developer",
        "backend_developer",
        "frontend_developer",
        "tester",
    }
    fallback = _audits(env, "plan.template_fallback")
    [accepted] = _audits(env, "plan.accepted")
    assert accepted.details["fallback"] is bool(fallback)
    assert CONTRACT in _frozen(env), results  # AC-J-03
    contract = json.loads((env.rt.workspace(env.project_id) / CONTRACT).read_text(encoding="utf-8"))
    assert contract["openapi"] == "3.1.0"
    calls = [r.details for r in _audits(env, "model.called")]
    plan_calls = [c for c in calls if c.get("operation_id") == "head.plan_tasks"]
    print(
        f"E2E6-LLM steps={results} plan_source={plan.source} fallback={bool(fallback)} "
        f"fallback_reason={fallback[0].details.get('reason') if fallback else None} "
        f"plan_problems={seen} plan_calls={len(plan_calls)} "
        f"valid={[c.get('output_valid') for c in plan_calls]} "
        f"models={sorted({str(c.get('model_id')) for c in calls})} "
        f"durations_ms={[c.get('duration_ms') for c in calls]} tasks={[t['agent_type'] for t in tasks]} "
        f"elapsed_s={elapsed:.1f} min_free_ram_mb={ram.minimum:.1f}"
    )
    assert ram.minimum >= MIN_FREE_MB
