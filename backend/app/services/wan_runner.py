from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from math import gcd
from dataclasses import dataclass
from pathlib import Path

from app.config import settings


@dataclass
class RunResult:
    output_path: Path
    command: str


def _resolve_cmd(cmd: str) -> str | None:
    if Path(cmd).is_file():
        return cmd
    return shutil.which(cmd)


def _resolve_ckpt_path() -> Path:
    ckpt_path = Path(settings.wan_ckpt_dir)
    if ckpt_path.is_absolute():
        return ckpt_path
    return (settings.wan_repo_dir / ckpt_path).resolve()


def preflight_checks() -> dict[str, str]:
    checks: dict[str, str] = {}

    checks["conda"] = "ok" if _resolve_cmd(settings.wan_conda_bin) else "missing"
    checks["wan_repo_dir"] = "ok" if settings.wan_repo_dir.is_dir() else "missing"

    script_path = settings.wan_repo_dir / settings.wan_generate_script
    checks["generate_script"] = "ok" if script_path.is_file() else "missing"
    checks["ckpt_dir"] = "ok" if _resolve_ckpt_path().is_dir() else "missing"
    checks["parallel_args"] = (
        "ok" if settings.wan_ulysses_size <= settings.wan_nproc_per_node else "invalid"
    )

    torchrun_ok = False
    if Path(settings.wan_torchrun_bin).is_file():
        torchrun_ok = True
    else:
        # Validate torchrun in target conda env, not host shell.
        probe_cmd = [
            settings.wan_conda_bin,
            "run",
            "-n",
            settings.wan_conda_env,
            "python",
            "-c",
            (
                "import shutil,sys;"
                f"sys.exit(0 if shutil.which({settings.wan_torchrun_bin!r}) else 1)"
            ),
        ]
        try:
            subprocess.run(
                probe_cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            torchrun_ok = True
        except Exception:
            torchrun_ok = False
    checks["torchrun"] = "ok" if torchrun_ok else "missing"
    return checks


def _build_command(prompt: str, size: str, save_file: Path, gpu_ids: list[int] | None) -> list[str]:
    nproc = len(gpu_ids) if gpu_ids else settings.wan_nproc_per_node
    # Keep ulysses_size stable and avoid invalid values like nproc=7 -> ulysses=7.
    # Using gcd gives a safe fallback that is <= nproc and typically model-compatible.
    ulysses_size = gcd(settings.wan_ulysses_size, nproc) or 1

    run_cmd = [
        settings.wan_torchrun_bin,
        f"--nproc_per_node={nproc}",
        settings.wan_generate_script,
        "--task",
        settings.wan_task,
        "--size",
        size,
        "--ckpt_dir",
        settings.wan_ckpt_dir,
        f"--ulysses_size={ulysses_size}",
        "--prompt",
        prompt,
        "--save_file",
        str(save_file),
    ]
    if settings.wan_dit_fsdp:
        run_cmd.append("--dit_fsdp")
    if settings.wan_t5_fsdp:
        run_cmd.append("--t5_fsdp")
    if settings.wan_offload_model:
        run_cmd.extend(["--offload_model", "True"])
    if settings.wan_convert_model_dtype:
        run_cmd.append("--convert_model_dtype")
    if settings.wan_t5_cpu:
        run_cmd.append("--t5_cpu")

    return [
        settings.wan_conda_bin,
        "run",
        "--no-capture-output",
        "-n",
        settings.wan_conda_env,
        *run_cmd,
    ]


def run_wan(
    prompt: str,
    size: str,
    output_path: Path,
    log_path: Path,
    gpu_ids: list[int] | None = None,
) -> RunResult:
    cmd = _build_command(prompt=prompt, size=size, save_file=output_path, gpu_ids=gpu_ids)
    pretty_cmd = " ".join(shlex.quote(part) for part in cmd)

    env = os.environ.copy()
    if gpu_ids:
        env["CUDA_VISIBLE_DEVICES"] = ",".join(str(gpu_id) for gpu_id in gpu_ids)

    with log_path.open("a", encoding="utf-8") as log_file:
        log_file.write(f"$ {pretty_cmd}\n")
        log_file.flush()
        subprocess.run(
            cmd,
            cwd=settings.wan_repo_dir,
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=settings.wan_timeout_sec if settings.wan_timeout_sec > 0 else None,
        )

    if not output_path.is_file():
        raise FileNotFoundError(f"WAN finished but output not found: {output_path}")
    return RunResult(output_path=output_path, command=pretty_cmd)
