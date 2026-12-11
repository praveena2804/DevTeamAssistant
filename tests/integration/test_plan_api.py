"""Part J read-only plan view: ``GET …/plan`` shows the DAG, coverage, fallback and frozen contract.

Records are seeded through the same repositories the orchestrator uses; the API only reads them.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from devteam_agents.head.template_planner import template_plan
from devteam_core.config import Settings
from devteam_core.contracts.statuses import Stage
from devteam_core.contracts.tasks import BUILD_PLAN_ROLES, TaskPlan
from devteam_core.ids import new_id
from devteam_state import create_sqlite_engine, session_factory
from devteam_state.repositories import audit, runs
from devteam_state.repositories import frozen as frozen_repo
from devteam_state.repositories import orchestration as orch
from devteam_state.repositories import spec_versions as specs
from tests.conftest import bearer, create_project

SCOPE = ("FR-001", "FR-002")
CONTRACT = "generated/contracts/openapi.json"


def _seed(client: TestClient, settings: Settings, *, fallback: bool) -> tuple[str, str]:
    project_id = create_project(client, new_id("nam"))
    engine = create_sqlite_engine(settings.state_db_path)
    try:
        with session_factory(engine).begin() as session:
            run = runs.create_run(session, project_id=project_id, run_kind="initial", stage=Stage.BUILD)
            run_id = run.id
            spec = specs.create_draft(
                session,
                project_id=project_id,
                run_id=run_id,
                payload={"in_scope": list(SCOPE), "excluded": []},
            )
            tasks = template_plan(
                project_id=project_id, run_id=run_id, spec_version_id=spec.id, in_scope_keys=SCOPE,
                write_scopes=dict.fromkeys(BUILD_PLAN_ROLES, ("generated/",)),
            )  # fmt: skip
            plan = TaskPlan(
                plan_id=new_id("pln"),
                project_id=project_id,
                run_id=run_id,
                spec_version_id=spec.id,
                tasks=tasks,
            )
            orch.add_plan(
                session, plan_id=plan.plan_id, project_id=project_id, run_id=run_id, spec_version_id=spec.id,
                source="template" if fallback else "model", payload=plan.model_dump(mode="json"), report={},
            )  # fmt: skip
            for task in tasks:
                runs.add_task(session, task)
            if fallback:
                audit.append(
                    session, action="plan.template_fallback", outcome="success", project_id=project_id,
                    target_type="plan", target_id=plan.plan_id,
                    details={"run_id": run_id, "reason": "the model plan failed validation: plan.cycle"},
                )  # fmt: skip
                audit.append(
                    session, action="contract.rejected", outcome="denied", project_id=project_id,
                    target_type="run", target_id=run_id,
                    details={"problems": ["stack: 'django' is not in the approved specification"]},
                )  # fmt: skip
            else:
                frozen_repo.freeze(
                    session, project_id=project_id, run_id=run_id, spec_version_id=spec.id,
                    kind="api_contract",
                    path=CONTRACT, sha256="a" * 64, frozen_by="orchestrator",
                )  # fmt: skip
    finally:
        engine.dispose()
    return project_id, run_id


def test_the_plan_view_shows_coverage_and_the_frozen_contract(
    client: TestClient, isolated_settings: Settings
) -> None:
    project_id, run_id = _seed(client, isolated_settings, fallback=False)
    response = client.get(f"/api/projects/{project_id}/runs/{run_id}/plan", headers=bearer(client))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "model" and body["fallback"] is False
    assert body["uncovered"] == [] and set(body["coverage"]) == set(SCOPE)
    assert all(body["coverage"][key] for key in SCOPE)
    assert [f["path"] for f in body["frozen"]] == [CONTRACT]
    ids = {t["task_id"] for t in body["tasks"]}
    assert all(set(t["depends_on"]) <= ids for t in body["tasks"])


def test_the_plan_view_discloses_the_fallback_and_a_rejected_stack_drift(
    client: TestClient, isolated_settings: Settings
) -> None:
    project_id, run_id = _seed(client, isolated_settings, fallback=True)
    body = client.get(f"/api/projects/{project_id}/runs/{run_id}/plan", headers=bearer(client)).json()
    assert body["fallback"] is True and "plan.cycle" in body["fallback_reason"]
    assert body["frozen"] == []
    [event] = body["contract_events"]
    assert event["action"] == "contract.rejected" and "django" in event["details"]["problems"][0]


def test_the_plan_view_is_404_before_a_plan_exists_and_needs_a_session(
    client: TestClient, isolated_settings: Settings
) -> None:
    project_id = create_project(client, new_id("nam"))
    engine = create_sqlite_engine(isolated_settings.state_db_path)
    try:
        with session_factory(engine).begin() as session:
            run_id = runs.create_run(session, project_id=project_id, run_kind="initial", stage=Stage.BUILD).id
    finally:
        engine.dispose()
    path = f"/api/projects/{project_id}/runs/{run_id}/plan"
    response = client.get(path, headers=bearer(client))
    assert response.status_code == 404 and response.json()["detail"]["code"] == "plan.not_found"
    assert client.get(path).status_code == 401
