export type JobStatus = "queued" | "running" | "succeeded" | "failed";

export interface CreateJobResponse {
  job_id: string;
  status: JobStatus;
}

export interface JobResponse {
  job_id: string;
  status: JobStatus;
  prompt: string;
  size: string;
  gpu_ids?: number[] | null;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
  error?: string | null;
  output_file?: string | null;
  video_url?: string | null;
  log?: string | null;
  command?: string | null;
}

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export async function createJob(prompt: string, size?: string, gpuIds?: number[]): Promise<CreateJobResponse> {
  const payload: { prompt: string; size?: string; gpu_ids?: number[] } = { prompt };
  if (size && size.trim()) {
    payload.size = size;
  }
  if (gpuIds && gpuIds.length > 0) {
    payload.gpu_ids = gpuIds;
  }
  const response = await fetch(`${API_BASE}/api/jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(`提交任务失败: ${message}`);
  }
  return response.json();
}

export async function fetchJob(jobId: string): Promise<JobResponse> {
  const response = await fetch(`${API_BASE}/api/jobs/${jobId}`);
  if (!response.ok) {
    const message = await response.text();
    throw new Error(`读取任务失败: ${message}`);
  }
  return response.json();
}

export function getVideoUrl(videoUrl: string): string {
  if (videoUrl.startsWith("http://") || videoUrl.startsWith("https://")) {
    return videoUrl;
  }
  return `${API_BASE}${videoUrl}`;
}
