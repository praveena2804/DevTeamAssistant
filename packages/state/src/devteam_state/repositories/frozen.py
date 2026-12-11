"""Frozen artifacts (Part J, HC-06): records of files no agent may change any more."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from devteam_core.clock import Clock, system_clock
from devteam_core.errors import DevTeamError
from devteam_core.ids import new_id
from devteam_state.models import FrozenArtifactRow


class FrozenRecordError(DevTeamError):
    code = "frozen.duplicate"


def freeze(
    session: Session,
    *,
    project_id: str,
    run_id: str,
    spec_version_id: str,
    kind: str,
    path: str,
    sha256: str,
    frozen_by: str,
    clock: Clock = system_clock,
) -> FrozenArtifactRow:
    row = FrozenArtifactRow(
        id=new_id("frz", clock), project_id=project_id, run_id=run_id, spec_version_id=spec_version_id,
        kind=kind, path=path, sha256=sha256, frozen_by=frozen_by, created_at=clock.now(),
    )  # fmt: skip
    try:
        with session.begin_nested():
            session.add(row)
            session.flush()
    except IntegrityError as exc:
        raise FrozenRecordError(f"'{path}' is already frozen for this run") from exc
    return row


def for_run(session: Session, project_id: str, run_id: str) -> list[FrozenArtifactRow]:
    return list(
        session.scalars(
            select(FrozenArtifactRow)
            .where(FrozenArtifactRow.project_id == project_id, FrozenArtifactRow.run_id == run_id)
            .order_by(FrozenArtifactRow.created_at)
        )
    )


def frozen_paths(session: Session, project_id: str) -> frozenset[str]:
    """Every frozen path of the project: agents of any run may not write them (fail closed)."""
    return frozenset(
        session.scalars(select(FrozenArtifactRow.path).where(FrozenArtifactRow.project_id == project_id))
    )
