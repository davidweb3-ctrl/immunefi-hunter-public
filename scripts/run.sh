#!/bin/bash
#
# 漏洞挖掘自动化 — 入口脚本
#
# 用法：
#   ./scripts/run.sh                          # 新一轮（从 P1 选型开始）
#   ./scripts/run.sh --project <project-id>   # 指定项目
#   ./scripts/run.sh --resume                 # 从断点恢复
#   ./scripts/run.sh --phase P2 --project <project-id>  # 指定阶段
#   ./scripts/run.sh --model claude-4.6-opus-max   # 指定 AI 模型
#
# 触发方式：
#   手工：直接运行
#   定时：crontab -e → 0 8 * * * cd /path/to/immunefi-hunter-public && ./scripts/run.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPTS_DIR="$ROOT/scripts"
LOGS_DIR="$ROOT/logs"
CONFIG_DIR="$ROOT/config"
ORCHESTRATOR="$SCRIPTS_DIR/orchestrator.py"

mkdir -p "$LOGS_DIR" "$CONFIG_DIR"

PROJECT=""
PHASE=""
RESUME=false
NO_RESUME=false
MODEL=""
MAX_RUNTIME_HOURS=6
LOG_FILE="$LOGS_DIR/$(date +%Y-%m-%d-%H%M%S).log"

usage() {
  echo "用法: $0 [选项]"
  echo ""
  echo "选项:"
  echo "  --project <id>    指定项目"
  echo "  --phase <P1|P2>   指定从哪个阶段开始"
  echo "  --resume          从断点恢复（读取 state.json）"
  echo "  --no-resume       跳过恢复，按「本轮5个赚钱项目」或队列依次执行"
  echo "  --model <name>    指定 AI 模型（如 claude-4.6-opus-max, gpt-5）"
  echo "  --max-hours <N>   最大运行时长（默认 6 小时）"
  echo "  -h, --help        显示帮助"
}

while [[ $# -gt 0 ]]; do
  case $1 in
    --project)   PROJECT="$2"; shift 2 ;;
    --phase)     PHASE="$2"; shift 2 ;;
    --resume)    RESUME=true; shift ;;
    --no-resume) NO_RESUME=true; shift ;;
    --model)     MODEL="$2"; shift 2 ;;
    --max-hours) MAX_RUNTIME_HOURS="$2"; shift 2 ;;
    -h|--help)   usage; exit 0 ;;
    *)           echo "未知参数: $1"; usage; exit 1 ;;
  esac
done

log() {
  local msg="[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $1"
  echo "$msg" | tee -a "$LOG_FILE"
}

send_notify() {
  local msg="$1"
  if command -v osascript &>/dev/null; then
    osascript -e "display notification \"$msg\" with title \"Bug Hunter\"" 2>/dev/null || true
  fi
  if [[ -n "${TELEGRAM_BOT_TOKEN:-}" ]] && [[ -n "${TELEGRAM_CHAT_ID:-}" ]]; then
    curl -s "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
      -d "chat_id=${TELEGRAM_CHAT_ID}" \
      -d "text=🔔 Bug Hunter: $msg" >/dev/null 2>&1 || true
  fi
}

build_plan_json() {
  if [[ ! -f "$ORCHESTRATOR" ]]; then
    log "ERROR: orchestrator.py 不存在: $ORCHESTRATOR"
    exit 1
  fi

  local args=(plan --root "$ROOT")
  [[ -n "$PROJECT" ]] && args+=(--project "$PROJECT")
  [[ -n "$PHASE" ]] && args+=(--phase "$PHASE")
  [[ "$RESUME" == true ]] && args+=(--resume)
  [[ "$NO_RESUME" == true ]] && args+=(--no-resume)

  python3 "$ORCHESTRATOR" "${args[@]}"
}

check_agent_cli() {
  if ! command -v agent &>/dev/null; then
    log "ERROR: Cursor Agent CLI 未安装"
    log "安装方式: curl https://cursor.com/install -fsSL | bash"
    log ""
    log "备选方案: 将以下 prompt 手动粘贴到 Cursor Chat 中执行："
    log "---"
    log "$PROMPT"
    log "---"
    exit 1
  fi
}

# --- 主流程 ---

log "=== Bug Hunter 自动化启动 ==="
log "项目: ${PROJECT:-自动决策}"
log "阶段: ${PHASE:-全流程}"
log "模型: ${MODEL:-Cursor 默认}"
log "恢复: $RESUME"
log "最大运行时长: ${MAX_RUNTIME_HOURS}h"
log "日志: $LOG_FILE"

PLAN_JSON=$(build_plan_json)
PROMPT=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["prompt"])' "$PLAN_JSON")
PLANNED_PROJECT=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["project_id"])' "$PLAN_JSON")
PLAN_SOURCE=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get("source","unknown"))' "$PLAN_JSON")
PLAN_RESUME=$(python3 -c 'import json,sys; print(str(json.loads(sys.argv[1]).get("resume", False)).lower())' "$PLAN_JSON")

log "计划项目: $PLANNED_PROJECT"
log "计划来源: $PLAN_SOURCE"
log "按断点恢复: $PLAN_RESUME"
log "Prompt: $PROMPT"

check_agent_cli

send_notify "启动漏洞挖掘: ${PLANNED_PROJECT}"

log "启动 Cursor Agent..."
START_TIME=$(date +%s)

SUPERVISOR_ARGS=(
  --max-hours "$MAX_RUNTIME_HOURS"
  --log-file "$LOG_FILE"
  --prompt "$PROMPT"
)
[[ -n "$MODEL" ]] && SUPERVISOR_ARGS+=(--model "$MODEL")

"$SCRIPTS_DIR/supervisor.sh" "${SUPERVISOR_ARGS[@]}" &

SUPERVISOR_PID=$!
log "Supervisor PID: $SUPERVISOR_PID"

set +e
wait $SUPERVISOR_PID
EXIT_CODE=$?
set -e

END_TIME=$(date +%s)
DURATION=$(( (END_TIME - START_TIME) / 60 ))

log "=== 运行结束 ==="
log "耗时: ${DURATION} 分钟"
log "退出码: $EXIT_CODE"

case $EXIT_CODE in
  0) send_notify "一轮完成 (${DURATION}分钟)" ;;
  1) send_notify "运行失败，请检查日志: $LOG_FILE" ;;
  2) send_notify "超时终止 (${MAX_RUNTIME_HOURS}h)" ;;
  3) send_notify "发现可提交漏洞！请审阅 pending-review.md" ;;
  *) send_notify "异常退出 (code=$EXIT_CODE)" ;;
esac
