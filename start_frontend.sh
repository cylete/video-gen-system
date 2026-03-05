#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND_DIR="${ROOT_DIR}/frontend"
ENV_FILE="${ROOT_DIR}/.env"
FRONTEND_ENV_FILE="${FRONTEND_DIR}/.env"

require_cmd() {
  local cmd="$1"
  local hint="$2"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "[ERROR] 未找到命令: ${cmd}"
    echo "[ERROR] ${hint}"
    exit 1
  fi
}

require_cmd "node" "请先安装 Node.js（例如: conda install -n video-gen-system -c conda-forge nodejs）"
require_cmd "npm" "请先安装 npm（通常随 Node.js 一起安装）"

NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
if [[ "${NODE_MAJOR}" -lt 18 ]]; then
  echo "[ERROR] 当前 Node.js 版本过低: $(node -v)"
  echo "[ERROR] 前端依赖 Vite 5，需要 Node.js >= 18"
  echo "[ERROR] 建议执行: conda install -n video-gen-system -c conda-forge \"nodejs>=20\""
  exit 1
fi

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "[INFO] .env 不存在，自动从 .env.example 复制"
  cp "${ROOT_DIR}/.env.example" "${ENV_FILE}"
fi

set -a
source "${ENV_FILE}"
set +a

if [[ -f "${FRONTEND_ENV_FILE}" ]]; then
  source "${FRONTEND_ENV_FILE}"
fi

if [[ ! -d "${FRONTEND_DIR}/node_modules" ]]; then
  echo "[INFO] 安装前端依赖"
  cd "${FRONTEND_DIR}"
  npm install
fi

if [[ ! -f "${FRONTEND_ENV_FILE}" ]]; then
  echo "[INFO] 生成 frontend/.env"
  cat > "${FRONTEND_ENV_FILE}" <<EOF
VITE_API_BASE=
VITE_PROXY_TARGET=http://127.0.0.1:${APP_PORT:-8001}
EOF
elif grep -q '^VITE_API_BASE=http://127\.0\.0\.1:' "${FRONTEND_ENV_FILE}"; then
  echo "[INFO] 检测到 frontend/.env 使用本地回环地址，自动切换为同源代理模式"
  cat > "${FRONTEND_ENV_FILE}" <<EOF
VITE_API_BASE=
VITE_PROXY_TARGET=http://127.0.0.1:${APP_PORT:-8001}
EOF
fi

echo "[INFO] 启动前端服务 http://0.0.0.0:5173"
cd "${FRONTEND_DIR}"
exec npm run dev -- --host 0.0.0.0 --port 5173
