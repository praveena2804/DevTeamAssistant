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
