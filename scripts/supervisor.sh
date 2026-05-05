#!/bin/bash
#
# 轻量守护脚本 — 启动 Cursor Agent 并监控运行
#
# 职责（仅 3 项）：
#   1. 启动 Cursor Agent CLI 执行 P0 总调度
#   2. 监控运行时长（超时则终止）
#   3. 监控 state.json 活跃度（长时间未更新则告警）
#
# 退出码：
#   0 = Agent 正常完成
#   1 = Agent 执行失败
#   2 = 超时终止
#   3 = 发现可提交漏洞（pending_human_review）

set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

MAX_HOURS=6
LOG_FILE=""
PROMPT=""
MODEL=""
STALE_THRESHOLD=1800  # state.json 超过 30 分钟未更新视为可能卡住

while [[ $# -gt 0 ]]; do
  case $1 in
    --max-hours) MAX_HOURS="$2"; shift 2 ;;
    --log-file)  LOG_FILE="$2"; shift 2 ;;
    --prompt)    PROMPT="$2"; shift 2 ;;
    --model)     MODEL="$2"; shift 2 ;;
    *)           shift ;;
  esac
done

if [[ -z "$PROMPT" ]]; then
  echo "ERROR: --prompt is required"
  exit 1
fi

log() {
  local msg="[$(date -u +%Y-%m-%dT%H:%M:%SZ)] [supervisor] $1"
  if [[ -n "$LOG_FILE" ]]; then
    echo "$msg" >> "$LOG_FILE"
  fi
  echo "$msg"
}

find_active_state() {
  local latest=""
  local latest_mtime=0
  for f in "$ROOT"/projects/*/state.json; do
    [[ -f "$f" ]] || continue
    local mtime
    mtime=$(stat -f %m "$f" 2>/dev/null || stat -c %Y "$f" 2>/dev/null || echo 0)
    if [[ $mtime -gt $latest_mtime ]]; then
      latest="$f"
      latest_mtime=$mtime
    fi
  done
  echo "$latest"
}

check_human_review() {
  local state_file
  state_file=$(find_active_state)
  [[ -z "$state_file" ]] && return 1

  if command -v jq &>/dev/null; then
    local pending
    pending=$(jq -r '.pending_human_review // false' "$state_file" 2>/dev/null)
    [[ "$pending" == "true" ]] && return 0
  fi
  return 1
}

check_stale() {
  local state_file
  state_file=$(find_active_state)
  [[ -z "$state_file" ]] && return 1

  local now mtime diff
  now=$(date +%s)
  mtime=$(stat -f %m "$state_file" 2>/dev/null || stat -c %Y "$state_file" 2>/dev/null || echo "$now")
  diff=$(( now - mtime ))

  [[ $diff -gt $STALE_THRESHOLD ]] && return 0
  return 1
}

MAX_SECONDS=$(( MAX_HOURS * 3600 ))
START_TIME=$(date +%s)

log "启动 Cursor Agent CLI"
log "最大运行时长: ${MAX_HOURS}h (${MAX_SECONDS}s)"
log "模型: ${MODEL:-Cursor 默认}"
log "Prompt 长度: ${#PROMPT} 字符"

AGENT_CMD=(agent)
[[ -n "$MODEL" ]] && AGENT_CMD+=(--model "$MODEL")
AGENT_CMD+=(chat "$PROMPT")

"${AGENT_CMD[@]}" >> "${LOG_FILE:-/dev/null}" 2>&1 &
AGENT_PID=$!
log "Agent PID: $AGENT_PID"

POLL_INTERVAL=60

while true; do
  sleep $POLL_INTERVAL

  # Agent 是否已退出
  if ! kill -0 $AGENT_PID 2>/dev/null; then
    wait $AGENT_PID
    AGENT_EXIT=$?
    log "Agent 已退出，exit code: $AGENT_EXIT"

    if check_human_review; then
      log "检测到 pending_human_review=true"
      exit 3
    fi

    exit $AGENT_EXIT
  fi

  # 超时检查
  NOW=$(date +%s)
  ELAPSED=$(( NOW - START_TIME ))
  if [[ $ELAPSED -ge $MAX_SECONDS ]]; then
    log "WARN: 超时 (${MAX_HOURS}h)，终止 Agent"
    kill $AGENT_PID 2>/dev/null || true
    sleep 5
    kill -9 $AGENT_PID 2>/dev/null || true
    exit 2
  fi

  # state.json 活跃度检查
  if check_stale; then
    log "WARN: state.json 超过 ${STALE_THRESHOLD}s 未更新，Agent 可能卡住"
  fi

  # 人工门禁检查
  if check_human_review; then
    log "检测到 pending_human_review=true，等待 Agent 自行停止..."
    # 给 Agent 30 秒时间自行退出
    sleep 30
    if kill -0 $AGENT_PID 2>/dev/null; then
      log "Agent 未自行停止，强制终止"
      kill $AGENT_PID 2>/dev/null || true
    fi
    exit 3
  fi

  # 进度日志
  ELAPSED_MIN=$(( ELAPSED / 60 ))
  REMAINING_MIN=$(( (MAX_SECONDS - ELAPSED) / 60 ))
  log "运行中: ${ELAPSED_MIN}min / ${MAX_HOURS}h, 剩余 ${REMAINING_MIN}min"
done
