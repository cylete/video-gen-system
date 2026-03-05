from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    return int(raw)


@dataclass(frozen=True)
class Settings:
    app_host: str
    app_port: int

    wan_repo_dir: Path
    wan_conda_bin: str
    wan_conda_env: str
    wan_torchrun_bin: str
    wan_generate_script: str
    wan_ckpt_dir: str
    wan_task: str
    wan_size: str
    wan_nproc_per_node: int
    wan_ulysses_size: int
    wan_dit_fsdp: bool
    wan_t5_fsdp: bool
    wan_offload_model: bool
    wan_convert_model_dtype: bool
    wan_t5_cpu: bool
    wan_timeout_sec: int

    storage_dir: Path
    jobs_dir: Path
    outputs_dir: Path


def load_settings() -> Settings:
    project_root = Path(__file__).resolve().parents[2]
    storage_dir = Path(os.getenv("STORAGE_DIR", project_root / "storage")).resolve()
    jobs_dir = (storage_dir / "jobs").resolve()
    outputs_dir = (storage_dir / "outputs").resolve()

    app_port = _env_int("APP_PORT", 8001)
    wan_nproc_per_node = _env_int("WAN_NPROC_PER_NODE", 8)
    wan_ulysses_size = _env_int("WAN_ULYSSES_SIZE", 8)

    settings = Settings(
        app_host=os.getenv("APP_HOST", "0.0.0.0"),
        app_port=app_port,
        wan_repo_dir=Path(os.getenv("WAN_REPO_DIR", "/home/ubuntu/zxt/Wan2.2")).resolve(),
        wan_conda_bin=os.getenv("WAN_CONDA_BIN", "conda"),
        wan_conda_env=os.getenv("WAN_CONDA_ENV", "Wan2.2"),
        wan_torchrun_bin=os.getenv("WAN_TORCHRUN_BIN", "torchrun"),
        wan_generate_script=os.getenv("WAN_GENERATE_SCRIPT", "generate.py"),
        wan_ckpt_dir=os.getenv("WAN_CKPT_DIR", "./Wan2.2-T2V-A14B"),
        wan_task=os.getenv("WAN_TASK", "t2v-A14B"),
        wan_size=os.getenv("WAN_SIZE", "1280*720"),
        wan_nproc_per_node=max(1, wan_nproc_per_node),
        wan_ulysses_size=max(1, wan_ulysses_size),
        wan_dit_fsdp=_env_bool("WAN_DIT_FSDP", True),
        wan_t5_fsdp=_env_bool("WAN_T5_FSDP", True),
        wan_offload_model=_env_bool("WAN_OFFLOAD_MODEL", False),
        wan_convert_model_dtype=_env_bool("WAN_CONVERT_MODEL_DTYPE", False),
        wan_t5_cpu=_env_bool("WAN_T5_CPU", False),
        wan_timeout_sec=max(0, _env_int("WAN_TIMEOUT_SEC", 0)),
        storage_dir=storage_dir,
        jobs_dir=jobs_dir,
        outputs_dir=outputs_dir,
    )

    settings.jobs_dir.mkdir(parents=True, exist_ok=True)
    settings.outputs_dir.mkdir(parents=True, exist_ok=True)
    return settings


settings = load_settings()
