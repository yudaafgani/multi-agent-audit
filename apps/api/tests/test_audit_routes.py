from fastapi.testclient import TestClient

from api.routers.api.v1.schemas import RunCreate, RunResponse
from conftest import build_app


def test_audit_routes_are_registered() -> None:
    paths = build_app().openapi()["paths"]

    assert "/api/v1/runs" in paths
    assert "/api/v1/runs/{run_id}" in paths
    assert "/api/v1/runs/{run_id}/review" in paths
    assert "/api/v1/memories" in paths
    assert "/api/v1/memories/{memory_id}/review" in paths
    assert "/api/v1/skills" in paths
    assert "/api/v1/skills/{skill_id}/review" in paths


def test_audit_routes_require_a_caller() -> None:
    client = TestClient(build_app())

    assert client.get("/api/v1/runs").status_code == 401
    assert client.get("/api/v1/memories").status_code == 401
    assert client.get("/api/v1/skills").status_code == 401


def test_run_create_accepts_custom_credential() -> None:
    payload = RunCreate(
        template="general",
        content="test",
        credential={
            "provider": "openai_compatible",
            "api_key": "secret",
            "base_url": "https://api.openai.com/v1",
        },
    )

    assert payload.credential is not None
    assert payload.credential.provider == "openai_compatible"


def test_run_response_does_not_expose_api_key() -> None:
    assert "api_key" not in RunResponse.model_fields
    assert "credential" not in RunResponse.model_fields
