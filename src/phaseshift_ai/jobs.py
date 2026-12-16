from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

from .contracts import JobRecord

JobHandler = Callable[[dict], Awaitable[dict]]


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._tasks: dict[str, asyncio.Task] = {}
        self._handlers: dict[str, JobHandler] = {}

    def register(self, task_name: str, handler: JobHandler) -> None:
        self._handlers[task_name] = handler

    def get(self, job_id: str) -> JobRecord | None:
        return self._jobs.get(job_id)

    async def submit(self, task_name: str, payload: dict) -> JobRecord:
        job_id = f"job_{uuid4().hex}"
        record = JobRecord(job_id=job_id, task=task_name, status="queued", message="Waiting to start")
        self._jobs[job_id] = record
        task = asyncio.create_task(self._run(job_id, task_name, payload))
        self._tasks[job_id] = task
        return record

    async def _run(self, job_id: str, task_name: str, payload: dict) -> None:
        record = self._jobs[job_id]
        handler = self._handlers.get(task_name)
        if handler is None:
            record.status = "failed"
            record.message = "This capability is not configured in this build."
            record.error = f"No handler registered for task: {task_name}"
            return
        record.status = "running"
        record.progress = 0.05
        record.message = "Starting"
        try:
            result = await handler(payload)
            if record.status != "cancelled":
                record.result = result
                record.progress = 1
                record.status = "completed"
                record.message = "Completed"
        except asyncio.CancelledError:
            record.status = "cancelled"
            record.message = "Cancelled"
            raise
        except Exception as exc:  # noqa: BLE001
            record.status = "failed"
            record.message = "Task failed"
            record.error = str(exc)

    async def cancel(self, job_id: str) -> bool:
        record = self._jobs.get(job_id)
        if not record or record.status in {"completed", "failed", "cancelled"}:
            return False
        record.status = "cancelled"
        task = self._tasks.get(job_id)
        if task and not task.done():
            task.cancel()
        return True
