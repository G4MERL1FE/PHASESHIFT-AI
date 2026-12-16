from __future__ import annotations

import hmac
import os
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse

from . import __version__
from .contracts import CapabilitySet, ExecutionInfo, HealthResponse, JobCreateResponse, JobRecord
from .jobs import JobManager\nfrom .analysis import analyse_track

API_PREFIX = "/api/v1"
TOKEN = os.environ.get("PHASESHIFT_AI_TOKEN", "")
jobs = JobManager()\njobs.register("track_analysis", analyse_track)
app = FastAPI(title="PHASESHIFT-AI", version=__version__, docs_url=None, redoc_url=None)


async def authenticate(authorization: str | None = Header(default=None)) -> None:
    if not TOKEN:
        raise HTTPException(status_code=503, detail="Service authentication is not configured.")
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not supplied or not hmac.compare_digest(supplied, TOKEN):
        raise HTTPException(status_code=401, detail="A valid PHASESHIFT session token is required.")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"ok": False, "error": exc.detail})


@app.get(f"{API_PREFIX}/health", response_model=HealthResponse)
async def health(_: None = Depends(authenticate)):
    return HealthResponse(service_version=__version__)


@app.get(f"{API_PREFIX}/capabilities", dependencies=[Depends(authenticate)])
async def capabilities() -> dict[str, Any]:
    # Report only functionality actually registered in this service build.
    return {
        "api_version": "v1",
        "service_version": __version__,
        "status": "ready",
        "capabilities": CapabilitySet(track_analysis=True).model_dump(),
        "execution": ExecutionInfo().model_dump(),
    }


@app.get(f"{API_PREFIX}/models", dependencies=[Depends(authenticate)])
async def list_models() -> dict[str, Any]:
    return {"ok": True, "models": []}


@app.post(f"{API_PREFIX}/tracks/analyse", response_model=JobCreateResponse, dependencies=[Depends(authenticate)])
async def analyse_track(payload: dict[str, Any]):
    record = await jobs.submit("track_analysis", payload)
    return JobCreateResponse(job_id=record.job_id, status=record.status)


@app.post(f"{API_PREFIX}/stems/separate", response_model=JobCreateResponse, dependencies=[Depends(authenticate)])
async def separate_stems(payload: dict[str, Any]):
    record = await jobs.submit("stem_separation", payload)
    return JobCreateResponse(job_id=record.job_id, status=record.status)


@app.post(f"{API_PREFIX}/transitions/suggest", response_model=JobCreateResponse, dependencies=[Depends(authenticate)])
async def suggest_transition(payload: dict[str, Any]):
    record = await jobs.submit("transition_planning", payload)
    return JobCreateResponse(job_id=record.job_id, status=record.status)


@app.post(f"{API_PREFIX}/sets/build", response_model=JobCreateResponse, dependencies=[Depends(authenticate)])
async def build_set(payload: dict[str, Any]):
    record = await jobs.submit("set_generation", payload)
    return JobCreateResponse(job_id=record.job_id, status=record.status)


@app.get(f"{API_PREFIX}/jobs/{{job_id}}", dependencies=[Depends(authenticate)])
async def get_job(job_id: str):
    record = jobs.get(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return record.model_dump()


@app.post(f"{API_PREFIX}/jobs/{{job_id}}/cancel", dependencies=[Depends(authenticate)])
async def cancel_job(job_id: str):
    if jobs.get(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    cancelled = await jobs.cancel(job_id)
    return {"ok": True, "cancelled": cancelled}


@app.get(f"{API_PREFIX}/tracks/{{track_id}}", dependencies=[Depends(authenticate)])
async def get_track_analysis(track_id: str):
    raise HTTPException(status_code=404, detail=f"No analysis stored for track {track_id}.")
