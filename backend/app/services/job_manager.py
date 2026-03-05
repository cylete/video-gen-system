from __future__ import annotations

import json
import threading
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from queue import Empty, Queue
from typing import Any
from uuid import uuid4

from app.config import settings
from app.services.wan_runner import run_wan


def _now() -> datetime:
    return datetime.now(tz=UTC)


def _dt_to_str(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _str_to_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


@dataclass
class Job:
    job_id: str
    status: str
    prompt: str
    size: str
    created_at: datetime
    gpu_ids: list[int] | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None
    output_file: str | None = None
    command: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["created_at"] = _dt_to_str(self.created_at)
        data["started_at"] = _dt_to_str(self.started_at)
        data["finished_at"] = _dt_to_str(self.finished_at)
        return data

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Job":
        return cls(
            job_id=payload["job_id"],
            status=payload["status"],
            prompt=payload["prompt"],
            size=payload["size"],
            gpu_ids=payload.get("gpu_ids"),
            created_at=_str_to_dt(payload["created_at"]) or _now(),
            started_at=_str_to_dt(payload.get("started_at")),
            finished_at=_str_to_dt(payload.get("finished_at")),
            error=payload.get("error"),
            output_file=payload.get("output_file"),
            command=payload.get("command"),
        )


class JobManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._queue: Queue[str] = Queue()
        self._jobs: dict[str, Job] = {}
        self._load_existing_jobs()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True, name="wan-job-worker")
        self._worker.start()

    def _job_json_path(self, job_id: str) -> Path:
        return settings.jobs_dir / f"{job_id}.json"

    def _job_log_path(self, job_id: str) -> Path:
        return settings.jobs_dir / f"{job_id}.log"

    def _output_path(self, job_id: str) -> Path:
        return settings.outputs_dir / f"{job_id}.mp4"

    def _save_job(self, job: Job) -> None:
        path = self._job_json_path(job.job_id)
        path.write_text(json.dumps(job.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_existing_jobs(self) -> None:
        for path in settings.jobs_dir.glob("*.json"):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                job = Job.from_dict(payload)
                self._jobs[job.job_id] = job
            except Exception:
                continue

    def create_job(self, prompt: str, size: str, gpu_ids: list[int] | None = None) -> Job:
        job = Job(
            job_id=uuid4().hex,
            status="queued",
            prompt=prompt,
            size=size,
            gpu_ids=gpu_ids,
            created_at=_now(),
        )
        with self._lock:
            self._jobs[job.job_id] = job
            self._save_job(job)
            self._queue.put(job.job_id)
        return deepcopy(job)

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            return deepcopy(job)

    def read_log_tail(self, job_id: str, max_chars: int = 4000) -> str:
        path = self._job_log_path(job_id)
        if not path.exists():
            return ""
        text = path.read_text(encoding="utf-8", errors="ignore")
        if len(text) <= max_chars:
            return text
        return text[-max_chars:]

    def _worker_loop(self) -> None:
        while True:
            try:
                job_id = self._queue.get(timeout=1.0)
            except Empty:
                continue
            self._run_job(job_id)
            self._queue.task_done()

    def _run_job(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            job.status = "running"
            job.started_at = _now()
            self._save_job(job)

        output_path = self._output_path(job_id)
        log_path = self._job_log_path(job_id)
        try:
            result = run_wan(
                prompt=job.prompt,
                size=job.size,
                output_path=output_path,
                log_path=log_path,
                gpu_ids=job.gpu_ids,
            )
            with self._lock:
                job.status = "succeeded"
                job.finished_at = _now()
                job.output_file = result.output_path.name
                job.command = result.command
                self._save_job(job)
        except Exception as exc:
            with self._lock:
                job.status = "failed"
                job.finished_at = _now()
                job.error = str(exc)
                self._save_job(job)


job_manager = JobManager()
