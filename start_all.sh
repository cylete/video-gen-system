#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

require_executable() {
  local file="$1"
  if [[ ! -x "${file}" ]]; then
    echo "[ERROR] 脚本不可执行: ${file}"
    echo "[ERROR] 请执行: chmod +x \"${file}\""
    exit 1
  fi
}

ensure_alive() {
  local pid="$1"
  local name="$2"
  if ! kill -0 "${pid}" 2>/dev/null; then
    echo "[ERROR] ${name} 启动失败或已退出（pid=${pid}）"
    exit 1
  fi
}

wait_for_url() {
  local url="$1"
  local timeout_sec="$2"
  local start_ts
  local now_ts
  start_ts="$(date +%s)"

  while true; do
    if python3 -c "import sys, urllib.request; urllib.request.urlopen('${url}', timeout=1); sys.exit(0)" >/dev/null 2>&1; then
      return 0
    fi

    ensure_alive "${BACKEND_PID}" "后端"
    ensure_alive "${FRONTEND_PID}" "前端"

    now_ts="$(date +%s)"
    if (( now_ts - start_ts >= timeout_sec )); then
      echo "[ERROR] 等待前端可访问超时: ${url}"
      echo "[ERROR] 请检查前端依赖安装或端口占用情况"
      return 1
    fi
    sleep 1
  done
}

cleanup() {
  echo
  echo "[INFO] 正在停止服务..."
  if [[ -n "${BACKEND_PID:-}" ]] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill "${BACKEND_PID}" || true
  fi
  if [[ -n "${FRONTEND_PID:-}" ]] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill "${FRONTEND_PID}" || true
  fi
}

trap cleanup EXIT INT TERM

require_executable "${ROOT_DIR}/start_backend.sh"
require_executable "${ROOT_DIR}/start_frontend.sh"

echo "[INFO] 启动后端..."
"${ROOT_DIR}/start_backend.sh" &
BACKEND_PID=$!

sleep 2
ensure_alive "${BACKEND_PID}" "后端"

echo "[INFO] 启动前端..."
"${ROOT_DIR}/start_frontend.sh" &
FRONTEND_PID=$!

sleep 2
ensure_alive "${FRONTEND_PID}" "前端"

FRONTEND_READY_URL="${FRONTEND_READY_URL:-http://127.0.0.1:5173}"
FRONTEND_READY_TIMEOUT="${FRONTEND_READY_TIMEOUT:-600}"
echo "[INFO] 等待前端可访问: ${FRONTEND_READY_URL} (timeout=${FRONTEND_READY_TIMEOUT}s)"
wait_for_url "${FRONTEND_READY_URL}" "${FRONTEND_READY_TIMEOUT}"

echo "[INFO] 一键启动完成"
echo "[INFO] 后端 PID: ${BACKEND_PID}"
echo "[INFO] 前端 PID: ${FRONTEND_PID}"
echo "[INFO] 按 Ctrl+C 可同时停止前后端"

while true; do
  wait -n "${BACKEND_PID}" "${FRONTEND_PID}" || true
  if ! kill -0 "${BACKEND_PID}" 2>/dev/null; then
    echo "[ERROR] 后端进程已退出（pid=${BACKEND_PID}）"
    exit 1
  fi
  if ! kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    echo "[ERROR] 前端进程已退出（pid=${FRONTEND_PID}）"
    exit 1
  fi
done
