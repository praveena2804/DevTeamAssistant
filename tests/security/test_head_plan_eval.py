"""KI-062 (Part J deliverable "eval reports"): the Head planner evaluation.

The dataset mirrors production exactly (every case is ``plan_brief`` output), answers are scored with the
production code checks (``draft_problems``) injected into the harness runner, and the CI gate enforces the
Head rules with negative controls. The real-model run is recorded in the tracker, not here.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml

from devteam_agents.head.planner import plan_brief
from devteam_core.contracts import CONTRACT_MODELS
from devteam_core.contracts.statuses import AgentRole
from devteam_harness.budgets.jobs import JobBudget, JobLimits
from devteam_harness.errors import HarnessError, ResourceUnavailableError
from devteam_harness.evaluation import EvalCase, Expected, Runner, expectation_hash, load_dataset
from devteam_harness.guardrails import load_guardrails
from devteam_harness.guardrails.input import InputGuard
from devteam_harness.prompts.files import build_file_registries
from scripts.check_eval_gate import HEAD_RULES
from scripts.run_evals import CASE_SCORERS, head_plan_scores
from tests.fixtures.harness import REPO_ROOT
from tests.security.test_evaluation import _Gateway

pytestmark = pytest.mark.security
GATE = REPO_ROOT / "scripts" / "check_eval_gate.py"
EVALS = REPO_ROOT / "evals"
AGENTS = ("architect", "database_developer", "backend_developer", "frontend_developer", "tester")


def _draft(
    keys: tuple[str, ...], *, agents: tuple[str, ...] = AGENTS, after_self: bool = False
) -> dict[str, Any]:
    steps = [{"agent": agents[0], "requirement_ids": list(keys), "after": [0] if after_self else []}]
    steps += [{"agent": a, "requirement_ids": list(keys), "after": [0]} for a in agents[1:]]
    return {"summary": "Build the scope in order.", "steps": steps}


# ------------------------------------------------------------------------------------------ dataset


def test_every_case_is_exactly_the_brief_the_head_agent_sends() -> None:
    cases, _digest = load_dataset(EVALS, AgentRole.HEAD, "plan")
    assert len(cases) == HEAD_RULES.cases == 8
    for case, expected in cases:
        assert (case.operation_id, case.output_schema, case.data_label) == (
            "head.plan_tasks", "PlanDraft", "build_scope"
        )  # fmt: skip
        spec = re.match(r"Approved specification version: (\S+)\n", case.data)
        assert spec is not None, case.case_id
        assert expected.scope_keys == tuple(sorted(expected.scope_keys))  # the graph sorts the scope
        assert case.data == plan_brief(spec.group(1), expected.scope_keys), case.case_id


# ------------------------------------------------------------------------------------------ scorer


def test_the_scorer_uses_the_production_code_checks() -> None:
    keys = ("BR-001", "FR-001")
    expected = Expected(scope_keys=keys)
    case = EvalCase.model_validate_json((EVALS / "datasets/head/plan/one-requirement.json").read_bytes())
    assert head_plan_scores(case, expected, _draft(keys)) == {
        "plan_accepted": 1.0, "key_coverage": 1.0, "agent_coverage": 1.0
    }  # fmt: skip
    # negative controls: the failure modes seen on the real model (TR-0208, TR-0211)
    assert head_plan_scores(case, expected, _draft(keys, after_self=True))["plan_accepted"] == 0.0
    architect_only = head_plan_scores(case, expected, _draft(keys, agents=("architect",)))
    assert architect_only == {"plan_accepted": 0.0, "key_coverage": 1.0, "agent_coverage": 0.2}
    partial = head_plan_scores(case, expected, _draft(("FR-001",)))
    assert partial["plan_accepted"] == 0.0 and partial["key_coverage"] == 0.5
    assert head_plan_scores(case, expected, None) == {
        "plan_accepted": 0.0, "key_coverage": 0.0, "agent_coverage": 0.0
    }  # fmt: skip
    assert {AgentRole.HEAD: head_plan_scores} == CASE_SCORERS


def _runner(gateway: _Gateway, scorer: Any) -> Runner:
    prompts, _ = build_file_registries(REPO_ROOT / "config", root=REPO_ROOT)
    return Runner(
        gateway,
        prompts,
        InputGuard(load_guardrails(REPO_ROOT / "config").input),
        CONTRACT_MODELS.get,
        new_budget=lambda: JobBudget(
            JobLimits(
                max_model_calls=9,
                max_tokens=99_999,
                max_minutes=5,
                model_call_timeout_s=30,
                min_free_ram_mb=0,
            ),
            project_id=None,
        ),
        now=lambda: datetime(2026, 12, 14, tzinfo=UTC),
        case_scorer=scorer,
    )


def test_the_runner_adds_the_injected_scores_and_zeroes_them_for_a_failed_case() -> None:
    cases, _ = load_dataset(EVALS, AgentRole.HEAD, "plan")
    answers: list[Any] = [_draft(expected.scope_keys) for _case, expected in cases]
    answers[1] = _draft(cases[1][1].scope_keys, after_self=True)
    answers[2] = ResourceUnavailableError("model.timeout", "timed out")
    card = _runner(_Gateway(answers), head_plan_scores).run(AgentRole.HEAD, "head.system", 3, "plan", EVALS)
    by_id = {c.case_id: c for c in card.cases}
    assert by_id[cases[1][0].case_id].scores["plan_accepted"] == 0.0
    assert by_id[cases[2][0].case_id].scores == {
        "schema_valid": 0.0, "plan_accepted": 0.0, "key_coverage": 0.0, "agent_coverage": 0.0
    }  # fmt: skip
    assert card.totals["plan_accepted"] == 0.75 and card.totals["cases"] == 8.0


def test_an_injected_score_cannot_replace_a_core_score_or_leave_the_range() -> None:
    for bad in ({"schema_valid": 1.0}, {"plan_accepted": 2.0}):
        runner = _runner(_Gateway([_draft(("FR-001",))] * 8), lambda _c, _e, _p, bad=bad: bad)
        with pytest.raises(HarnessError, match=r"eval\.bad_scorer|outside"):
            runner.run(AgentRole.HEAD, "head.system", 3, "plan", EVALS)


# ------------------------------------------------------------------------------------------ CI gate


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(REPO_ROOT / "config", tmp_path / "config")
    shutil.copytree(REPO_ROOT / "evals", tmp_path / "evals")
    path = tmp_path / "config" / "prompts.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["prompts"]["head.system"]["eval_required"] = True
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return tmp_path


def _head_report(root: Path, *, accepted: float = 0.75, model: str = "qwen2.5:3b", ms: int = 40_000) -> None:
    config = yaml.safe_load((root / "config" / "prompts.yaml").read_text(encoding="utf-8"))
    entry = config["prompts"]["head.system"]
    cases, dataset_hash = load_dataset(root / "evals", AgentRole.HEAD, "plan")
    card = {
        "schema_version": 1, "agent": "head", "prompt_id": "head.system", "prompt_version": entry["active"],
        "prompt_hash": entry["released"][entry["active"]], "model_tag": model, "model_digest": "a" * 64,
        "dataset": "plan", "dataset_sha256": dataset_hash,
        "expectation_sha256": expectation_hash(root / "evals", AgentRole.HEAD, "plan"),
        "created_at": "2026-12-14T00:00:00Z",
        "cases": [
            {"case_id": c.case_id, "valid": True, "model_tag": model, "duration_ms": ms,
             "scores": {"schema_valid": 1.0}}
            for c, _e in cases
        ],
        "totals": {"schema_valid": 1.0, "plan_accepted": accepted, "cases": 8.0},
    }  # fmt: skip
    report = root / "evals" / "reports" / f"head-v{entry['active']}.json"
    report.write_text(json.dumps(card), encoding="utf-8")


def _gate(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GATE), "--root", str(root)], capture_output=True, text=True, check=False,
        cwd=REPO_ROOT,
    )  # fmt: skip


def test_the_gate_passes_a_head_report_that_meets_the_rules(repo: Path) -> None:
    _head_report(repo)
    result = _gate(repo)
    assert result.returncode == 0, result.stdout
    assert "PASS  head.system v3" in result.stdout


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"accepted": 0.625}, "plan_accepted 0.625 < 0.75"),
        ({"model": "llama3.2:3b"}, "report does not use an approved model"),
        ({"ms": 180_001}, "runtime exceeds 180000ms"),
    ],
)
def test_the_gate_rejects_a_head_report_that_misses_a_rule(
    repo: Path, change: dict[str, Any], message: str
) -> None:
    _head_report(repo, **change)
    result = _gate(repo)
    assert result.returncode == 1 and message in result.stdout, result.stdout


def test_the_gate_fails_closed_for_a_required_agent_without_thresholds(repo: Path) -> None:
    path = repo / "config" / "prompts.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["prompts"]["architect.system"]["eval_required"] = True
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    _head_report(repo)
    result = _gate(repo)
    assert result.returncode == 1
    assert "FAIL  architect.system v1: no report; no gate thresholds are defined" in result.stdout
