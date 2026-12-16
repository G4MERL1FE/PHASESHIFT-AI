from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np
import soundfile as sf

os.environ.setdefault("PHASESHIFT_AI_TOKEN", "test-token")
os.environ.setdefault("PHASESHIFT_LIBRARY_ROOT", str(Path.cwd() / "test-library"))
Path(os.environ["PHASESHIFT_LIBRARY_ROOT"]).mkdir(exist_ok=True)

from fastapi.testclient import TestClient

from phaseshift_ai.api import app, jobs
from phaseshift_ai.analysis import AnalysisError, _allowed_audio_path

client = TestClient(app)
AUTH = {"Authorization": "Bearer test-token"}


def test_health_requires_session_token():
    assert client.get("/api/v1/health").status_code == 401
    response = client.get("/api/v1/health", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["api_version"] == "v1"


def test_capabilities_report_real_cpu_analysis():
    response = client.get("/api/v1/capabilities", headers=AUTH)
    assert response.status_code == 200
    assert response.json()["capabilities"]["track_analysis"] is True
    assert response.json()["capabilities"]["stem_separation"] is False


def test_analysis_path_is_confined_to_library(tmp_path, monkeypatch):
    root = tmp_path / "library"
    root.mkdir()
    monkeypatch.setenv("PHASESHIFT_LIBRARY_ROOT", str(root))
    inside = root / "inside.wav"
    inside.touch()
    assert _allowed_audio_path(str(inside)) == inside.resolve()
    outside = tmp_path / "outside.wav"
    outside.touch()
    try:
        _allowed_audio_path(str(outside))
        assert False, "outside path should be rejected"
    except AnalysisError:
        pass


def test_unknown_capability_fails_explicitly():
    response = client.post("/api/v1/stems/separate", headers=AUTH, json={"track_id": "track-a"})
    job_id = response.json()["job_id"]
    result = None
    for _ in range(50):
        result = client.get(f"/api/v1/jobs/{job_id}", headers=AUTH)
        if result.json()["status"] == "failed":
            break
        time.sleep(0.01)
    assert result.json()["status"] == "failed"


def test_cpu_analysis_on_generated_audio(tmp_path, monkeypatch):
    root = tmp_path / "library"
    root.mkdir()
    monkeypatch.setenv("PHASESHIFT_LIBRARY_ROOT", str(root))
    sr = 22050
    t = np.arange(sr * 12) / sr
    # A synthetic 120 BPM pulse with a stable A tone; deterministic smoke test.
    y = 0.18 * np.sin(2 * np.pi * 440 * t)
    for beat in np.arange(0.2, 12, 0.5):
        start = int(beat * sr)
        length = min(int(0.06 * sr), len(y) - start)
        y[start:start + length] += 0.35 * np.hanning(length)
    audio = root / "synthetic.wav"
    sf.write(audio, y, sr)
    from phaseshift_ai.analysis import analyse_track
    import asyncio
    result = asyncio.run(analyse_track({"audio_path": str(audio)}))
    assert result["duration_seconds"] > 11
    assert result["bpm"] is not None
    assert result["key"] in {"A", "C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A♯"}
