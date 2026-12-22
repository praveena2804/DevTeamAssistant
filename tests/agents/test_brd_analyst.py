from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import ValidationError

from devteam_agents.brd_analyst.behaviour import MAX_NAME_CHECKS, Behaviour, _check_material
from devteam_agents.brd_analyst.spec import SPEC
from devteam_core.contracts.agents import BrdAnalystInput, BrdAnalystOutput, check_output_against_input
from devteam_core.contracts.drafts import NOT_TECHNOLOGY_KINDS, AnalysisDraft
from devteam_core.contracts.records import GapCategory, GapKind, GapStatus
from devteam_core.contracts.statuses import AgentRole
from devteam_core.ids import new_id
from devteam_core.paths import find_repo_root
from devteam_harness.agent_sdk import AgentContext, ModelAnswer, ToolAnswer
from devteam_harness.agent_sdk.context import LLMAccess, ToolAccess
from scripts.build_verify_dataset import CASES

PROJECT = new_id("prj")
RUN = new_id("run")
DOCUMENT = new_id("doc")
CHUNK = "chk_0123456789abcdef0123456789"
SOURCE = "The application shall let a librarian register a loan."


def test_brd_analyst_uses_its_scoped_generation_budget() -> None:
    assert SPEC.budget_profile == "brd_analyst"


def _context(
    parsed: dict[str, Any],
    source: str = SOURCE,
    *,
    check: Any = None,
    calls: list[tuple[str, Any]] | None = None,
) -> AgentContext:
    """A fake context. ``check`` answers the ``verify_names`` operation (KI-066); without it the fake
    returns the analysis for every operation, which the analyst must treat as an invalid check answer."""

    def call_tool(_tool: str, _version: int, _args: dict[str, Any]) -> ToolAnswer:
        return ToolAnswer(
            ok=True,
            value={
                "chunks": [{"chunk_id": CHUNK, "text": source}],
                "total": 1,
            },
        )

    def generate(operation: str, data: Any) -> ModelAnswer:
        if calls is not None:
            calls.append((operation, data))
        if operation == "verify_names" and check is not None:
            return check(data)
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


def test_analyst_keeps_only_technologies_and_integrations_the_excerpt_names() -> None:
    """KI-064: a technology need or an integration is kept only if its cited excerpt contains its name.
    Names copied from instructions ("SQLite") or invented systems ("library system") are dropped."""
    source = "The library web application uses React 18 and FastAPI and sends reminders through Twilio."
    parsed = {
        **_draft(quote=None),
        "technology_needs": [
            {"layer": "frontend", "name": "React 18", "evidence": 1},
            {"layer": "backend", "name": "fastapi", "evidence": 1},
            {"layer": "frontend", "name": "React", "evidence": 1},
            {"layer": "database", "name": "SQLite", "evidence": 1},
            {"layer": "frontend", "name": "Reactive", "evidence": 1},
            {"layer": "backend", "name": "FastAPI", "evidence": 2},
        ],
        "integrations": [
            {"name": "Twilio", "description": "Sends reminders", "evidence": 1},
            {"name": "library system", "description": "Connects to lending", "evidence": 1},
        ],
    }
    ctx = _context(parsed, source)
    output = Behaviour().run(ctx, ctx.input)
    assert isinstance(output, dict)
    assert [t["name"] for t in output["technology_needs"]] == ["React 18", "fastapi", "React"]
    assert [i["name"] for i in output["integrations"]] == ["Twilio"]


def test_analyst_never_reports_its_own_data_entities_as_integrations_or_technologies() -> None:
    """KI-064: "loan" was both a data entity and an "integration"; the solution's data is neither."""
    source = "Members borrow books. Each loan is stored in PostgreSQL and loans sync to Twilio."
    parsed = {
        **_draft(quote=None),
        "entities": [{"name": "Loan", "attributes": [], "relationships": [], "evidence": 1}],
        "technology_needs": [
            {"layer": "database", "name": "loan", "evidence": 1},
            {"layer": "database", "name": "PostgreSQL", "evidence": 1},
        ],
        "integrations": [
            {"name": "loans", "description": "The loan records", "evidence": 1},
            {"name": "Twilio", "description": "Loans sync to it", "evidence": 1},
        ],
    }
    ctx = _context(parsed, source)
    output = Behaviour().run(ctx, ctx.input)
    assert isinstance(output, dict)
    assert [e["name"] for e in output["entities"]] == ["Loan"]
    assert [t["name"] for t in output["technology_needs"]] == ["PostgreSQL"]
    assert [i["name"] for i in output["integrations"]] == ["Twilio"]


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


# --------------------------------------------------------------------- KI-066: the name check

_NAMED = (
    "Each loan follows the Harbour-12 discount clause. Loans are stored in PostgreSQL and sent to Twilio."
)


def _named_draft() -> dict[str, Any]:
    return {
        **_draft(quote=None),
        "technology_needs": [
            {"layer": "database", "name": "Harbour-12 discount clause", "evidence": 1},
            {"layer": "database", "name": "PostgreSQL", "evidence": 1},
        ],
        "integrations": [{"name": "Twilio", "description": "Receives loans", "evidence": 1}],
    }


def _kinds(**by_name: str) -> Any:
    """A check answer per name (from the material the analyst sends); unnamed names answer "software"."""

    def answer(data: Any) -> ModelAnswer:
        (item,) = data
        name = item.content.split("\n", 1)[0].removeprefix("name: ")
        return ModelAnswer(text="", parsed={"kind": by_name.get(name, "software")}, valid=True)

    return answer


