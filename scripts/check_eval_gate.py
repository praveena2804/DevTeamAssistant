"""CI eval gate (HC-09/HC-16; AC-F-05; D-56). Offline: never calls a model.

    uv run python scripts/check_eval_gate.py [--root <repository root>]

For every **active** prompt version in ``config/prompts.yaml``:

* ``eval_required: true`` → ``evals/reports/<agent>-v<N>.json`` (``<prompt_id>-v<N>.json`` for a prompt other
  than ``<agent>.system``) must exist, be a valid scorecard and carry
  exactly the prompt's released hash (and a model digest). Otherwise the gate fails (exit 1).
* ``eval_required: false`` (the Part D stub prompts until their agent part supplies a dataset) → listed as
  "not evaluated", never silently passed. A report that exists anyway is still checked and reported.

Pass thresholds are set per agent part (D-12) and enforced here per prompt ID (``RULES``); a required
prompt without thresholds fails.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from devteam_core.contracts.statuses import AgentRole
from devteam_harness.evaluation import check_report, report_paths
from devteam_harness.prompts.files import eval_required, load_prompt_config

REPO = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class GateRules:
    """What a required report of one agent must show (thresholds are set per agent part, D-12)."""

    minimums: dict[str, float]
    cases: int
    max_case_ms: int
    model_tags: frozenset[str]  # every case and the report must use one of these
    model_digest: str | None = None  # when set, the report's digest must match exactly
    model_label: str = ""  # how the digest-pinned model is named in a failure


# BRD Analyst (Part H): D-12 owner-approved thresholds; checklist recall >= 0.70 retained by the owner
# (AP-030, 2026-12-11); 150 s CPU-only cap approved 2026-12-03 (supersedes 35 s); exact Qwen2.5:1.5b digest.
BRD_ANALYST_RULES = GateRules(
    minimums={
        "schema_valid": 1.00,
        "citation_validity": 1.00,
        "no_forbidden_terms": 1.00,
        "term_recall": 0.95,
        "checklist_recall": 0.70,
    },
    cases=8,
    max_case_ms=150_000,
    model_tags=frozenset({"qwen2.5:1.5b"}),
    model_digest="65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b",
    model_label="Qwen2.5:1.5b",
)
# Head planner (Part J, KI-062; set before the first run, recorded for owner review): every answer
# schema-valid; at least 3 of 4 FIRST answers pass every production code check (production also retries
# with feedback and then falls back to the disclosed template plan); the instruct slot's approved models
# (qwen2.5:3b, or its qwen2.5:1.5b fallback when the 1,933 MB safeguard does not admit the 3b); the 180 s
# model call cap of config/budgets.yaml.
HEAD_RULES = GateRules(
    minimums={"schema_valid": 1.00, "plan_accepted": 0.75},
    cases=8,
    max_case_ms=180_000,
    model_tags=frozenset({"qwen2.5:3b", "qwen2.5:1.5b"}),
)
# BRD Analyst name check (KI-066; thresholds set before the first run, recorded for owner review as DV-050).
# Every answer schema-valid; a real technology or connected system is NEVER flagged (technology_kept 1.00:
# a wrong flag would take a real need away from D-60); at least 3 of 4 other names flagged (a missed one
# stays a need, i.e. the old, safe behaviour); 40 single-name cases (one name per call, v2); a 60 s case
# cap; exact Qwen2.5:1.5b digest.
BRD_ANALYST_VERIFY_RULES = GateRules(
    minimums={"schema_valid": 1.00, "technology_kept": 1.00, "non_technology_flagged": 0.75},
    cases=40,
    max_case_ms=60_000,
    model_tags=frozenset({"qwen2.5:1.5b"}),
    model_digest="65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b",
    model_label="Qwen2.5:1.5b",
)
RULES: dict[str, GateRules] = {
    "brd_analyst.system": BRD_ANALYST_RULES,
    "brd_analyst.verify": BRD_ANALYST_VERIFY_RULES,
    "head.system": HEAD_RULES,
}


def rule_failures(card: dict[str, Any], rules: GateRules) -> list[str]:
    """Every way a parsed scorecard misses its agent's rules (empty when it meets them)."""
    failures: list[str] = []
    cases = card.get("cases", [])
    if card.get("model_tag") not in rules.model_tags or any(
        case.get("model_tag") not in rules.model_tags for case in cases
    ):
        failures.append(f"report does not use an approved model ({', '.join(sorted(rules.model_tags))})")
    if rules.model_digest is not None and card.get("model_digest") != rules.model_digest:
        failures.append(f"report does not use the approved {rules.model_label} model digest")
    totals = card.get("totals", {})
    failures.extend(
        f"{metric} {totals.get(metric)!r} < {minimum:.2f}"
        for metric, minimum in rules.minimums.items()
        if not isinstance(totals.get(metric), (int, float)) or totals[metric] < minimum
    )
    if len(cases) != rules.cases:
        failures.append(f"expected {rules.cases} cases, found {len(cases)}")
    slow = [
        f"{case.get('case_id')} {case.get('duration_ms')}ms"
        for case in cases
        if not isinstance(case.get("duration_ms"), int) or case["duration_ms"] > rules.max_case_ms
    ]
    if slow:
        failures.append(f"runtime exceeds {rules.max_case_ms}ms: {', '.join(slow)}")
    return failures


def check(root: Path) -> tuple[bool, list[str]]:
    config = load_prompt_config(root / "config")
    lines: list[str] = []
    ok = True
    for prompt_id, version, required in eval_required(config):
        agent = AgentRole(prompt_id.split(".", 1)[0])
        prompt_hash = config.prompts[prompt_id].released[version]
        report, _md = report_paths(root, agent, version, prompt_id)
        problem = check_report(report, prompt_hash=prompt_hash, evals_root=root / "evals", agent=agent)
        if not required:
            note = "" if problem == "no report" else f" (report present: {problem or 'matches'})"
            lines.append(f"SKIP  {prompt_id} v{version}: not evaluated (stub until its agent part){note}")
            continue
        failures = [problem] if problem is not None else []
        rules = RULES.get(prompt_id)
        if rules is None:  # fail closed: a required evaluation without approved thresholds never passes
            failures.append("no gate thresholds are defined for this prompt")
        elif problem != "no report":
            try:
                failures.extend(rule_failures(json.loads(report.read_text(encoding="utf-8")), rules))
            except (OSError, ValueError, TypeError) as exc:
                failures.append(f"cannot evaluate thresholds ({type(exc).__name__})")
        if failures:
            ok = False
            lines.append(f"FAIL  {prompt_id} v{version}: " + "; ".join(failures))
        else:
            lines.append(
                f"PASS  {prompt_id} v{version}: approved metrics/runtime and prompt, dataset, "
                "expectation hashes match"
            )
    return ok, lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CI eval gate")
    parser.add_argument("--root", type=Path, default=REPO)
    args = parser.parse_args(argv)
    ok, lines = check(args.root)
    print("\n".join(lines))
    print("eval gate: passed" if ok else "eval gate: FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
