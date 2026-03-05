import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { createJob, fetchJob, getVideoUrl, JobResponse } from "./api";

function App() {
  const [prompt, setPrompt] = useState(
    "Two anthropomorphic cats in comfy boxing gear and bright gloves fight intensely on a spotlighted stage."
  );
  const [size, setSize] = useState("832*480");
  const [selectedGpuIds, setSelectedGpuIds] = useState<number[]>([0, 1, 2, 3]);
  const [job, setJob] = useState<JobResponse | null>(null);
  const [jobId, setJobId] = useState<string>("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const timerRef = useRef<number | null>(null);

  const polling = useMemo(() => {
    if (!job) return false;
    return job.status === "queued" || job.status === "running";
  }, [job]);

  useEffect(() => {
    if (!jobId) return;
    if (!polling) return;

    const run = async () => {
      try {
        const detail = await fetchJob(jobId);
        setJob(detail);
      } catch (e) {
        const message = e instanceof Error ? e.message : String(e);
        setError(message);
      }
    };

    run();
    timerRef.current = window.setInterval(run, 4000);
    return () => {
      if (timerRef.current) {
        window.clearInterval(timerRef.current);
      }
    };
  }, [jobId, polling]);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    setJob(null);
    setJobId("");
    try {
      const normalizedSize = size.trim();
      const created = await createJob(prompt.trim(), normalizedSize || undefined, selectedGpuIds);
      setJobId(created.job_id);
      setJob({
        job_id: created.job_id,
        status: created.status,
        prompt,
        size: normalizedSize || "default",
        gpu_ids: selectedGpuIds,
        created_at: new Date().toISOString()
      });
    } catch (e) {
      const message = e instanceof Error ? e.message : String(e);
      setError(message);
    } finally {
      setSubmitting(false);
    }
  };

  const onToggleGpu = (gpuId: number) => {
    setSelectedGpuIds((prev) => {
      if (prev.includes(gpuId)) {
        return prev.filter((id) => id !== gpuId);
      }
      return [...prev, gpuId].sort((a, b) => a - b);
    });
  };

  const statusTextMap: Record<string, string> = {
    queued: "排队中",
    running: "生成中",
    succeeded: "已完成",
    failed: "失败"
  };

  const statusClassMap: Record<string, string> = {
    queued: "status-queued",
    running: "status-running",
    succeeded: "status-succeeded",
    failed: "status-failed"
  };

  return (
    <main className="page">
      <div className="bg-glow bg-glow-left" />
      <div className="bg-glow bg-glow-right" />
      <section className="container">
        <header className="hero card">
          <p className="eyebrow">Wan T2V Console</p>
          <h1>WAN 视频生成控制台</h1>
          <p className="hint">
            后端使用 torchrun 分布式推理，自动轮询任务状态，并在生成完成后直接预览视频结果。
          </p>
        </header>

        <form className="card form-card" onSubmit={onSubmit}>
          <div className="section-head">
            <h2>生成参数</h2>
            <p className="hint">填写提示词、选择分辨率并指定 GPU 资源。</p>
          </div>

          <label htmlFor="prompt">Prompt</label>
          <textarea
            id="prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            rows={6}
            required
          />

          <div className="form-row">
            <div>
              <label htmlFor="size">Size</label>
              <select id="size" value={size} onChange={(e) => setSize(e.target.value)}>
                <option value="832*480">832*480（横版-更稳）</option>
                <option value="1280*720">1280*720（横版-高画质）</option>
                <option value="480*832">480*832（竖版-更稳）</option>
                <option value="720*1280">720*1280（竖版-高画质）</option>
                <option value="704*1024">704*1024（竖版）</option>
                <option value="1024*704">1024*704（横版）</option>
                <option value="704*1280">704*1280（竖版）</option>
                <option value="1280*704">1280*704（横版）</option>
              </select>
            </div>
          </div>

          <label>GPU 选择</label>
          <div className="gpu-grid">
            {[0, 1, 2, 3, 4, 5, 6, 7].map((gpuId) => (
              <label key={gpuId} className="gpu-item">
                <input
                  type="checkbox"
                  checked={selectedGpuIds.includes(gpuId)}
                  onChange={() => onToggleGpu(gpuId)}
                />
                <span>GPU {gpuId}</span>
              </label>
            ))}
          </div>
          <p className="hint">
            已选：{selectedGpuIds.length > 0 ? selectedGpuIds.join(", ") : "不指定（使用后端默认）"}
          </p>

          <button type="submit" disabled={submitting || !prompt.trim()}>
            {submitting ? "提交中..." : "开始生成"}
          </button>
        </form>

        {error ? <p className="error card">{error}</p> : null}

        {job ? (
          <section className="card status-card">
            <div className="section-head section-head-row">
              <h2>任务状态</h2>
              <span className={`status-pill ${statusClassMap[job.status] || ""}`}>
                {statusTextMap[job.status] || job.status}
              </span>
            </div>

            <div className="meta-grid">
              <p>
                <b>Job ID</b>
                <span>{job.job_id}</span>
              </p>
              <p>
                <b>尺寸</b>
                <span>{job.size}</span>
              </p>
              <p>
                <b>GPU</b>
                <span>{job.gpu_ids && job.gpu_ids.length > 0 ? job.gpu_ids.join(", ") : "default"}</span>
              </p>
            </div>

            {job.error ? (
              <p className="error">
                <b>错误:</b> {job.error}
              </p>
            ) : null}

            {job.video_url ? (
              <div className="video-wrap">
                <video controls src={getVideoUrl(job.video_url)} />
                <a href={getVideoUrl(job.video_url)} target="_blank" rel="noreferrer">
                  在新窗口打开视频
                </a>
              </div>
            ) : (
              <p className="hint">生成中，请等待（页面每 4 秒自动刷新一次状态）。</p>
            )}

            {job.command ? (
              <>
                <h3>实际执行命令</h3>
                <pre>{job.command}</pre>
              </>
            ) : null}

            {job.log ? (
              <>
                <h3>日志片段</h3>
                <pre>{job.log}</pre>
              </>
            ) : null}
          </section>
        ) : null}
      </section>
    </main>
  );
}

export default App;
