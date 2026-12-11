"""CI eval gate (HC-09/HC-16; AC-F-05; D-56). Offline: never calls a model.

    uv run python scripts/check_eval_gate.py [--root <repository root>]

For every **active** prompt version in ``config/prompts.yaml``:

* ``eval_required: true`` → ``evals/reports/<agent>-v<N>.json`` must exist, be a valid scorecard and carry
  exactly the prompt's released hash (and a model digest). Otherwise the gate fails (exit 1).
* ``eval_required: false`` (the Part D stub prompts until their agent part supplies a dataset) → listed as
  "not evaluated", never silently passed. A report that exists anyway is still checked and reported.

Pass thresholds are not enforced here; they are set per agent part (D-12).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from devteam_core.contracts.statuses import AgentRole
from devteam_harness.evaluation import check_report, report_paths
from devteam_harness.prompts.files import eval_required, load_prompt_config

REPO = Path(__file__).resolve().parents[1]

# D-12 owner-approved quality thresholds. Checklist recall >= 0.70 retained by the owner (AP-030, 2026-12-11).
APPROVED_MINIMUMS = {
    "schema_valid": 1.00,
    "citation_validity": 1.00,
    "no_forbidden_terms": 1.00,
    "term_recall": 0.95,
    "checklist_recall": 0.70,
}
MAX_CASE_RUNTIME_MS = 150_000  # Owner approved CPU-only cap on 2026-12-03; supersedes 35 seconds.
APPROVED_MODEL_TAG = "qwen2.5:1.5b"
APPROVED_MODEL_DIGEST = "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"


def check(root: Path) -> tuple[bool, list[str]]:
    config = load_prompt_config(root / "config")
    lines: list[str] = []
    ok = True
    for prompt_id, version, required in eval_required(config):
        agent = AgentRole(prompt_id.split(".", 1)[0])
        prompt_hash = config.prompts[prompt_id].released[version]
        report, _md = report_paths(root, agent, version)
        problem = check_report(report, prompt_hash=prompt_hash, evals_root=root / "evals", agent=agent)
        if required:
            failures = [problem] if problem is not None else []
            try:
                card = json.loads(report.read_text(encoding="utf-8"))
                if agent is AgentRole.BRD_ANALYST and (
                    card.get("model_tag") != APPROVED_MODEL_TAG
                    or card.get("model_digest") != APPROVED_MODEL_DIGEST
                    or any(case.get("model_tag") != APPROVED_MODEL_TAG for case in card.get("cases", []))
                ):
                    failures.append("report does not use the approved Qwen2.5:1.5b model digest")
                failures.extend(
                    f"{metric} {card.get('totals', {}).get(metric)!r} < {minimum:.2f}"
                    for metric, minimum in APPROVED_MINIMUMS.items()
                    if not isinstance(card.get("totals", {}).get(metric), (int, float))
                    or card["totals"][metric] < minimum
                )
                slow = [
                    f"{case.get('case_id')} {case.get('duration_ms')}ms"
                    for case in card.get("cases", [])
                    if not isinstance(case.get("duration_ms"), int)
                    or case["duration_ms"] > MAX_CASE_RUNTIME_MS
                ]
                if len(card.get("cases", [])) != 8:
                    failures.append(f"expected 8 cases, found {len(card.get('cases', []))}")
                if slow:
                    failures.append(f"runtime exceeds {MAX_CASE_RUNTIME_MS}ms: {', '.join(slow)}")
                if failures:
                    ok = False
                    lines.append(f"FAIL  {prompt_id} v{version}: " + "; ".join(failures))
                else:
                    lines.append(
                        f"PASS  {prompt_id} v{version}: approved metrics/runtime and prompt, dataset, "
                        "expectation hashes match"
                    )
            except (OSError, ValueError, TypeError) as exc:
                ok = False
                details = "; ".join(failures)
                lines.append(
                    f"FAIL  {prompt_id} v{version}: {details}; cannot evaluate thresholds "
                    f"({type(exc).__name__})"
                )
        else:
            note = "" if problem == "no report" else f" (report present: {problem or 'matches'})"
            lines.append(f"SKIP  {prompt_id} v{version}: not evaluated (stub until its agent part){note}")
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
