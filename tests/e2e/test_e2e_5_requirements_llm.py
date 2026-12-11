"""E2E-5 (Part I), real-model form: scenarios #4 to #8 with the Requirements Finalizer on the local model.

Same production path as ``test_e2e_5_requirements.py``; the only difference is that the model server is a
real local Ollama (``DEVTEAM_E2E_OLLAMA_URL``, default ``http://127.0.0.1:11434``; loopback only). The BRD
Analyst output is still a validated fixture (D-65) so the scenario is about Part I, not extraction. A
sampler thread watches free RAM and fails the test below the approved 1,933 MB safeguard, and the
gateway's admission margin is set to that safeguard (see the fixture). The run is paused
right after the freeze so no build-stage model call is made.
"""

from __future__ import annotations

import dataclasses
import os
import threading
from collections.abc import Iterator
from pathlib import Path

import psutil
import pytest

from devteam_core.contracts.records import ApprovalDecision, GapCategory
from devteam_core.contracts.statuses import GateName
from devteam_orchestration import commands
from devteam_orchestration import requirements as flow
from devteam_orchestration.execution import advance
from devteam_orchestration.graph import spec_problem
from devteam_services.spec_freeze import untagged_items
from devteam_state.models import Run
from devteam_state.repositories import spec_versions as specs
from tests.fixtures.orchestration import Env, make_env
from tests.integration.test_requirements_flow import _audits, _resume, _review, to_finalizer

pytestmark = [pytest.mark.llm, pytest.mark.slow]
MIN_FREE_MB = 1_933


@pytest.fixture
def env(tmp_path: Path) -> Iterator[Env]:
    url = os.environ.get("DEVTEAM_E2E_OLLAMA_URL", "http://127.0.0.1:11434")
    assert url.startswith(("http://127.0.0.1:", "http://localhost:")), "loopback only"
    built = make_env(tmp_path, ollama_url=url, with_graph=True)
    assert built.rt.gateway is not None
    # The gateway admits a model only with its peak RAM + margin free. The configured margin (512 MB) lets an
    # admitted 3B call leave less than the approved 1,933 MB safeguard on this 16 GB machine (KI-061), so this
    # test makes the platform's own admission check enforce the safeguard: the recovery ladder then picks a
    # smaller approved model or waits for resources; nothing is loaded below the floor.
    gateway = built.rt.gateway
    gateway._options = dataclasses.replace(gateway._options, ram_margin_mb=MIN_FREE_MB)
    try:
        yield built
    finally:
        built.close()


class RamWatch:
    def __init__(self) -> None:
        self.minimum = psutil.virtual_memory().available / 2**20
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self._stop.wait(1.0):
            self.minimum = min(self.minimum, psutil.virtual_memory().available / 2**20)

    def __enter__(self) -> RamWatch:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join(timeout=5)


def test_real_model_incomplete_brd_form_summary_guard_and_freeze(env: Env) -> None:
    with RamWatch() as ram:
        result = to_finalizer(env, missing=(GapCategory.PERMISSIONS, GapCategory.RULES))
        assert (result.result, result.pending_gate) == ("waiting_for_human", "clarification_form")
        by_category = {q["category"]: q for q in _review(env).questions}
        assert sorted(by_category) == ["permissions", "rules"]
        answers = [
            {"question_id": by_category["rules"]["question_id"],
             "text": "A member may borrow at most five books at once"},
            {"question_id": by_category["permissions"]["question_id"],
             "selected_options": by_category["permissions"]["options"][:1]},
        ]  # fmt: skip
        submission = flow.submit_clarification(
            env.sessions, env.owner, project_id=env.project_id, run_id=env.run_id, answers=answers
        )
        after = _resume(env, {"gate": "clarification_form", "submission_id": submission})
        assert (after.result, after.pending_gate) == ("waiting_for_human", "project_approval"), after
        calls = [r for r in _audits(env, "model.called") if r.details.get("operation_id", "").startswith(
            "requirements_finalizer.")]  # fmt: skip
        assert calls and calls[-1].details["output_valid"] is True
        with env.sessions() as session:
            draft = commands.draft_spec_for(session, env.project_id, env.run_id)
            assert draft is not None
            assert untagged_items(draft.payload["summary"]) == []
            assert any("five books" in i["text"] for i in draft.payload["summary"]["answers"])
        assert spec_problem(env.rt, env.project_id, env.run_id) is not None  # nothing frozen: no build
        approval = commands.submit_gate_decision(
            env.sessions, env.rt.approvals, env.owner, project_id=env.project_id, run_id=env.run_id,
            gate=GateName.PROJECT_APPROVAL, decision=ApprovalDecision.APPROVED,
        )  # fmt: skip
        with env.sessions.begin() as session:  # the flag is read after every step: stop after the gate
            run = session.get(Run, env.run_id)
            assert run is not None
            run.control_request = "pause"
        _resume(
            env, {"gate": "project_approval", "approval_id": approval.approval_id}
        )  # paused after the gate
        with env.sessions.begin() as session:  # one more step: the freeze, then pause again
            run = session.get(Run, env.run_id)
            assert run is not None and run.status == "paused"
            run.control_request = "pause"
        advance(env.rt, env.graph, project_id=env.project_id, run_id=env.run_id, kind="resume")
        with env.sessions() as session:
            frozen = specs.get_spec_version(session, env.project_id, approval.spec_version_id)
            assert frozen is not None and frozen.status == specs.FROZEN and specs.checksum_matches(frozen)
            assert frozen.approved_by == env.owner.id and frozen.frozen_at is not None
    print(
        f"E2E5-LLM model={calls[-1].details['model_id']} duration_ms={calls[-1].details['duration_ms']} "
        f"min_free_ram_mb={ram.minimum:.1f} spec_checksum={frozen.checksum}"
    )
    assert ram.minimum >= MIN_FREE_MB
