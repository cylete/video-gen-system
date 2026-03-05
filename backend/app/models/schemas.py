from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


JobStatus = Literal["queued", "running", "succeeded", "failed"]


class CreateJobRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    size: Optional[str] = Field(default=None, pattern=r"^\d+\*\d+$", description="Example: 1280*720")
    gpu_ids: Optional[list[int]] = Field(default=None, description="GPU indices, example: [0,1,2,3]")


class CreateJobResponse(BaseModel):
    job_id: str
    status: JobStatus


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    prompt: str
    size: str
    gpu_ids: Optional[list[int]] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error: Optional[str] = None
    output_file: Optional[str] = None
    video_url: Optional[str] = None
    log: Optional[str] = None
    command: Optional[str] = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    detail: str
    checks: dict[str, str]
