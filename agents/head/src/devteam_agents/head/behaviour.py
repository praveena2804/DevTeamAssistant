"""Head Agent behaviour (Part D; real local model through the LLM Gateway, D-44).

The plan itself is **not** written by the model in Part D: orchestration builds it with the Head's
deterministic template planner and checks it with the plan validator (``template_planner``,
``validator``; roadmap §6.3). The model call here (operation ``plan``, answer contract
``SummaryDraft``) writes the one-line progress summary of the scope it is given.

Part J (D-05): with ``plan_requested`` the model proposes the build plan (operation ``plan_tasks``,
answer contract ``PlanDraft``). Code checks the draft (``planner.draft_problems``); a draft with problems
goes back to the model with the problems as feedback (harness retries). A clean draft becomes candidate
tasks; orchestration sets the write scopes and runs the plan validator, and falls back to the template
plan (disclosed) when the model cannot produce a valid plan.
"""

from __future__ import annotations

from typing import Any

from devteam_agents.head.planner import draft_problems, tasks_from_draft
from devteam_core.contracts.agents import HeadInput, HeadOutput
from devteam_core.contracts.drafts import PlanDraft, SummaryDraft
from devteam_core.contracts.tasks import TaskPlan
from devteam_harness.agent_sdk import AgentContext, DataItem

PLAN_ID_PLACEHOLDER = "pln_00000000000000000000000000"  # replaced by orchestration before validation


class Behaviour:
    def run(self, ctx: AgentContext, given: Any) -> dict[str, Any] | str:
        assert isinstance(given, HeadInput)  # noqa: S101 - checked by the executor
        if given.plan_requested:
            return self.plan(ctx, given)
        keys = ", ".join(given.in_scope_keys) or "none"
        brief = (
            f"Approved specification version: {given.spec_version_id}\n"
            f"In-scope requirement keys ({len(given.in_scope_keys)}): {keys}\n"
            "Build order: architecture, database, backend, frontend, then tests."
        )
        answer = ctx.llm.generate("plan", DataItem("build_scope", brief))
        if not answer.valid or answer.parsed is None:
            return answer.text
        draft = SummaryDraft.model_validate(dict(answer.parsed))
        output = HeadOutput(project_id=given.project_id, run_id=given.run_id, progress_summary=draft.summary)
        return output.model_dump(mode="json")

    def plan(self, ctx: AgentContext, given: HeadInput) -> dict[str, Any] | str:
        keys = "\n".join(given.in_scope_keys) or "(none)"
        brief = (
            f"Approved specification version: {given.spec_version_id}\n"
            f"In-scope requirement keys ({len(given.in_scope_keys)}):\n{keys}\n"
            "Build agents: architect, database_developer, backend_developer, frontend_developer, tester."
        )
        answer = ctx.llm.generate("plan_tasks", DataItem("build_scope", brief))
        if not answer.valid or answer.parsed is None:
            return answer.text
        draft = PlanDraft.model_validate(dict(answer.parsed))
        problems = draft_problems(draft, given.in_scope_keys)
        if problems:
            return answer.text + "\n(rejected: " + "; ".join(problems[:8]) + ")"
        tasks = tasks_from_draft(
            draft, project_id=given.project_id, run_id=given.run_id, spec_version_id=given.spec_version_id
        )
        plan = TaskPlan(
            plan_id=PLAN_ID_PLACEHOLDER, project_id=given.project_id, run_id=given.run_id,
            spec_version_id=given.spec_version_id, tasks=tasks,
        )  # fmt: skip
        output = HeadOutput(
            project_id=given.project_id, run_id=given.run_id, plan=plan, progress_summary=draft.summary
        )
        return output.model_dump(mode="json")


BEHAVIOUR = Behaviour()