def _checked(check: Any, draft: dict[str, Any] | None = None, source: str = _NAMED) -> Any:
    calls: list[tuple[str, Any]] = []
    ctx = _context(draft or _named_draft(), source, check=check, calls=calls)
    output = BrdAnalystOutput.model_validate(Behaviour().run(ctx, ctx.input))
    check_output_against_input(AgentRole.BRD_ANALYST, ctx.input, output)
    return output, [data for operation, data in calls if operation == "verify_names"]


def test_a_name_the_check_reads_as_a_business_rule_becomes_an_open_clarification_gap() -> None:
    output, checks = _checked(_kinds(**{"Harbour-12 discount clause": "business_rule"}))
    assert [t.name for t in output.technology_needs] == ["PostgreSQL"]
    assert [i.name for i in output.integrations] == ["Twilio"]
    gap = next(g for g in output.gaps if "Harbour-12" in g.description)
    assert gap.category is GapCategory.TECHNOLOGY and gap.kind is GapKind.UNCLEAR
    assert gap.status is GapStatus.OPEN and gap.source_refs[0].chunk_id == CHUNK
    assert "a business rule" in gap.description and "database layer" in gap.description
    assert len(checks) == 3  # one call per name: a batched check showed a position bias
    (item,) = checks[0]
    assert item.label == "candidate_name"
    assert item.content == f"name: Harbour-12 discount clause\nexcerpt: {_NAMED}"


@pytest.mark.parametrize("kind", ["business_data", "person_or_role"])
def test_an_integration_read_as_own_data_or_a_role_becomes_an_integrations_gap(kind: str) -> None:
    output, _ = _checked(_kinds(Twilio=kind))
    assert output.integrations == ()
    assert [t.name for t in output.technology_needs] == ["Harbour-12 discount clause", "PostgreSQL"]
    assert any(g.category is GapCategory.INTEGRATIONS and "Twilio" in g.description for g in output.gaps)


def _fixed(answer: ModelAnswer) -> Any:
    return lambda _data: answer


@pytest.mark.parametrize(
    "check",
    [
        _kinds(),  # software
        _fixed(ModelAnswer(text="", parsed={"kind": "external_system"}, valid=True)),
        _fixed(ModelAnswer(text="", parsed={"kind": "other"}, valid=True)),  # unsure: kept
        _fixed(ModelAnswer(text="", parsed=None, valid=False)),  # invalid answer
        _fixed(ModelAnswer(text="", parsed={"kind": "a rule"}, valid=True)),  # not a check answer
    ],
    ids=["software", "external-system", "other", "invalid", "wrong-shape"],
)
def test_the_name_check_fails_closed_and_keeps_every_record(check: Any) -> None:
    output, _ = _checked(check)
    assert [t.name for t in output.technology_needs] == ["Harbour-12 discount clause", "PostgreSQL"]
    assert [i.name for i in output.integrations] == ["Twilio"]
    assert not any("Does the solution need it?" in g.description for g in output.gaps)


def test_at_most_four_names_are_checked_and_the_rest_are_kept_unchecked() -> None:
    """The cap keeps every attempt inside the analyst's model-call budget; unchecked names stay needs."""
    names = [f"Rule-{n} clause" for n in range(1, 7)]
    source = " ".join(f"The {name} applies." for name in names)
    draft = {
        **_draft(quote=None),
        "technology_needs": [{"layer": "backend", "name": name, "evidence": 1} for name in names],
    }
    output, checks = _checked(_kinds(**dict.fromkeys(names, "business_rule")), draft, source)
    assert len(checks) == MAX_NAME_CHECKS == 4
    assert [t.name for t in output.technology_needs] == names[4:]
    assert sum("Does the solution need it?" in g.description for g in output.gaps) == 4


def test_the_analyst_budget_fits_every_attempt_with_its_name_checks() -> None:
    from devteam_harness.budgets import load_budgets  # noqa: PLC0415
    from tests.fixtures.harness import REPO_CONFIG  # noqa: PLC0415

    budgets = load_budgets(REPO_CONFIG)
    attempts = 1 + budgets.retries.invalid_output
    assert budgets.profiles["brd_analyst"].max_model_calls >= attempts * (1 + MAX_NAME_CHECKS)


def test_the_name_check_is_not_called_without_candidates() -> None:
    calls: list[tuple[str, Any]] = []
    ctx = _context(_draft(), calls=calls)
    Behaviour().run(ctx, ctx.input)
    assert [operation for operation, _ in calls] == ["analyse_section"]


def test_the_name_check_has_its_own_pinned_prompt_and_contract() -> None:
    op = next(o for o in SPEC.operations if o.operation_id == "brd_analyst.verify_names")
    assert op.output_schema == "NameKindDraft"
    assert SPEC.prompt_for(op) == ("brd_analyst.verify", 2)
    assert SPEC.prompt_pins() == {"brd_analyst.system": SPEC.prompt_version, "brd_analyst.verify": 2}
    assert {"business_rule", "business_data", "person_or_role"} == NOT_TECHNOLOGY_KINDS


def test_the_verify_dataset_is_exactly_what_the_analyst_sends() -> None:
    """The KI-066 evaluation measures the production material: rebuild each case with ``_check_material``."""
    root = find_repo_root() / "evals"
    assert len(CASES) == 40
    for case_id, name, excerpt, is_technology in CASES:
        case = json.loads(
            (root / "datasets" / "brd_analyst" / "verify" / f"{case_id}.json").read_text("utf-8")
        )
        expected = json.loads(
            (root / "expected" / "brd_analyst" / "verify" / f"{case_id}.json").read_text("utf-8")
        )
        assert case["data"] == _check_material(name, excerpt)
        assert case["operation_id"] == "brd_analyst.verify_names" and case["data_label"] == "candidate_name"
        assert expected == {"is_technology": is_technology}
    assert "quillfeather" not in " ".join(name.lower() for _, name, _, _ in CASES)  # never the E2E-2 canary
