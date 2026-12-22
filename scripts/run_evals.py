"""Run a prompt evaluation with the local model and write its scorecard (HC-09; Working Plan §13.3).

    uv run python scripts/run_evals.py --agent brd_analyst --dataset smoke [--prompt-version 1]
    uv run python scripts/run_evals.py --agent brd_analyst --prompt-id brd_analyst.verify --dataset verify

Owner-run, real local Ollama only (never in CI). Every call goes through the LLM Gateway as the
``service:evaluator`` principal under a job budget. Model-call records go to a separate evaluation database
(``<data_dir>/evals/state.db``) so the platform's own database is never touched. The scorecard is written to
``evals/reports/<agent>-v<N>.json`` and ``docs/evals/<agent>-v<N>.md`` (``<prompt_id>-v<N>`` for a prompt
other than ``<agent>.system``).
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from pydantic import ValidationError

from devteam_agents.head.planner import BUILD_AGENTS, draft_problems
from devteam_core.config import load_settings
from devteam_core.contracts import CONTRACT_MODELS
from devteam_core.contracts.drafts import NOT_TECHNOLOGY_KINDS, NameKindDraft, PlanDraft
from devteam_core.contracts.llm import ModelParams
from devteam_core.contracts.statuses import AgentRole
from devteam_core.logging import configure_logging
from devteam_core.paths import find_repo_root
from devteam_harness.budgets import BudgetProfile
from devteam_harness.budgets.jobs import JobBudget, JobLimits
from devteam_harness.evaluation import CaseScorer, EvalCase, Expected, Runner, write_report
from devteam_harness.guardrails.input import InputGuard
from devteam_harness.prompts.files import build_file_registries, code_root
from devteam_orchestration.runtime import build_runtime
from devteam_state import create_sqlite_engine, session_factory, upgrade

EVALUATION_MODEL_TIMEOUT_S = 150
EVALUATION_MIN_FREE_RAM_MB = 1_933


def params_for_profile(profile: BudgetProfile) -> ModelParams:
    """Build deterministic evaluation parameters from an agent's task budget profile."""
    return ModelParams(
        max_output_tokens=profile.max_output_tokens,
        context_window=profile.context_window,
        num_threads=profile.num_threads,
        frequency_penalty=profile.frequency_penalty,
        temperature=0.0,
        seed=7,
    )


def head_plan_scores(_case: EvalCase, expected: Expected, parsed: dict[str, Any] | None) -> dict[str, float]:
    """KI-062: score a Head planner answer with the production code checks (first answer, no feedback).

    ``plan_accepted`` 1 when ``draft_problems`` finds nothing; ``key_coverage`` the share of in-scope keys
    some step carries; ``agent_coverage`` the share of the five build agents that have a step.
    """
    zero = {"plan_accepted": 0.0, "key_coverage": 0.0, "agent_coverage": 0.0}
    if parsed is None:
        return zero
    try:
        draft = PlanDraft.model_validate(parsed)
    except ValidationError:
        return zero
    scope = set(expected.scope_keys)
    covered = {key for step in draft.steps for key in step.requirement_ids} & scope
    agents = set(BUILD_AGENTS.split(", "))
    present = {AgentRole(step.agent).value for step in draft.steps} & agents
    return {
        "plan_accepted": 0.0 if draft_problems(draft, expected.scope_keys) else 1.0,
        "key_coverage": len(covered) / len(scope) if scope else 1.0,
        "agent_coverage": len(present) / len(agents),
    }


def name_check_scores(_case: EvalCase, expected: Expected, parsed: dict[str, Any] | None) -> dict[str, float]:
    """KI-066: score a BRD Analyst ``verify_names`` answer the way production uses it.

    Production acts only on a kind in ``NOT_TECHNOLOGY_KINDS`` (the record becomes an open gap); any other
    kind or an unusable answer keeps the record. ``technology_kept`` (scored for real technologies and
    systems) is 1 when the record is kept; ``non_technology_flagged`` (scored for other names) is 1 when it
    is flagged. An invalid answer keeps the record; the gate's ``schema_valid`` minimum still fails it.
    """
    if expected.is_technology is None:
        return {}
    kind: str | None = None
    if parsed is not None:
        try:
            kind = NameKindDraft.model_validate(parsed).kind
        except ValidationError:
            kind = None
    flagged = kind in NOT_TECHNOLOGY_KINDS
    if expected.is_technology:
        return {"technology_kept": 0.0 if flagged else 1.0}
    return {"non_technology_flagged": 1.0 if flagged else 0.0}


# Agent-specific scorers, keyed by prompt ID.
CASE_SCORERS: dict[str, CaseScorer] = {
    "head.system": head_plan_scores,
    "brd_analyst.verify": name_check_scores,
}


def evaluation_job_limits() -> JobLimits:
    """Keep evaluation calls under the approved CPU case ceiling and model RAM safeguard."""
    return JobLimits(
        max_model_calls=60,
        max_tokens=400_000,
        max_minutes=60,
        model_call_timeout_s=EVALUATION_MODEL_TIMEOUT_S,
        min_free_ram_mb=EVALUATION_MIN_FREE_RAM_MB,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a prompt evaluation with the local model")
    parser.add_argument("--agent", required=True, choices=[a.value for a in AgentRole])
    parser.add_argument("--dataset", default="smoke")
    parser.add_argument("--prompt-version", type=int, default=None)
    parser.add_argument("--prompt-id", default=None, help="default: <agent>.system")
    args = parser.parse_args(argv)

    settings = load_settings()
    configure_logging(settings)
    config_dir = find_repo_root() / "config"
    prompts, _skills = build_file_registries(config_dir)
    prompt_id = args.prompt_id or f"{args.agent}.system"
    if not prompt_id.startswith(f"{args.agent}."):
        raise SystemExit(f"{prompt_id} is not a prompt of {args.agent}")
    version = args.prompt_version or prompts.config.prompts[prompt_id].active

    db = settings.data_dir / "evals" / "state.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    upgrade(db)
    engine = create_sqlite_engine(db)
    runtime = build_runtime(settings, session_factory(engine))
    try:
        gateway = runtime.gateway
        if gateway is None:
            raise SystemExit("the runtime has no LLM gateway")

        def budget() -> JobBudget:
            return JobBudget(evaluation_job_limits(), project_id=None)

        runner = Runner(
            gateway,
            prompts,
            InputGuard(runtime.guardrails.input),
            CONTRACT_MODELS.get,
            new_budget=budget,
            now=runtime.clock.now,
            params=params_for_profile(
                runtime.budgets.profile(runtime.registry.get(AgentRole(args.agent)).budget_profile)
            ),
            case_scorer=CASE_SCORERS.get(prompt_id),
        )
        root = code_root()
        card = runner.run(AgentRole(args.agent), prompt_id, version, args.dataset, root / "evals")
        json_path, md_path = write_report(card, root)
    finally:
        runtime.close()
        engine.dispose()
    print(f"{card.prompt_id} v{card.prompt_version} on {card.model_tag}: {card.totals}")
    print(f"wrote {json_path.relative_to(root).as_posix()} and {md_path.relative_to(root).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
