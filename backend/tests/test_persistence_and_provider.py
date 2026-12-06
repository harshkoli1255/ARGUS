"""Tests for SQLite persistence and LocalProjectContextProvider."""

from pathlib import Path

import pytest

from argus.core.database import check_db_ready, create_db_engine, init_db, make_session_factory
from argus.providers.base import ProjectNotFoundError
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import InspectionRepository, ProjectRepository
from argus.schemas.inspection import AuditEvent, InspectionStatus

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample_projects" / "project_apex"


def test_local_provider_loads_and_filters_project_apex() -> None:
    provider = LocalProjectContextProvider(FIXTURE_DIR)
    projects = provider.list_projects()
    assert len(projects) == 1
    assert projects[0].project_id == "PROJECT-APEX"
    assert projects[0].is_synthetic is True

    filtered = provider.get_project_context("PROJECT-APEX", asset_tag="APEX-CH-401")
    assert len(filtered.assets) == 1
    assert filtered.assets[0].tag_number == "APEX-CH-401"
    assert len(filtered.specifications) == 1
    assert filtered.specifications[0].spec_id == "SPEC-CH-REV-B"


def test_local_provider_raises_on_unknown_project() -> None:
    provider = LocalProjectContextProvider(FIXTURE_DIR)
    with pytest.raises(ProjectNotFoundError):
        provider.get_project_context("NON-EXISTENT")


def test_sqlite_persistence_and_audit_trail(tmp_path: Path) -> None:
    db_path = tmp_path / "test_argus.db"
    engine = create_db_engine(f"sqlite:///{db_path}")
    init_db(engine)
    assert check_db_ready(engine) is True

    session_factory = make_session_factory(engine)
    provider = LocalProjectContextProvider(FIXTURE_DIR)
    project = provider.list_projects()[0]

    with session_factory() as session:
        proj_repo = ProjectRepository(session)
        proj_repo.upsert(project)
        assert len(proj_repo.list_all()) == 1

        insp_repo = InspectionRepository(session)
        insp_repo.create_inspection(
            inspection_id="INSP-TEST-1",
            project_id=project.project_id,
            status=InspectionStatus.NEEDS_MORE_EVIDENCE.value,
            asset_tag_hint="APEX-CH-401",
            location_marker="QR-APEX-F4-PRB",
        )
        insp_repo.append_audit_event(
            AuditEvent(
                event_id="EVT-1",
                inspection_id="INSP-TEST-1",
                actor="argus-test",
                event_type="STATE_TRANSITION",
                from_status=None,
                to_status=InspectionStatus.NEEDS_MORE_EVIDENCE,
                details={"reason": "Missing nameplate photo"},
            )
        )
        row = insp_repo.get_inspection("INSP-TEST-1")
        assert row is not None
        assert row.status == "NEEDS_MORE_EVIDENCE"
        events = insp_repo.list_audit_events("INSP-TEST-1")
        assert len(events) == 1
        assert events[0].to_status == "NEEDS_MORE_EVIDENCE"

    engine.dispose()
