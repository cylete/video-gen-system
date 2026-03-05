#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
ENV_FILE="${ROOT_DIR}/.env"
VENV_DIR="${BACKEND_DIR}/.venv"

require_cmd() {
  local cmd="$1"
  local hint="$2"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "[ERROR] 未找到命令: ${cmd}"
    echo "[ERROR] ${hint}"
    exit 1
  fi
}

require_cmd "python3" "请先安装 Python 3（建议 3.10+）"

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "[INFO] .env 不存在，自动从 .env.example 复制"
  cp "${ROOT_DIR}/.env.example" "${ENV_FILE}"
fi

echo "[INFO] 加载环境变量: ${ENV_FILE}"
set -a
source "${ENV_FILE}"
set +a

if [[ ! -d "${VENV_DIR}" ]]; then
  echo "[INFO] 创建 Python 虚拟环境: ${VENV_DIR}"
  python3 -m venv "${VENV_DIR}"
fi

source "${VENV_DIR}/bin/activate"

echo "[INFO] 安装后端依赖"
python -m pip install --upgrade pip
pip install -r "${BACKEND_DIR}/requirements.txt"

echo "[INFO] 启动后端服务 http://${APP_HOST:-0.0.0.0}:${APP_PORT:-8001}"
cd "${BACKEND_DIR}"
exec uvicorn app.main:app --host "${APP_HOST:-0.0.0.0}" --port "${APP_PORT:-8001}"
