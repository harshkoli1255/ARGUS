"""Tests for FastAPI endpoints and GeminiModelProvider abstraction."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from argus.api.main import create_app
from argus.core.config import Settings
from argus.providers.gemini_provider import GeminiModelProvider
from argus.providers.model_base import ModelProviderUnavailableError

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample_projects" / "project_apex"


class _DummySchema(BaseModel):
    tag: str
    ok: bool


def test_api_health_readiness_and_context(tmp_path: Path) -> None:
    settings = Settings(
        ARGUS_DATABASE_URL=f"sqlite:///{tmp_path / 'api_test.db'}",
        ARGUS_PROJECT_DATA_DIR=FIXTURE_DIR,
        GEMINI_API_KEY="",
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        health_res = client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "ok"

        ready_res = client.get("/ready")
        assert ready_res.status_code == 200
        ready_data = ready_res.json()
        assert ready_data["status"] == "ready"
        assert ready_data["database"]["connected"] is True
        assert ready_data["context_provider"]["projects_loaded"] == 1
        assert ready_data["model_provider"]["configured"] is False

        proj_res = client.get("/api/v1/projects")
        assert proj_res.status_code == 200
        assert proj_res.json()["projects"][0]["project_id"] == "PROJECT-APEX"

        ctx_res = client.get(
            "/api/v1/projects/PROJECT-APEX/context",
            params={"asset_tag": "APEX-CH-401"},
        )
        assert ctx_res.status_code == 200
        assert len(ctx_res.json()["context"]["assets"]) == 1

        missing_res = client.get("/api/v1/projects/UNKNOWN/context")
        assert missing_res.status_code == 404


def test_gemini_provider_unconfigured_reports_honest_status() -> None:
    settings = Settings(GEMINI_API_KEY="")
    provider = GeminiModelProvider(settings)
    status = provider.status()
    assert status.configured is False
    with pytest.raises(ModelProviderUnavailableError):
        provider.generate_structured("hello", _DummySchema)


def test_gemini_provider_tracks_tokens_and_latency_when_mocked() -> None:
    settings = Settings(GEMINI_API_KEY="synthetic-test-key", ARGUS_GEMINI_MODEL="gemini-2.5-flash")
    provider = GeminiModelProvider(settings)

    class _FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(
                text='{"tag": "APEX-CH-401", "ok": true}',
                usage_metadata=SimpleNamespace(prompt_token_count=120, candidates_token_count=30),
            )

    provider._client = SimpleNamespace(models=_FakeModels())  # type: ignore[assignment]
    parsed, meta = provider.generate_structured("Extract tag", _DummySchema)
    assert parsed.tag == "APEX-CH-401"
    assert parsed.ok is True
    assert meta.model_name == "gemini-2.5-flash"
    assert meta.input_tokens == 120
    assert meta.output_tokens == 30
    assert meta.estimated_cost_usd > 0
    assert meta.latency_ms is not None
