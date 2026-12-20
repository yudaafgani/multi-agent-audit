from fastapi.testclient import TestClient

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
