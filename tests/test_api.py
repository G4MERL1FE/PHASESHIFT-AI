from __future__ import annotations

import os
import time

os.environ.setdefault("PHASESHIFT_AI_TOKEN", "test-token")

from fastapi.testclient import TestClient

from phaseshift_ai.api import app

client = TestClient(app)
AUTH = {"Authorization": "Bearer test-token"}


def test_health_requires_session_token():
    assert client.get("/api/v1/health").status_code == 401
    response = client.get("/api/v1/health", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["api_version"] == "v1"


def test_capabilities_are_honest_about_unimplemented_features():
    response = client.get("/api/v1/capabilities", headers=AUTH)
    assert response.status_code == 200
    capabilities = response.json()["capabilities"]
    assert capabilities == {
        "track_analysis": False,
        "stem_separation": False,
        "transition_planning": False,
        "set_generation": False,
    }


def test_unknown_job_handler_fails_explicitly():
    response = client.post("/api/v1/tracks/analyse", headers=AUTH, json={"track_id": "track-a"})
    assert response.status_code == 200
    job_id = response.json()["job_id"]
    result = None
    for _ in range(50):
        result = client.get(f"/api/v1/jobs/{job_id}", headers=AUTH)
        assert result.status_code == 200
        if result.json()["status"] == "failed":
            break
        time.sleep(0.01)
    assert result is not None
    assert result.json()["status"] == "failed"
    assert "not configured" in result.json()["message"]
