#!/usr/bin/env bash
# 服务重启脚本：FastAPI 后端 + Vite 前端
# 用法：./restart.sh [all|backend|frontend|stop|status]
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_HOST="${BACKEND_HOST:-127.0.0.1}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
LOG_DIR="$ROOT_DIR/logs"
RUN_DIR="$ROOT_DIR/.run"
ACTION="${1:-all}"

# 确保能找 node/npm
export PATH="/root/.local/node/bin:$PATH"
mkdir -p "$LOG_DIR" "$RUN_DIR"

log() {
  printf '[%s] %s\n' "$(date '+%F %T')" "$*"
}

# 查询监听指定端口的进程 PID（不依赖 lsof）
port_pids() {
  local port="$1"
  ss -ltnp "sport = :$port" 2>/dev/null \
    | grep -o 'pid=[0-9]*' \
    | cut -d= -f2 \
    | sort -u || true
}

stop_backend() {
  local pids pid i
  pids="$(pgrep -f 'uvicorn app.main:app' || true)"
  for pid in $pids; do
    log "停止后端进程 $pid"
    kill "$pid" 2>/dev/null || true
  done

  for i in $(seq 1 20); do
    pgrep -f 'uvicorn app.main:app' >/dev/null 2>&1 || break
    sleep 0.5
  done

  for pid in $(pgrep -f 'uvicorn app.main:app' || true); do
    log "强制结束后端进程 $pid"
    kill -9 "$pid" 2>/dev/null || true
  done

  rm -f "$RUN_DIR/backend.pid"
  log "后端已停止"
}

stop_frontend() {
  local pids pid i
  pids=""
  if [ -f "$RUN_DIR/frontend.pid" ]; then
    pids="$(cat "$RUN_DIR/frontend.pid" 2>/dev/null || true)"
  fi
  pids="$pids $(port_pids "$FRONTEND_PORT")"

  for pid in $pids; do
    [ "$pid" = "$$" ] && continue
    if kill -0 "$pid" 2>/dev/null; then
      log "停止前端进程 $pid"
      kill "$pid" 2>/dev/null || true
    fi
  done

  for i in $(seq 1 20); do
    [ -z "$(port_pids "$FRONTEND_PORT")" ] && break
    sleep 0.5
  done

  for pid in $(port_pids "$FRONTEND_PORT"); do
    log "强制结束前端进程 $pid"
    kill -9 "$pid" 2>/dev/null || true
  done

  rm -f "$RUN_DIR/frontend.pid"
  log "前端已停止"
}

start_backend() {
  if [ -n "$(port_pids "$BACKEND_PORT")" ]; then
    log "端口 $BACKEND_PORT 仍被占用，无法启动后端"
    return 1
  fi

  printf '\n===== %s 后端启动 =====\n' "$(date '+%F %T')" >>"$LOG_DIR/backend.log"
  log "启动后端 http://$BACKEND_HOST:$BACKEND_PORT"
  (
    cd "$ROOT_DIR"
    if command -v setsid >/dev/null 2>&1; then
      setsid nohup .venv/bin/python -m uvicorn app.main:app \
        --host "$BACKEND_HOST" --port "$BACKEND_PORT" \
        >>"$LOG_DIR/backend.log" 2>&1 </dev/null &
    else
      nohup .venv/bin/python -m uvicorn app.main:app \
        --host "$BACKEND_HOST" --port "$BACKEND_PORT" \
        >>"$LOG_DIR/backend.log" 2>&1 </dev/null &
    fi
    echo $! >"$RUN_DIR/backend.pid"
  )
}

start_frontend() {
  local npm_bin
  npm_bin="$(command -v npm || true)"
  if [ -z "$npm_bin" ]; then
    log "未找到 npm，请检查 Node 是否安装"
    return 1
  fi
  if [ -n "$(port_pids "$FRONTEND_PORT")" ]; then
    log "端口 $FRONTEND_PORT 仍被占用，无法启动前端"
    return 1
  fi

  printf '\n===== %s 前端启动 =====\n' "$(date '+%F %T')" >>"$LOG_DIR/frontend.log"
  log "启动前端 http://127.0.0.1:$FRONTEND_PORT"
  (
    cd "$ROOT_DIR/frontend"
    if command -v setsid >/dev/null 2>&1; then
      setsid nohup "$npm_bin" run dev >>"$LOG_DIR/frontend.log" 2>&1 </dev/null &
    else
      nohup "$npm_bin" run dev >>"$LOG_DIR/frontend.log" 2>&1 </dev/null &
    fi
    echo $! >"$RUN_DIR/frontend.pid"
  )
}

wait_backend() {
  local i
  for i in $(seq 1 40); do
    if curl -fsS "http://$BACKEND_HOST:$BACKEND_PORT/api/health" >/dev/null 2>&1; then
      port_pids "$BACKEND_PORT" | head -n 1 >"$RUN_DIR/backend.pid"
      log "后端已就绪"
      return 0
    fi
    sleep 0.5
  done

  log "后端启动失败，最近日志："
  tail -n 30 "$LOG_DIR/backend.log" 2>/dev/null || true
  return 1
}

wait_frontend() {
  local i
  for i in $(seq 1 40); do
    if curl -fsS "http://127.0.0.1:$FRONTEND_PORT/" >/dev/null 2>&1; then
      port_pids "$FRONTEND_PORT" | head -n 1 >"$RUN_DIR/frontend.pid"
      log "前端已就绪"
      return 0
    fi
    sleep 0.5
  done

  log "前端启动失败，最近日志："
  tail -n 30 "$LOG_DIR/frontend.log" 2>/dev/null || true
  return 1
}

show_status() {
  local pids
  pids="$(pgrep -f 'uvicorn app.main:app' || true)"
  if [ -n "$pids" ]; then
    log "后端进程：${pids//$'\n'/ }"
  else
    log "后端进程：未运行"
  fi

  pids="$(port_pids "$FRONTEND_PORT")"
  if [ -n "$pids" ]; then
    log "前端进程：${pids//$'\n'/ }"
  else
    log "前端进程：未运行"
  fi

  if curl -fsS "http://$BACKEND_HOST:$BACKEND_PORT/api/health" >/dev/null 2>&1; then
    log "后端健康检查：正常"
  else
    log "后端健康检查：异常"
  fi

  if curl -fsS "http://127.0.0.1:$FRONTEND_PORT/" >/dev/null 2>&1; then
    log "前端页面：正常"
  else
    log "前端页面：异常"
  fi
}

case "$ACTION" in
  all)
    stop_backend
    stop_frontend
    start_backend
    wait_backend
    start_frontend
    wait_frontend
    ;;
  backend)
    stop_backend
    start_backend
    wait_backend
    ;;
  frontend)
    stop_frontend
    start_frontend
    wait_frontend
    ;;
  stop)
    stop_backend
    stop_frontend
    ;;
  status)
    show_status
    ;;
  *)
    echo "用法：$0 [all|backend|frontend|stop|status]" >&2
    exit 1
    ;;
esac

log "操作完成"
