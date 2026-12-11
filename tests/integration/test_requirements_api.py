"""Part I API: requirements review, the single clarification submission and inline resolution over HTTP.

The run is parked at the clarification gate with a review created by the production Requirements Policy
path (``ensure_review``) from a fixture analysis; the API then records human input only (it never runs the
graph or a model).
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from devteam_core.config import Settings
from devteam_core.contracts.agents import ChecklistStatus
from devteam_core.contracts.records import GapCategory
from devteam_core.contracts.statuses import RunStatus, Stage
from devteam_core.ids import new_id
from devteam_orchestration import requirements as flow
from devteam_state import create_sqlite_engine, session_factory
from devteam_state.models import RunJob
from devteam_state.repositories import runs
from tests.conftest import audit_rows, bearer, create_project
from tests.fixtures.feasibility_engine import fixture

pytestmark = pytest.mark.integration


def _analysis(project_id: str, run_id: str, missing: tuple[GapCategory, ...]) -> dict[str, Any]:
    analysis = fixture("all_supported", project_id, run_id)
    checklist = tuple(
        item.model_copy(update={"status": ChecklistStatus.MISSING_OR_UNCLEAR, "source_refs": ()})
        if item.category in missing
        else item
        for item in analysis.checklist
    )
    return analysis.model_copy(update={"checklist": checklist}).model_dump(mode="json")


def make_run(
    client: TestClient, settings: Settings, missing: tuple[GapCategory, ...] = (GapCategory.RULES,)
) -> tuple[str, str]:
    project_id = create_project(client, new_id("nam"))
    engine = create_sqlite_engine(settings.state_db_path)
    sessions = session_factory(engine)
    try:
        with sessions.begin() as session:
            run = runs.create_run(
                session, project_id=project_id, run_kind="initial", stage=Stage.REQUIREMENTS
            )
            run.status = RunStatus.WAITING_FOR_HUMAN.value
            run.pending_gate = "clarification_form"
            run_id = run.id
        flow.ensure_review(
            sessions, project_id=project_id, run_id=run_id, analysis_task_id=new_id("tsk"),
            analysis=_analysis(project_id, run_id, missing), feasibility_report_id=None,
        )  # fmt: skip
    finally:
        engine.dispose()
    return project_id, run_id


def url(project_id: str, run_id: str, tail: str) -> str:
    return f"/api/projects/{project_id}/runs/{run_id}{tail}"


def _jobs(settings: Settings, run_id: str) -> list[RunJob]:
    engine = create_sqlite_engine(settings.state_db_path)
    try:
        with session_factory(engine)() as session:
            return list(session.scalars(select(RunJob).where(RunJob.run_id == run_id)))
    finally:
        engine.dispose()


def test_review_shows_code_decided_questions_with_reasons(
    client: TestClient, isolated_settings: Settings
) -> None:
    project_id, run_id = make_run(client, isolated_settings, (GapCategory.RULES, GapCategory.LOGIN))
    body = client.get(url(project_id, run_id, "/requirements"), headers=bearer(client)).json()
    assert body["needs_form"] is True and body["submitted"] is False
    assert [q["category"] for q in body["questions"]] == ["rules", "login"]
    assert all(q["reason"] and q["allow_not_needed"] for q in body["questions"])
    assert {i["criticality"] for i in body["items"] if i["category"] in {"rules", "login"}} == {"critical"}
    assert body["spec_version_id"] is None and body["summary"] == {}


def test_one_submission_is_accepted_and_a_second_is_refused_and_audited(
    client: TestClient, isolated_settings: Settings
) -> None:
    project_id, run_id = make_run(client, isolated_settings)
    (question,) = client.get(url(project_id, run_id, "/requirements"), headers=bearer(client)).json()[
        "questions"
    ]
    answer = {"answers": [{"question_id": question["question_id"], "text": "At most five loans per member"}]}
    first = client.post(url(project_id, run_id, "/clarification"), json=answer, headers=bearer(client))
    assert first.status_code == 201, first.text
    submission_id = first.json()["submission_id"]
    jobs = _jobs(isolated_settings, run_id)
    assert [(j.kind, j.payload["submission_id"]) for j in jobs] == [("gate_decision", submission_id)]
    second = client.post(url(project_id, run_id, "/clarification"), json=answer, headers=bearer(client))
    assert second.status_code == 409 and second.json()["detail"]["code"] == "clarification.already_submitted"
    assert len(_jobs(isolated_settings, run_id)) == 1  # nothing queued for the refused attempt
    rows = audit_rows(isolated_settings)
    assert [r.action for r in rows if r.action == "clarification.submitted"] == ["clarification.submitted"]
    refused = [r for r in rows if r.action == "requirements.refused"]
    assert refused and refused[0].outcome == "denied"
    assert refused[0].details["code"] == "clarification.already_submitted"
    body = client.get(url(project_id, run_id, "/requirements"), headers=bearer(client)).json()
    assert body["submitted"] is True


def test_answers_that_do_not_fit_the_question_are_refused(
    client: TestClient, isolated_settings: Settings
) -> None:
    project_id, run_id = make_run(client, isolated_settings, (GapCategory.LOGIN,))
    (question,) = client.get(url(project_id, run_id, "/requirements"), headers=bearer(client)).json()[
        "questions"
    ]
    bad_option = {"answers": [{"question_id": question["question_id"], "selected_options": ["Magic login"]}]}
    response = client.post(url(project_id, run_id, "/clarification"), json=bad_option, headers=bearer(client))
    assert response.status_code == 422 and response.json()["detail"]["code"] == "clarification.bad_answer"
    extra_field = {"answers": [{"question_id": question["question_id"], "approved": True}]}
    response = client.post(
        url(project_id, run_id, "/clarification"), json=extra_field, headers=bearer(client)
    )
    assert response.status_code == 422  # strict body: nothing else can be smuggled in
    assert _jobs(isolated_settings, run_id) == []


def test_resolution_needs_the_approval_gate(client: TestClient, isolated_settings: Settings) -> None:
    project_id, run_id = make_run(client, isolated_settings)
    response = client.post(
        url(project_id, run_id, "/requirements/items/gap:rules/resolution"),
        json={"text": "Five loans"},
        headers=bearer(client),
    )
    assert response.status_code == 409 and response.json()["detail"]["code"] == "gate.not_pending"


def test_another_projects_run_is_not_found(client: TestClient, isolated_settings: Settings) -> None:
    _project_id, run_id = make_run(client, isolated_settings)
    other = create_project(client, "Other")
    assert client.get(url(other, run_id, "/requirements"), headers=bearer(client)).status_code == 404
    response = client.post(url(other, run_id, "/clarification"), json={"answers": []}, headers=bearer(client))
    assert response.status_code == 404
