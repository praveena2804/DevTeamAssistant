"""Part F.4 (HC-09, AC-F-05, D-56): deterministic scorers, dataset loading, the runner (through a gateway
double; the real-model run is TR-0139), and the CI eval gate with negative controls."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml

from devteam_core.contracts import CONTRACT_MODELS
from devteam_core.contracts.llm import ModelParams
from devteam_core.contracts.records import GapCategory
from devteam_core.contracts.statuses import AgentRole
from devteam_harness.budgets import load_budgets
from devteam_harness.budgets.jobs import JobBudget, JobLimits
from devteam_harness.errors import HarnessError, ResourceUnavailableError
from devteam_harness.evaluation import (
    Expected,
    Runner,
    Scorecard,
    check_report,
    expectation_hash,
    load_dataset,
    report_paths,
    score,
    write_report,
)
from devteam_harness.guardrails import load_guardrails
from devteam_harness.guardrails.input import InputGuard
from devteam_harness.prompts.files import build_file_registries
from scripts.run_evals import evaluation_job_limits, name_check_scores, params_for_profile
from tests.fixtures.harness import REPO_ROOT

pytestmark = pytest.mark.security
GATE = REPO_ROOT / "scripts" / "check_eval_gate.py"


# ---------------------------------------------------------------------------------------- scorers


def test_scores_detect_bad_citations_missing_terms_and_invented_technology() -> None:
    parsed = {
        "checklist": [{"category": "actors", "found": True, "evidence": [1, 9]}],
        "requirements": [{"kind": "functional", "description": "Use PostgreSQL", "evidence": 2}],
    }
    text = json.dumps(parsed)
    scores = score(
        parsed,
        text,
        Expected(max_citation=3, required_terms=("loan", "postgresql"), forbidden_terms=("postgresql",),
                 expect_found=("actors", "rules")),
    )  # fmt: skip
    assert scores == {
        "schema_valid": 1.0,
        "citation_validity": pytest.approx(2 / 3),  # 9 is outside the 3 pieces
        "term_recall": 0.5,
        "no_forbidden_terms": 0.0,
        "checklist_recall": 0.5,
        "checklist_precision": 1.0,
    }
    mapped_checklist = {
        "checklist": {"actors": {"found": True, "evidence": [1]}, "rules": {"found": False, "evidence": []}}
    }
    assert (
        score(mapped_checklist, json.dumps(mapped_checklist), Expected(expect_found=("actors", "rules")))[
            "checklist_recall"
        ]
        == 0.5
    )
    assert (
        score(mapped_checklist, json.dumps(mapped_checklist), Expected(expect_found=("actors", "rules")))[
            "checklist_precision"
        ]
        == 1.0
    )
    assert score(None, "not json", Expected(max_citation=3)) == {"schema_valid": 0.0}


def test_checklist_precision_penalizes_unsupported_found_categories() -> None:
    checklist = {category.value: {"found": True, "evidence": [1]} for category in GapCategory}
    parsed = {"checklist": checklist}
    scores = score(parsed, json.dumps(parsed), Expected(expect_found=("actors", "rules")))
    assert scores["checklist_recall"] == 1.0
    assert scores["checklist_precision"] == pytest.approx(2 / 13)


def test_the_dataset_loads_and_its_hash_covers_cases_and_expectations(tmp_path: Path) -> None:
    shutil.copytree(REPO_ROOT / "evals", tmp_path / "evals")
    cases, digest = load_dataset(tmp_path / "evals", AgentRole.BRD_ANALYST, "smoke")
    assert len(cases) == 3 and len(digest) == 64
    expected = tmp_path / "evals" / "expected" / "brd_analyst" / "smoke" / "lib-goal-scope.json"
    expected.write_text(expected.read_text().replace("lending", "borrowing"))
    assert load_dataset(tmp_path / "evals", AgentRole.BRD_ANALYST, "smoke")[1] != digest
    case = tmp_path / "evals" / "datasets" / "brd_analyst" / "smoke" / "lib-goal-scope.json"
    case.rename(case.with_name("renamed.json"))
    with pytest.raises(HarnessError, match="does not match"):
        load_dataset(tmp_path / "evals", AgentRole.BRD_ANALYST, "smoke")


# ---------------------------------------------------------------------------------------- runner


class _Gateway:
    """Gateway double: records requests; answers from a script (the runner never sees a provider)."""

    def __init__(self, answers: list[Any]) -> None:
        self.answers = answers
        self.requests: list[Any] = []

    def generate(self, request: Any, *, budget: Any, principal_id: str, output_model: Any = None) -> Any:
        self.requests.append((request, principal_id, budget))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        from devteam_core.contracts.llm import ModelResponse, ModelUsage, OutputValidation, Provider  # noqa: PLC0415

        output_model.model_validate(answer)
        return ModelResponse(
            request_id=request.request_id, provider=Provider.OLLAMA, model_id="qwen2.5:3b",
            output_text=json.dumps(answer), parsed=answer, usage=ModelUsage(input_tokens=1, output_tokens=1),
            duration_ms=10, validation=OutputValidation(valid=True),
        )  # fmt: skip

    def model_digest(self, _tag: str) -> str:
        return "a" * 64


def _runner(gateway: _Gateway, *, monotonic: Any = None) -> Runner:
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
        now=lambda: datetime(2026, 11, 25, tzinfo=UTC),
        **({"monotonic": monotonic} if monotonic is not None else {}),
    )


def test_the_runner_uses_the_gateway_as_the_evaluator_with_untrusted_data() -> None:
    checklist = {
        category.value: {
            "found": category is GapCategory.GOAL,
            "evidence": [1] if category is GapCategory.GOAL else [],
        }
        for category in GapCategory
    }
    good = {
        "schema_version": 2,
        "checklist": checklist,
        "business_rules": [],
        "roles": [],
        "permissions": [],
        "entities": [],
        "workflows": [],
        "integrations": [],
        "technology_needs": [],
        "acceptance_criteria": [],
        "constraints": [],
        "gaps": [],
        "requirements": [],
    }
    gateway = _Gateway([good, good, ResourceUnavailableError("model.exhausted", "x")])
    card = _runner(gateway).run(AgentRole.BRD_ANALYST, "brd_analyst.system", 1, "smoke", REPO_ROOT / "evals")
    assert [p for _r, p, _b in gateway.requests] == ["service:evaluator"] * 3
    request = gateway.requests[0][0]
    assert request.messages[0].role.value == "system" and request.messages[1].trust.value == "untrusted"
    assert request.prompt_hash == card.prompt_hash and request.task_id is None
    assert card.cases[0].model_tag == "qwen2.5:3b"
    assert [c.error_code for c in card.cases].count(
        "model.exhausted"
    ) == 1  # a failed case is recorded, not hidden
    assert card.totals["cases"] == 3.0 and card.model_digest == "a" * 64


def test_runner_records_elapsed_time_for_a_model_error() -> None:
    checklist = {category.value: {"found": False, "evidence": []} for category in GapCategory}
    good = {
        "schema_version": 2,
        "checklist": checklist,
        "business_rules": [],
        "roles": [],
        "permissions": [],
        "entities": [],
        "workflows": [],
        "integrations": [],
        "technology_needs": [],
        "acceptance_criteria": [],
        "constraints": [],
        "gaps": [],
        "requirements": [],
    }
    gateway = _Gateway([good, good, ResourceUnavailableError("model.timeout", "timed out")])
    times = iter((1.0, 1.1, 1.2, 1.3, 1.4, 3.9))
    card = _runner(gateway, monotonic=lambda: next(times)).run(
        AgentRole.BRD_ANALYST, "brd_analyst.system", 1, "smoke", REPO_ROOT / "evals"
    )
    assert card.cases[2].duration_ms == 2500


def test_evaluation_job_enforces_approved_case_timeout_and_ram_floor() -> None:
    limits = evaluation_job_limits()
    assert limits.model_call_timeout_s == 150
    assert limits.min_free_ram_mb == 1_933


def test_eval_params_follow_the_agent_budget_profile() -> None:
    profile = load_budgets(REPO_ROOT / "config").profile("brd_analyst")
    assert params_for_profile(profile) == ModelParams(
        max_output_tokens=2304,
        context_window=5632,
        num_threads=10,
        frequency_penalty=0.3,
        temperature=0.0,
        seed=7,
    )


# ---------------------------------------------------------------------------------------- CI gate


def _gate(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GATE), "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
        cwd=REPO_ROOT,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(REPO_ROOT / "config", tmp_path / "config")
    shutil.copytree(REPO_ROOT / "evals", tmp_path / "evals")
    return tmp_path


def _require(root: Path, prompt_id: str) -> None:
    path = root / "config" / "prompts.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["prompts"][prompt_id]["eval_required"] = True
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


def _active_brd_report(root: Path) -> Path:
    """Seed an active-version report from v9 for offline gate tests; no model call is made."""
    config = yaml.safe_load((root / "config" / "prompts.yaml").read_text(encoding="utf-8"))
    entry = config["prompts"]["brd_analyst.system"]
    version = entry["active"]
    report = root / "evals" / "reports" / f"brd_analyst-v{version}.json"
    if report.is_file():
        return report
    source = root / "evals" / "reports" / "brd_analyst-v9.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    data["prompt_version"] = version
    data["prompt_hash"] = entry["released"][version]
    report.write_text(json.dumps(data), encoding="utf-8")
    return report


def test_the_gate_rejects_an_incomplete_evaluation_and_lists_unevaluated_stubs(tmp_path: Path) -> None:
    root = tmp_path / "eval-gate-invalid"
    shutil.copytree(REPO_ROOT / "config", root / "config")
    shutil.copytree(REPO_ROOT / "evals", root / "evals")
    report = _active_brd_report(root)
    data = json.loads(report.read_text(encoding="utf-8"))
    data["cases"][0]["valid"] = False
    report.write_text(json.dumps(data), encoding="utf-8")
    result = _gate(root)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "eval gate: FAILED" in result.stdout
    assert result.stdout.count("not evaluated (stub until its agent part)") == 8  # BRD Analyst, Head required
    assert "report contains invalid cases" in result.stdout


def test_the_gate_fails_for_a_required_prompt_without_a_report(repo: Path) -> None:
    _require(repo, "architect.system")  # negative control: no report exists for the architect
    result = _gate(repo)
    assert result.returncode == 1 and "FAIL  architect.system v1: no report" in result.stdout


def test_the_gate_passes_a_required_prompt_with_a_matching_report(repo: Path) -> None:
    _require(repo, "brd_analyst.system")
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    for case in data["cases"]:
        case["valid"] = True
        case["model_tag"] = data["model_tag"]
        case["duration_ms"] = 20_000
        case["scores"] = {
            "schema_valid": 1.0,
            "citation_validity": 1.0,
            "no_forbidden_terms": 1.0,
            "term_recall": 1.0,
        }
    data["totals"].update(
        schema_valid=1.0,
        citation_validity=1.0,
        no_forbidden_terms=1.0,
        term_recall=1.0,
        checklist_recall=0.70,  # AP-030: retained minimum, inclusive
    )
    report.write_text(json.dumps(data), encoding="utf-8")
    result = _gate(repo)
    assert result.returncode == 0, result.stdout
    active_version = yaml.safe_load((repo / "config" / "prompts.yaml").read_text(encoding="utf-8"))[
        "prompts"
    ]["brd_analyst.system"]["active"]
    assert f"PASS  brd_analyst.system v{active_version}" in result.stdout


def test_check_report_rejects_invalid_evaluation_cases(repo: Path) -> None:
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    data["cases"][0]["valid"] = False  # independent of whether the committed scorecard is fully valid
    data["cases"][0]["scores"] = {"schema_valid": 0.0}
    report.write_text(json.dumps(data), encoding="utf-8")
    result = check_report(
        report,
        prompt_hash=json.loads(report.read_text(encoding="utf-8"))["prompt_hash"],
    )
    assert result is not None and "invalid cases" in result


def test_the_gate_fails_a_stale_or_malformed_report(repo: Path) -> None:
    _require(repo, "brd_analyst.system")
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    data["prompt_hash"] = "f" * 64
    report.write_text(json.dumps(data), encoding="utf-8")
    assert "stale hash" in _gate(repo).stdout
    report.write_text("{}", encoding="utf-8")
    assert "not a valid scorecard" in _gate(repo).stdout


def test_the_gate_fails_when_expected_checklist_data_changes(repo: Path) -> None:
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    for case in data["cases"]:
        case["valid"] = True
    report.write_text(json.dumps(data), encoding="utf-8")
    expected = repo / "evals" / "expected" / "brd_analyst" / "baseline" / "ambiguous-sql.json"
    expected.write_text(expected.read_text().replace('"technology"', '"deployment"'))
    result = _gate(repo)
    assert result.returncode == 1
    assert "another dataset or expected results" in result.stdout


def test_the_gate_rejects_another_model_digest(repo: Path) -> None:
    _require(repo, "brd_analyst.system")
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    data["model_digest"] = "f" * 64
    report.write_text(json.dumps(data), encoding="utf-8")
    result = _gate(repo)
    assert result.returncode == 1
    assert "approved Qwen2.5:1.5b model digest" in result.stdout


def test_the_gate_rejects_a_case_over_the_150_second_cap(repo: Path) -> None:
    _require(repo, "brd_analyst.system")
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    for case in data["cases"]:
        case["valid"] = True
        case["duration_ms"] = 150_001
        case["scores"] = {
            "schema_valid": 1.0,
            "citation_validity": 1.0,
            "no_forbidden_terms": 1.0,
            "term_recall": 1.0,
        }
    data["totals"].update(schema_valid=1.0, citation_validity=1.0, no_forbidden_terms=1.0, term_recall=1.0)
    report.write_text(json.dumps(data), encoding="utf-8")
    result = _gate(repo)
    assert result.returncode == 1 and "runtime exceeds 150000ms" in result.stdout


def test_the_gate_rejects_checklist_recall_below_the_retained_minimum(repo: Path) -> None:
    """AP-030: the owner retained checklist recall >= 0.70; it is enforced, never silently lowered."""
    _require(repo, "brd_analyst.system")
    report = _active_brd_report(repo)
    data = json.loads(report.read_text(encoding="utf-8"))
    for case in data["cases"]:
        case["valid"] = True
        case["model_tag"] = data["model_tag"]
        case["duration_ms"] = 20_000
    data["totals"].update(
        schema_valid=1.0,
        citation_validity=1.0,
        no_forbidden_terms=1.0,
        term_recall=1.0,
        checklist_recall=0.69,
    )
    report.write_text(json.dumps(data), encoding="utf-8")
    result = _gate(repo)
    assert result.returncode == 1 and "checklist_recall 0.69 < 0.70" in result.stdout


def test_written_reports_round_trip(tmp_path: Path) -> None:
    raw = json.loads((REPO_ROOT / "evals" / "reports" / "brd_analyst-v9.json").read_text())
    for case in raw["cases"]:
        case["valid"] = True
    card = Scorecard.model_validate_json(json.dumps(raw))
    json_path, md_path = write_report(card, tmp_path)
    assert check_report(json_path, prompt_hash=card.prompt_hash) is None
    assert card.prompt_hash in md_path.read_text(encoding="utf-8")


# ------------------------------------------------------------- KI-066: per-prompt reports and the name check


def test_reports_are_named_by_prompt_so_two_prompts_of_one_agent_never_collide(tmp_path: Path) -> None:
    analyst = AgentRole.BRD_ANALYST
    assert report_paths(tmp_path, analyst, 15, "brd_analyst.system")[0].name == "brd_analyst-v15.json"
    json_path, md_path = report_paths(tmp_path, analyst, 1, "brd_analyst.verify")
    assert (json_path.name, md_path.name) == ("brd_analyst.verify-v1.json", "brd_analyst.verify-v1.md")
    with pytest.raises(HarnessError, match="not a prompt of"):
        report_paths(tmp_path, analyst, 1, "head.system")


def test_the_name_check_scorer_counts_only_the_kinds_production_acts_on() -> None:
    from devteam_harness.evaluation import EvalCase  # noqa: PLC0415

    case = EvalCase(
        case_id="one-name",
        operation_id="brd_analyst.verify_names",
        output_schema="NameKindDraft",
        data_label="candidate_name",
        data="name: Rust",
    )
    tech, rule = Expected(is_technology=True), Expected(is_technology=False)
    for kind in ("software", "external_system", "other"):  # production keeps the record
        assert name_check_scores(case, tech, {"kind": kind}) == {"technology_kept": 1.0}
        assert name_check_scores(case, rule, {"kind": kind}) == {"non_technology_flagged": 0.0}
    for kind in ("business_rule", "business_data", "person_or_role"):  # production flags it
        assert name_check_scores(case, tech, {"kind": kind}) == {"technology_kept": 0.0}
        assert name_check_scores(case, rule, {"kind": kind}) == {"non_technology_flagged": 1.0}
    assert name_check_scores(case, tech, None) == {"technology_kept": 1.0}  # invalid answer: kept
    assert name_check_scores(case, rule, {"kind": "a rule"}) == {"non_technology_flagged": 0.0}
    assert name_check_scores(case, Expected(), {"kind": "software"}) == {}


def _verify_report(root: Path, *, kept: float = 1.0, flagged: float = 0.75, ms: int = 20_000) -> Path:
    """A synthetic scorecard for the real verify dataset (no model call), written where the gate looks."""
    config = yaml.safe_load((root / "config" / "prompts.yaml").read_text(encoding="utf-8"))
    entry = config["prompts"]["brd_analyst.verify"]
    cases, dataset_hash = load_dataset(root / "evals", AgentRole.BRD_ANALYST, "verify")
    card = {
        "schema_version": 1,
        "agent": "brd_analyst",
        "prompt_id": "brd_analyst.verify",
        "prompt_version": entry["active"],
        "prompt_hash": entry["released"][entry["active"]],
        "model_tag": "qwen2.5:1.5b",
        "model_digest": "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b",
        "dataset": "verify",
        "dataset_sha256": dataset_hash,
        "expectation_sha256": expectation_hash(root / "evals", AgentRole.BRD_ANALYST, "verify"),
        "created_at": "2026-12-22T00:00:00Z",
        "cases": [
            {
                "case_id": c.case_id,
                "valid": True,
                "model_tag": "qwen2.5:1.5b",
                "scores": {},
                "duration_ms": ms,
            }
            for c, _ in cases
        ],
        "totals": {
            "schema_valid": 1.0,
            "technology_kept": kept,
            "non_technology_flagged": flagged,
            "cases": 8.0,
        },
    }
    report = report_paths(root, AgentRole.BRD_ANALYST, entry["active"], "brd_analyst.verify")[0]
    report.write_text(json.dumps(card), encoding="utf-8")
    return report


def test_the_verify_dataset_has_forty_cases_with_both_kinds_of_name() -> None:
    cases, _ = load_dataset(REPO_ROOT / "evals", AgentRole.BRD_ANALYST, "verify")
    assert len(cases) == 40
    answers = [expected.is_technology for _, expected in cases]
    assert answers.count(True) == 25 and answers.count(False) == 15
    assert all(case.operation_id == "brd_analyst.verify_names" for case, _ in cases)


def test_the_gate_passes_a_verify_report_that_meets_its_rules(repo: Path) -> None:
    _verify_report(repo)
    result = _gate(repo)
    assert "PASS  brd_analyst.verify v2" in result.stdout, result.stdout


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"kept": 0.95}, "technology_kept 0.95 < 1.00"),  # a real technology waved through: never allowed
        ({"flagged": 0.5}, "non_technology_flagged 0.5 < 0.75"),
        ({"ms": 60_001}, "runtime exceeds 60000ms"),
    ],
)
def test_the_gate_fails_a_verify_report_below_its_rules(
    repo: Path, change: dict[str, Any], message: str
) -> None:
    _verify_report(repo, **change)
    result = _gate(repo)
    assert result.returncode == 1
    assert "FAIL  brd_analyst.verify v2" in result.stdout and message in result.stdout, result.stdout


def test_a_system_prompt_report_never_satisfies_the_verify_prompt(repo: Path) -> None:
    """KI-066 collision: ``brd_analyst-v2.json`` (the analysis prompt v2) is never a verify v2 report."""
    (repo / "evals" / "reports" / "brd_analyst.verify-v2.json").unlink()
    assert (repo / "evals" / "reports" / "brd_analyst-v2.json").is_file()
    result = _gate(repo)
    assert result.returncode == 1 and "FAIL  brd_analyst.verify v2: no report" in result.stdout
