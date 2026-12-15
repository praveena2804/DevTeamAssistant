"""Project-scoped persistence for Part H's source-grounded BRD analysis."""

from __future__ import annotations

import hashlib
import json

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from devteam_core.clock import Clock, system_clock
from devteam_core.contracts.agents import BrdAnalystOutput
from devteam_state.models import BrdAnalysisRow


def checksum(payload: dict[str, object]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def save(
    session: Session,
    *,
    analysis_id: str,
    project_id: str,
    run_id: str,
    output: BrdAnalystOutput,
    source_chunk_ids: tuple[str, ...],
    report_path: str,
    report_checksum: str,
    clock: Clock = system_clock,
) -> BrdAnalysisRow:
    if (output.project_id, output.run_id) != (project_id, run_id):
        raise ValueError("analysis output belongs to another project or run")
    payload = output.model_dump(mode="json")
    try:  # an output built with ``model_copy`` was never validated: what is stored must load again (KI-063)
        BrdAnalystOutput.model_validate(payload)
    except ValidationError as exc:
        raise ValueError("the analysis is not a valid BrdAnalystOutput; it is never stored") from exc
    digest = checksum(payload)
    existing = session.get(BrdAnalysisRow, analysis_id)
    if existing is not None:
        if existing.project_id != project_id or existing.run_id != run_id:
            raise ValueError("analysis belongs to another project or run")
        if existing.payload_checksum != digest or existing.report_checksum != report_checksum:
            raise ValueError("an append-only analysis ID cannot be reused for different content")
        return existing
    row = BrdAnalysisRow(
        id=analysis_id,
        project_id=project_id,
        run_id=run_id,
        payload=payload,
        source_chunk_ids=list(source_chunk_ids),
        report_path=report_path,
        report_checksum=report_checksum,
        payload_checksum=digest,
        created_at=clock.now(),
    )
    session.add(row)
    session.flush()
    return row


def get(session: Session, project_id: str, analysis_id: str) -> BrdAnalysisRow | None:
    row = session.get(BrdAnalysisRow, analysis_id)
    return row if row is not None and row.project_id == project_id else None


def latest_for_run(session: Session, project_id: str, run_id: str) -> BrdAnalysisRow | None:
    return session.scalars(
        select(BrdAnalysisRow)
        .where(BrdAnalysisRow.project_id == project_id, BrdAnalysisRow.run_id == run_id)
        .order_by(BrdAnalysisRow.created_at.desc(), BrdAnalysisRow.id.desc())
        .limit(1)
    ).first()


def load_output(row: BrdAnalysisRow) -> BrdAnalystOutput:
    if checksum(dict(row.payload)) != row.payload_checksum:
        raise ValueError("stored BRD analysis checksum does not match its content")
    return BrdAnalystOutput.model_validate(row.payload)
