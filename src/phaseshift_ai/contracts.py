from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class CapabilitySet(BaseModel):
    track_analysis: bool = False
    stem_separation: bool = False
    transition_planning: bool = False
    set_generation: bool = False


class ExecutionInfo(BaseModel):
    selected_provider: Literal["cpu", "amd", "nvidia", "intel"] = "cpu"
    available_providers: list[str] = Field(default_factory=lambda: ["cpu"])
    gpu_smoke_test_passed: bool = False


class HealthResponse(BaseModel):
    ok: bool = True
    api_version: str = "v1"
    service_version: str
    status: Literal["ready", "degraded"] = "ready"


class JobCreateResponse(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed", "cancelled"]


class JobRecord(BaseModel):
    job_id: str
    task: str
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    progress: float = 0
    message: str = ""
    result: dict[str, Any] | None = None
    error: str | None = None
