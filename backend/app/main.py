from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import settings
from app.models.schemas import (
    CreateJobRequest,
    CreateJobResponse,
    HealthResponse,
    JobResponse,
)
from app.services.job_manager import job_manager
from app.services.wan_runner import preflight_checks

app = FastAPI(title="WAN Video Generation API", version="0.1.0")
SUPPORTED_SIZES = {
    "720*1280",
    "1280*720",
    "480*832",
    "832*480",
    "704*1280",
    "1280*704",
    "1024*704",
    "704*1024",
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _to_job_response(job_id: str) -> JobResponse:
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    video_url = f"/api/videos/{job.output_file}" if job.output_file else None
    return JobResponse(
        job_id=job.job_id,
        status=job.status,  # type: ignore[arg-type]
        prompt=job.prompt,
        size=job.size,
        gpu_ids=job.gpu_ids,
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
        error=job.error,
        output_file=job.output_file,
        video_url=video_url,
        log=job_manager.read_log_tail(job.job_id),
        command=job.command,
    )


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    checks = preflight_checks()
    degraded = any(v != "ok" for v in checks.values())
    return HealthResponse(
        status="degraded" if degraded else "ok",
        detail="WAN runtime checks",
        checks=checks,
    )


@app.post("/api/jobs", response_model=CreateJobResponse)
def create_job(request: CreateJobRequest) -> CreateJobResponse:
    checks = preflight_checks()
    if any(v != "ok" for v in checks.values()):
        raise HTTPException(status_code=503, detail={"message": "preflight failed", "checks": checks})

    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=422, detail="Prompt cannot be empty")

    gpu_ids = request.gpu_ids
    if gpu_ids is not None:
        normalized = sorted(set(gpu_ids))
        if not normalized:
            gpu_ids = None
        elif any(gpu_id < 0 or gpu_id > 7 for gpu_id in normalized):
            raise HTTPException(status_code=422, detail="gpu_ids must be in range [0, 7]")
        else:
            gpu_ids = normalized

    size = request.size or settings.wan_size
    if size not in SUPPORTED_SIZES:
        raise HTTPException(status_code=422, detail=f"Unsupported size: {size}")
    job = job_manager.create_job(prompt=prompt, size=size, gpu_ids=gpu_ids)
    return CreateJobResponse(job_id=job.job_id, status="queued")


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    return _to_job_response(job_id)


@app.get("/api/videos/{filename}")
def get_video(filename: str) -> FileResponse:
    if "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = settings.outputs_dir / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path=str(path), media_type="video/mp4", filename=filename)
