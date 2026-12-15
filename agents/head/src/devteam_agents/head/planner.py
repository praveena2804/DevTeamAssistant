"""Head Agent model planner (Part J; D-05): turn the model's ``PlanDraft`` into candidate plan tasks.

The model proposes *what* to build in which order: steps naming a build agent, the requirement keys the
step carries and the earlier steps it waits for. Everything else is decided by code here: task IDs,
operation IDs, objectives' fallbacks, done criteria and the spec binding. Write scopes are not the model's
to choose either: the caller fills them in from configuration before the plan validator runs.

:func:`draft_problems` checks a draft before it leaves the agent (unknown or missing keys, bad step
references, cycles, an architecture step that is not first). A draft with problems goes back to the model
with the problems as feedback (the harness retries); repeated failure ends the task, and orchestration
then uses the deterministic template plan and says so (``plan.template_fallback``).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

from devteam_agents.head.template_planner import KEYS_PER_TASK, TEMPLATE
from devteam_agents.head.validator import find_cycle
from devteam_core.contracts.drafts import PlanDraft, PlanStepDraft
from devteam_core.contracts.statuses import AgentRole
from devteam_core.contracts.tasks import AgentTask
from devteam_core.ids import new_id

_STAGES = {stage.role: stage for stage in TEMPLATE}


BUILD_AGENTS = "architect, database_developer, backend_developer, frontend_developer, tester"


def plan_brief(spec_version_id: str, in_scope_keys: Iterable[str]) -> str:
    """The DATA the planner model is given (also the exact text of every ``head/plan`` evaluation case)."""
    keys = tuple(in_scope_keys)
    listed = "\n".join(keys) or "(none)"
    return (
        f"Approved specification version: {spec_version_id}\n"
        f"In-scope requirement keys ({len(keys)}):\n{listed}\n"
        f"Build agents: {BUILD_AGENTS}."
    )


def draft_problems(draft: PlanDraft, in_scope_keys: Iterable[str]) -> list[str]:
    """Why a draft cannot become a plan (empty when it can). Deterministic; no model."""
    scope = set(in_scope_keys)
    problems: list[str] = []
    covered: set[str] = set()
    for index, step in enumerate(draft.steps):
        problems.extend(_step_problems(index, step, scope, len(draft.steps)))
        covered |= set(step.requirement_ids)
    missing = sorted(scope - covered)
    if missing:
        problems.append(f"requirement keys not covered by any step: {', '.join(missing[:20])}")
    graph = {
        str(i): {str(a) for a in s.after if 0 <= a < len(draft.steps)} for i, s in enumerate(draft.steps)
    }
    cycle = find_cycle(graph)
    if cycle:
        problems.append("the steps wait for each other in a cycle: " + " -> ".join(cycle))
    roles = [AgentRole(s.agent) for s in draft.steps]
    absent = [role.value for role in _STAGES if role not in roles]
    if absent:  # the target app needs every build stage; coverage alone is not a buildable plan
        problems.append(f"no step for: {', '.join(absent)} (every build agent needs at least one step)")
    if AgentRole.ARCHITECT not in roles:
        problems.append("there is no architecture step")
    else:
        for index, step in enumerate(draft.steps):
            if AgentRole(step.agent) is not AgentRole.ARCHITECT and not _waits_for_architect(draft, index):
                problems.append(f"step {index}: must wait (directly or indirectly) for an architecture step")
    return problems


def _step_problems(index: int, step: PlanStepDraft, scope: set[str], total: int) -> list[str]:
    problems: list[str] = []
    if AgentRole(step.agent) not in _STAGES:
        problems.append(f"step {index}: '{step.agent}' cannot be scheduled in a build plan")
    unknown = sorted(set(step.requirement_ids) - scope)
    if unknown:
        problems.append(f"step {index}: unknown requirement keys {', '.join(unknown[:10])}")
    if len(step.requirement_ids) > KEYS_PER_TASK:
        problems.append(f"step {index}: more than {KEYS_PER_TASK} requirement keys")
    for after in step.after:
        if after == index:
            problems.append(f"step {index}: 'after' names the step itself ({after}); use earlier steps only")
        elif not 0 <= after < total:
            problems.append(f"step {index}: 'after' refers to a step that does not exist ({after})")
    return problems


def _waits_for_architect(draft: PlanDraft, index: int) -> bool:
    seen: set[int] = set()
    stack = list(draft.steps[index].after)
    while stack:
        current = stack.pop()
        if current in seen or not 0 <= current < len(draft.steps):
            continue
        seen.add(current)
        if AgentRole(draft.steps[current].agent) is AgentRole.ARCHITECT:
            return True
        stack.extend(draft.steps[current].after)
    return False


def tasks_from_draft(
    draft: PlanDraft,
    *,
    project_id: str,
    run_id: str,
    spec_version_id: str,
    make_id: Callable[[str], str] = new_id,
) -> tuple[AgentTask, ...]:
    """Candidate tasks for a problem-free draft (``permitted_paths`` empty: the caller sets them)."""
    ids = [make_id("tsk") for _ in draft.steps]
    tasks = []
    for index, step in enumerate(draft.steps):
        stage = _STAGES[AgentRole(step.agent)]
        tasks.append(
            AgentTask(
                task_id=ids[index],
                project_id=project_id,
                run_id=run_id,
                agent_type=stage.role,
                operation_id=stage.operation_id,
                objective=(step.objective or stage.objective)[:2_000],
                requirement_ids=tuple(dict.fromkeys(step.requirement_ids)),
                depends_on=tuple(dict.fromkeys(ids[a] for a in step.after)),
                done_criteria=(stage.done_criterion,),
                spec_version_id=spec_version_id,
            )
        )
    return tuple(tasks)
