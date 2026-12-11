from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from devteam_agents.brd_analyst.behaviour import Behaviour
from devteam_agents.brd_analyst.spec import SPEC
from devteam_core.contracts.agents import BrdAnalystInput, BrdAnalystOutput, check_output_against_input
from devteam_core.contracts.drafts import AnalysisDraft
from devteam_core.contracts.records import GapCategory
from devteam_core.contracts.statuses import AgentRole
from devteam_core.ids import new_id
from devteam_harness.agent_sdk import AgentContext, ModelAnswer, ToolAnswer
from devteam_harness.agent_sdk.context import LLMAccess, ToolAccess

PROJECT = new_id("prj")
RUN = new_id("run")
DOCUMENT = new_id("doc")
CHUNK = "chk_0123456789abcdef0123456789"
SOURCE = "The application shall let a librarian register a loan."


def test_brd_analyst_uses_its_scoped_generation_budget() -> None:
    assert SPEC.budget_profile == "brd_analyst"


def _context(parsed: dict[str, Any]) -> AgentContext:
    def call_tool(_tool: str, _version: int, _args: dict[str, Any]) -> ToolAnswer:
        return ToolAnswer(
            ok=True,
            value={
                "chunks": [{"chunk_id": CHUNK, "text": SOURCE}],
                "total": 1,
            },
        )

    def generate(_operation: str, _data: Any) -> ModelAnswer:
        return ModelAnswer(text="", parsed=parsed, valid=True)

    return AgentContext(
        role=AgentRole.BRD_ANALYST,
        task_id=new_id("tsk"),
        input=BrdAnalystInput(project_id=PROJECT, run_id=RUN, document_ids=(DOCUMENT,), chunk_ids=(CHUNK,)),
        llm=LLMAccess(generate),
        tools=ToolAccess(call_tool),
        log=None,
    )


def _draft(*, quote: str | None = "librarian register a loan", evidence: int = 1) -> dict[str, Any]:
    return {
        "schema_version": 2,
        "checklist": {
            category.value: {
                "found": category is GapCategory.FEATURES,
                "evidence": [1] if category is GapCategory.FEATURES else [],
            }
            for category in GapCategory
        },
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
        "requirements": [
            {
                "kind": "functional",
                "description": "A librarian can register a loan",
                "evidence": evidence,
                "quote": quote,
            }
        ],
    }


def test_analyst_maps_only_cited_records_and_returns_complete_checklist() -> None:
    ctx = _context(_draft())
    given = ctx.input
    result = Behaviour().run(ctx, given)
    output = BrdAnalystOutput.model_validate(result) if isinstance(result, dict) else None
    assert output is not None
    assert len(output.checklist) == 13
    assert [r.requirement_id for r in output.requirements] == ["FR-001"]
    assert output.requirements[0].source_refs[0].chunk_id == CHUNK
    assert output.requirements[0].source_refs[0].quote == "librarian register a loan"
    check_output_against_input(AgentRole.BRD_ANALYST, given, output)


def test_analyst_drops_invented_quotes_and_out_of_range_citations() -> None:
    ctx = _context(_draft(quote="the BRD says to use Angular", evidence=2))
    output = Behaviour().run(ctx, ctx.input)
    assert isinstance(output, dict)
    assert output["requirements"] == []
    assert len(output["checklist"]) == 13


def test_analyst_does_not_mark_checklist_found_without_valid_evidence() -> None:
    parsed = {
        **_draft(),
        "checklist": {
            category.value: {
                "found": category is GapCategory.GOAL,
                "evidence": [9] if category is GapCategory.GOAL else [],
            }
            for category in GapCategory
        },
    }
    ctx = _context(parsed)
    output = Behaviour().run(ctx, ctx.input)
    assert isinstance(output, dict)
    goal = next(item for item in output["checklist"] if item["category"] == "goal")
    assert goal["status"] == "missing_or_unclear"
    assert goal["source_refs"] == []


def test_analysis_draft_requires_every_checklist_category() -> None:
    entries = {category.value: {"found": False, "evidence": []} for category in GapCategory}
    base = {
        "schema_version": 2,
        "checklist": entries,
        "requirements": [],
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
    }
    AnalysisDraft.model_validate(base)
    assert len(GapCategory) == 13

    with pytest.raises(ValidationError, match="checklist"):
        AnalysisDraft.model_validate(
            {"schema_version": 2, **{k: v for k, v in base.items() if k != "checklist"}}
        )
    with pytest.raises(ValidationError, match="business_rules"):
        AnalysisDraft.model_validate({k: v for k, v in base.items() if k != "business_rules"})
    with pytest.raises(ValidationError, match="Field required"):
        AnalysisDraft.model_validate(
            {"schema_version": 2, "checklist": {k: v for k, v in entries.items() if k != "goal"}}
        )

    schema = AnalysisDraft.model_json_schema()
    assert "checklist" in schema["required"]
    checklist_schema = schema["$defs"]["ChecklistDraft"]
    assert set(checklist_schema["required"]) == {category.value for category in GapCategory}
