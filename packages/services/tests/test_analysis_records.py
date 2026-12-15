from devteam_core.contracts.agents import BrdAnalystOutput
from devteam_core.contracts.base import Provenance
from devteam_core.contracts.records import Role
from devteam_core.ids import new_id
from devteam_services.analysis.reduce import reduce_analyses
from devteam_services.analysis.render import analysis_checksum, render_analysis
from tests.fixtures.contract_samples import PROJECT, RUN, analyst_output


def test_reducer_assigns_repeatable_version_local_requirement_keys() -> None:
    project_id, run_id = PROJECT, RUN
    base = analyst_output()
    mapped = base.model_copy(
        update={
            "roles": (
                Role(
                    role_id=new_id("rol"),
                    project_id=project_id,
                    name="Librarian",
                    provenance=Provenance.BRD_FACT,
                    source_refs=base.requirements[0].source_refs,
                ),
            )
        }
    )
    first = reduce_analyses(project_id, run_id, (mapped, mapped))
    second = reduce_analyses(project_id, run_id, (mapped, mapped))
    assert [item.requirement_id for item in first.requirements] == ["FR-001"]
    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert len(first.requirements[0].source_refs) == len(mapped.requirements[0].source_refs)
    other_version = reduce_analyses(project_id, new_id("run"), (mapped,))
    assert first.roles[0].role_id != other_version.roles[0].role_id


def test_report_is_deterministic_and_contains_source_refs() -> None:
    output = analyst_output()
    first = render_analysis(output)
    second = render_analysis(output)
    assert first == second
    assert analysis_checksum(first) == analysis_checksum(second)
    assert output.requirements[0].source_refs[0].chunk_id in first


def _every_named_family(base: BrdAnalystOutput) -> BrdAnalystOutput:
    from devteam_core.contracts.records import (  # noqa: PLC0415
        Constraint,
        ConstraintCategory,
        Criticality,
        EntityDefinition,
        Gap,
        GapCategory,
        GapKind,
        Integration,
        TechnologyLayer,
        TechnologyNeed,
        Workflow,
    )

    refs = base.requirements[0].source_refs
    fact = {"project_id": PROJECT, "provenance": Provenance.BRD_FACT, "source_refs": refs}
    return BrdAnalystOutput.model_validate(
        {
            **base.model_dump(),
            "entities": (EntityDefinition(entity_id=new_id("ent"), name="Book", **fact),),
            "workflows": (
                Workflow(
                    workflow_id=new_id("wfl"), name="Lend", description="Lend a book", steps=("Scan",), **fact
                ),
            ),
            "integrations": (
                Integration(integration_id=new_id("itg"), name="Email", description="Send reminders", **fact),
            ),
            "technology_needs": (
                TechnologyNeed(
                    tech_id=new_id("tec"), layer=TechnologyLayer.FRONTEND, name="web application", **fact
                ),
            ),
            "constraints": (
                Constraint(
                    constraint_id=new_id("con"),
                    category=next(iter(ConstraintCategory)),
                    description="Runs on the library network",
                    **fact,
                ),
            ),
            "gaps": (
                Gap(
                    gap_id=new_id("gap"),
                    project_id=PROJECT,
                    category=GapCategory.LOGIN,
                    kind=next(iter(GapKind)),
                    criticality=Criticality.MINOR,
                    description="Login is unclear",
                    source_refs=refs,
                ),
            ),
        }
    )


def test_the_reduced_analysis_is_always_a_valid_contract() -> None:
    """KI-063 (found on the real model): records are re-keyed with ``model_copy``, which does not validate.
    Integration IDs were given the prefix ``int`` instead of ``itg``; the stored analysis then failed to load
    and blocked the run. Every re-keyed family must survive a round trip through the contract."""
    mapped = _every_named_family(analyst_output())
    reduced = reduce_analyses(PROJECT, RUN, (mapped, mapped))
    assert reduced.integrations[0].integration_id.startswith("itg_")
    again = BrdAnalystOutput.model_validate(reduced.model_dump(mode="json"))
    assert again == reduced
    for family in ("entities", "workflows", "integrations", "technology_needs", "constraints", "gaps"):
        assert len(getattr(reduced, family)) == 1, family


def test_an_analysis_that_is_not_a_valid_contract_is_never_stored() -> None:
    import pytest  # noqa: PLC0415

    from devteam_state.repositories import analysis as analysis_repo  # noqa: PLC0415

    good = reduce_analyses(PROJECT, RUN, (_every_named_family(analyst_output()),))
    bad_integration = good.integrations[0].model_copy(update={"integration_id": "int_" + "0" * 26})
    bad = good.model_copy(update={"integrations": (bad_integration,)})  # model_copy skips validation
    with pytest.raises(ValueError, match="not a valid BrdAnalystOutput"):
        analysis_repo.save(
            None,  # type: ignore[arg-type]  # refused before the session is touched
            analysis_id=new_id("ana"), project_id=PROJECT, run_id=RUN, output=bad, source_chunk_ids=(),
            report_path="generated/docs/BRD_ANALYSIS.md", report_checksum="0" * 64,
        )  # fmt: skip
