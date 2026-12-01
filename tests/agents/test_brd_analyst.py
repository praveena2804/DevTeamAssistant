from __future__ import annotations

from typing import Any

from devteam_agents.brd_analyst.behaviour import Behaviour
from devteam_core.contracts.agents import BrdAnalystInput, BrdAnalystOutput, check_output_against_input
from devteam_core.contracts.statuses import AgentRole
from devteam_core.ids import new_id
from devteam_harness.agent_sdk import AgentContext, ModelAnswer, ToolAnswer
from devteam_harness.agent_sdk.context import LLMAccess, ToolAccess

PROJECT = new_id("prj")
RUN = new_id("run")
DOCUMENT = new_id("doc")
CHUNK = "chk_0123456789abcdef0123456789"
SOURCE = "The application shall let a librarian register a loan."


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
        "checklist": [{"category": "features", "found": True, "evidence": [1]}],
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
        "checklist": [{"category": "goal", "found": True, "evidence": [9]}],
    }
    ctx = _context(parsed)
    output = Behaviour().run(ctx, ctx.input)
    assert isinstance(output, dict)
    goal = next(item for item in output["checklist"] if item["category"] == "goal")
    assert goal["status"] == "missing_or_unclear"
    assert goal["source_refs"] == []
