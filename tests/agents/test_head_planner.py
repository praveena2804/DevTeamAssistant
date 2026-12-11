"""Part J Head Agent model planner: draft checks and conversion; the plan validator stays the authority."""

from __future__ import annotations

from typing import Any

import pytest

from devteam_agents.head.planner import draft_problems, tasks_from_draft
from devteam_agents.head.validator import PlanContext, validate_plan
from devteam_core.contracts.drafts import PlanDraft
from devteam_core.contracts.statuses import AgentRole

P, R, S = "prj_01KFE0000000000000000000PG", "run_01KFE0000000000000000000RN", "spv_01KFE0000000000000000000SV"
SCOPE = ("FR-001", "FR-002", "NFR-001")
SCOPES = {
    AgentRole.ARCHITECT: ("generated/docs/", "generated/contracts/"),
    AgentRole.DATABASE_DEVELOPER: ("generated/backend/app/models/",),
    AgentRole.BACKEND_DEVELOPER: ("generated/backend/",),
    AgentRole.FRONTEND_DEVELOPER: ("generated/frontend/",),
    AgentRole.TESTER: ("generated/backend/tests/",),
}


def draft(steps: list[dict[str, Any]]) -> PlanDraft:
    return PlanDraft.model_validate({"summary": "Build the library app", "steps": steps})


GOOD = [
    {"agent": "architect", "requirement_ids": list(SCOPE), "after": []},
    {"agent": "database_developer", "requirement_ids": ["FR-001", "FR-002"], "after": [0]},
    {"agent": "backend_developer", "requirement_ids": ["FR-001", "FR-002"], "after": [1]},
    {"agent": "frontend_developer", "requirement_ids": ["FR-001", "NFR-001"], "after": [2]},
    {"agent": "tester", "requirement_ids": list(SCOPE), "after": [2, 3]},
]


def test_a_good_draft_becomes_a_valid_covering_plan() -> None:
    good = draft(GOOD)
    assert draft_problems(good, SCOPE) == []
    tasks = tasks_from_draft(good, project_id=P, run_id=R, spec_version_id=S)
    with_scopes = [t.model_copy(update={"permitted_paths": SCOPES[t.agent_type]}) for t in tasks]
    checked = validate_plan(
        with_scopes,
        PlanContext(plan_id="pln_01KFE0000000000000000000PX", project_id=P, run_id=R, spec_version_id=S,
                    in_scope_keys=frozenset(SCOPE), write_scopes=SCOPES, source="model"),
    )  # fmt: skip
    assert checked.plan is not None, checked.report
    assert tasks[4].depends_on == (tasks[2].task_id, tasks[3].task_id)
    assert {t.operation_id for t in tasks} >= {"architect.design", "tester.generate_tests"}


@pytest.mark.parametrize(
    ("steps", "expected"),
    [
        ([{**GOOD[0], "requirement_ids": ["FR-001"]}, *GOOD[1:3]], "not covered by any step: NFR-001"),
        ([GOOD[0], {**GOOD[1], "requirement_ids": ["FR-999"]}], "unknown requirement keys FR-999"),
        ([GOOD[0], {**GOOD[1], "after": [2]}, {**GOOD[2], "after": [1]}], "cycle"),
        ([GOOD[0], {**GOOD[1], "after": [7]}], "does not exist"),
        ([{**GOOD[0], "requirement_ids": list(SCOPE)}], "no step for:"),
        ([{**GOOD[0], "after": [0]}, GOOD[1]], "names the step itself"),
        ([{**GOOD[1], "requirement_ids": list(SCOPE), "after": []}], "no architecture step"),
        ([GOOD[0], {**GOOD[1], "after": []}], "must wait"),
        (
            [GOOD[0], {"agent": "documenter", "requirement_ids": ["FR-001"], "after": [0]}],
            "cannot be scheduled",
        ),
    ],
)
def test_invalid_drafts_are_rejected_with_a_reason(steps: list[dict[str, Any]], expected: str) -> None:
    problems = draft_problems(draft(steps), SCOPE)
    assert any(expected in p for p in problems), problems


def test_the_draft_contract_refuses_unknown_agents() -> None:
    with pytest.raises(ValueError, match="agent"):
        draft([{"agent": "eleventh_agent", "requirement_ids": ["FR-001"], "after": []}])
