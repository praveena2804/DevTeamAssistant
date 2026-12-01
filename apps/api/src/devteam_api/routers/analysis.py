"""Read-only BRD Analyst records and report (Part H, D-25)."""

from __future__ import annotations

import hashlib
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.responses import Response
from pydantic import ValidationError

from devteam_api.deps import DbSession, ProjectUser, api_error, limit_rate
from devteam_api.routers.runs import RUN_PATH, load_run
from devteam_api.schemas import ERROR_RESPONSES, ErrorResponse
from devteam_core.contracts.agents import BrdAnalystOutput
from devteam_services.analysis.render import render_analysis
from devteam_state.models import BrdAnalysisRow
from devteam_state.repositories import analysis as analysis_repo

router = APIRouter(
    prefix="/api", tags=["analysis"], dependencies=[Depends(limit_rate)], responses=ERROR_RESPONSES
)
_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "No BRD analysis for this run"}
}


def _stored(db: DbSession, project_id: str, run_id: str) -> tuple[BrdAnalysisRow, BrdAnalystOutput]:
    load_run(db, project_id, run_id)
    row = analysis_repo.latest_for_run(db, project_id, run_id)
    if row is None:
        raise api_error(status.HTTP_404_NOT_FOUND, "analysis.not_found", "No BRD analysis is available yet.")
    try:
        output = analysis_repo.load_output(row)
    except (ValueError, ValidationError):
        raise api_error(
            status.HTTP_409_CONFLICT,
            "analysis.invalid",
            "The stored analysis failed validation.",
        ) from None
    return row, output


@router.get(
    f"{RUN_PATH}/analysis",
    response_model=BrdAnalystOutput,
    name="run.analysis",
    responses=_NOT_FOUND,
)
def read_analysis(project_id: str, run_id: str, db: DbSession, _principal: ProjectUser) -> BrdAnalystOutput:
    _, output = _stored(db, project_id, run_id)
    return output


@router.get(
    f"{RUN_PATH}/analysis/report.md",
    name="run.analysis_report",
    response_class=Response,
    responses={**_NOT_FOUND, 200: {"content": {"text/markdown": {}}, "description": "BRD_ANALYSIS.md"}},
)
def download_analysis(project_id: str, run_id: str, db: DbSession, _: ProjectUser) -> Response:
    row, output = _stored(db, project_id, run_id)
    content = render_analysis(output)
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    if digest != row.report_checksum:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "analysis.checksum_mismatch",
            "The report no longer matches its stored analysis records.",
        )
    return Response(
        content=content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="BRD_ANALYSIS.md"'},
    )
