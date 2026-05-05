#!/usr/bin/env python3
"""Lightweight run planner for the bug hunter workflow.

Key capabilities
----------------
- Profit-first serial scheduling: light_scan → full_p0 two-tier pipeline
- target_count-configurable queue (default 5)
- Per-project budget (max_hours, max_hypotheses)
- Human-review pending list: candidate hits park here, scheduler continues
- Watchlist: light_scan targets that didn't upgrade park here for re-evaluation
- Feedback loop: `orchestrator.py update` records outcome, feeds back to selection weights
- Canonical project IDs: eliminates duplicate runs for same protocol
"""

from __future__ import annotations

import argparse
import json
import re
import tempfile
from datetime import datetime, timezone
from json import JSONDecodeError
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_TARGET_COUNT = 5

DEFAULT_SCHEDULER_STATE: Dict[str, Any] = {
    "queue_strategy": "profit-first",
    "target_count": DEFAULT_TARGET_COUNT,
    "current_project": None,
    "active_project_budget": None,
    "project_queue": [],
    "queue_details": [],          # List[{id, mode, max_hours, max_hypotheses}] preserves per-project budgets
    "watchlist_projects": [],
    "human_review_pending": [],
    "last_run": None,
    "total_runs": 0,
    "total_cost_usd": 0,
    "consecutive_zero_findings": 0,
    "completed_projects": [],
    "selection_snapshot": None,
}

TERMINAL_EXIT_REASONS = {
    "all_hypotheses_verified_no_submittable",
    "all_hypotheses_exhausted_no_submittable_findings",
    "all_hypotheses_verified_no_submittable_findings",
    "gate_review_failed",
    "abandoned",
    "closed",
    "budget_exceeded",
    "light_scan_no_upgrade",
}

# Execution modes
MODE_FULL_P0 = "full_p0"
MODE_LIGHT_SCAN = "light_scan"
MODE_WATCH = "watch"

# Default budgets per mode
DEFAULT_BUDGET: Dict[str, Dict[str, int]] = {
    MODE_FULL_P0:    {"max_hours": 48, "max_hypotheses": 20, "max_poc_attempts": 9},
    MODE_LIGHT_SCAN: {"max_hours": 8,  "max_hypotheses": 5,  "max_poc_attempts": 0},
    MODE_WATCH:      {"max_hours": 0,  "max_hypotheses": 0,  "max_poc_attempts": 0},
}

# ---------------------------------------------------------------------------
# Canonical project IDs
# Prevents duplicate runs when the same protocol appears under different names
# ---------------------------------------------------------------------------

CANONICAL_PROJECT_ID: Dict[str, str] = {
    "reserve-protocol": "reserve",
    "compound-finance": "compound",
    "sky-makerdao": "makerdao",
    "sky": "makerdao",
    "uniswap-on-zksync": "uniswap-zksync",
    "lombard-finance": "lombard",
    "beefy-finance": "beefy",
    "dexe-protocol": "dexe",
    "inverse-finance": "inverse",
    "kiln-defi": "kiln",
    "ssv-network": "ssv",
    "alchemix-finance": "alchemix",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_int(val: Any, default: int) -> int:
    try:
        return int(str(val).strip())
    except (TypeError, ValueError):
        return default


def normalize_exec_mode(raw: str) -> str:
    """Map Chinese or English action label to execution mode constant."""
    raw = (raw or "").strip()
    if raw in {"完整 P0", "P0", "full_p0", "full", "完整P0"}:
        return MODE_FULL_P0
    if raw in {"轻量扫描", "轻量", "light_scan", "light"}:
        return MODE_LIGHT_SCAN
    if raw in {"观察", "watch", "only_watch"}:
        return MODE_WATCH
    return MODE_FULL_P0


def load_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in {path}") from exc


def atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", delete=False, dir=path.parent, encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temp_path = Path(handle.name)
    temp_path.replace(path)


def load_scheduler_state(path: Path) -> Dict[str, Any]:
    data = DEFAULT_SCHEDULER_STATE.copy()
    data.update(load_json(path))
    data["project_queue"] = list(data.get("project_queue") or [])
    data["queue_details"] = list(data.get("queue_details") or [])
    data["completed_projects"] = list(data.get("completed_projects") or [])
    data["watchlist_projects"] = list(data.get("watchlist_projects") or [])
    data["human_review_pending"] = list(data.get("human_review_pending") or [])
    return data


def save_scheduler_state(path: Path, state: Dict[str, Any]) -> None:
    atomic_write_json(path, state)


def slugify_project_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return CANONICAL_PROJECT_ID.get(slug, slug)


def canonical_project_id(slug: str) -> str:
    return CANONICAL_PROJECT_ID.get(slug, slug)


def blocked_project_ids(scheduler_state: Dict[str, Any]) -> set[str]:
    """Return set of IDs that must not be picked again: completed + current + queued."""
    completed = completed_project_ids(scheduler_state)
    blocked = set(completed)
    blocked.add(scheduler_state.get("current_project") or "")
    blocked.update(scheduler_state.get("project_queue") or [])
    # Also block pending-human-review projects from being re-queued
    for entry in scheduler_state.get("human_review_pending") or []:
        pid = entry.get("project_id") if isinstance(entry, dict) else entry
        if pid:
            blocked.add(pid)
    blocked.discard("")
    # Block all slugs that map to a completed/queued canonical id
    for slug, canon in CANONICAL_PROJECT_ID.items():
        if canon in blocked:
            blocked.add(slug)
    return blocked


def completed_project_ids(scheduler_state: Dict[str, Any]) -> set[str]:
    return {entry.get("id") for entry in scheduler_state.get("completed_projects", []) if entry.get("id")}


def is_terminal_project_state(state: Dict[str, Any]) -> bool:
    current_phase = (state.get("current_phase") or "").lower()
    current_step = (state.get("current_step") or "").lower()
    exit_reason = (state.get("exit_reason") or "").lower()
    if current_phase in {"done", "closed"} or current_step in {"done", "closed"}:
        return True
    if exit_reason in TERMINAL_EXIT_REASONS:
        return True
    return False


def is_resumable_project_state(state: Dict[str, Any]) -> bool:
    if not state:
        return False
    if state.get("pending_human_review"):
        return False
    return not is_terminal_project_state(state)


def load_project_state(projects_dir: Path, project_id: str) -> Dict[str, Any]:
    return load_json(projects_dir / project_id / "state.json")


def iter_project_states(projects_dir: Path) -> Iterable[tuple[str, Dict[str, Any], Path]]:
    for state_file in sorted(projects_dir.glob("*/state.json")):
        project_id = state_file.parent.name
        yield project_id, load_json(state_file), state_file


# ---------------------------------------------------------------------------
# Markdown table parsing
# ---------------------------------------------------------------------------

def parse_markdown_table(markdown: str) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    header: Optional[List[str]] = None
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or line.count("|") < 3:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(set(cell) <= {"-"} for cell in cells):
            continue
        if header is None:
            header = cells
            continue
        if len(cells) != len(header):
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def _parse_section_table(content: str, section_pattern: str) -> List[Dict[str, str]]:
    in_section = False
    buf: List[str] = []
    for line in content.splitlines():
        if re.search(section_pattern, line.strip()):
            in_section = True
            continue
        if in_section:
            if line.strip().startswith("##"):
                break
            buf.append(line)
    if not buf:
        return []
    return parse_markdown_table("\n".join(buf))


def _parse_first_payout_section(content: str) -> List[Dict[str, str]]:
    return _parse_section_table(content, r"^##\s*首笔优先推荐")


# ---------------------------------------------------------------------------
# Project picking helpers
# ---------------------------------------------------------------------------

def _row_to_pick(row: Dict[str, str], name_key: str, blocked: set[str]) -> Optional[Dict[str, Any]]:
    """Convert a markdown table row to a pick dict, or None if blocked/invalid."""
    name = (row.get(name_key) or "").strip()
    if "~~" in name or not name:
        return None
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    project_id = canonical_project_id(slug)
    if not project_id or project_id in blocked:
        return None
    raw_mode = row.get("建议动作") or row.get("recommended_mode") or ""
    mode = normalize_exec_mode(raw_mode)
    return {
        "project_id": project_id,
        "project_name": name,
        "mode": mode,
        "max_hours": _parse_int(row.get("max_hours"), DEFAULT_BUDGET[mode]["max_hours"]),
        "max_hypotheses": _parse_int(row.get("max_hypotheses"), DEFAULT_BUDGET[mode]["max_hypotheses"]),
        "priority_hint": row.get("推荐优先级") or row.get("正式总分"),
    }


def _pick_from_rows(
    rows: List[Dict[str, str]],
    name_key: str,
    blocked: set[str],
    action_key: Optional[str] = None,
    action_allowed: Optional[set[str]] = None,
) -> Optional[Dict[str, Any]]:
    """Return first valid pick dict from rows, or None."""
    for row in rows:
        if action_key and action_allowed and row.get(action_key, "").strip() not in action_allowed:
            continue
        pick = _row_to_pick(row, name_key, blocked)
        if pick:
            return pick
    return None


def _selection_result_ordered_candidates(
    content: str, blocked: set[str], max_n: int = DEFAULT_TARGET_COUNT
) -> List[Dict[str, Any]]:
    """Return up to max_n pick dicts from selection-result. Prefer '本轮 N 个赚钱项目' table."""
    action_allowed = {"完整 P0", "完整P0", "轻量扫描", "P0", "轻量", "full_p0", "light_scan"}

    def collect(rows: List[Dict[str, str]], name_key: str, check_action: bool) -> List[Dict[str, Any]]:
        result: List[Dict[str, Any]] = []
        seen: set[str] = set()
        for row in rows:
            if not row:
                continue
            raw_action = (row.get("建议动作") or "").strip()
            if check_action and raw_action and raw_action not in action_allowed:
                continue
            pick = _row_to_pick(row, name_key, blocked)
            if pick and pick["project_id"] not in seen:
                # Skip watch-only entries
                if pick["mode"] == MODE_WATCH:
                    continue
                seen.add(pick["project_id"])
                result.append(pick)
                if len(result) >= max_n:
                    break
        return result

    # Try 本轮 N 个赚钱项目 section (flexible number)
    batch_rows = _parse_section_table(content, r"本轮\s*\d*\s*个赚钱项目")
    if batch_rows and batch_rows[0]:
        name_key = next((k for k in batch_rows[0] if "项目" in k or "name" in k.lower()), "项目名")
        out = collect(batch_rows, name_key, check_action=True)
        if out:
            return out

    # Fallback: 首笔优先推荐
    first_payout = _parse_first_payout_section(content)
    if first_payout and first_payout[0]:
        name_key = next((k for k in first_payout[0] if "项目" in k or "name" in k.lower()), "项目名")
        out = collect(first_payout, name_key, check_action=True)
        if out:
            return out

    return []


def pick_next_project_from_batch(batch_content: str, scheduler_state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = parse_markdown_table(batch_content)
    blocked = blocked_project_ids(scheduler_state)
    for row in rows:
        action = row.get("建议动作", "")
        if action not in {"轻量扫描", "完整 P0"}:
            continue
        name = row.get("项目", "")
        pick = _row_to_pick({"项目名": name, **row}, "项目名", blocked)
        if pick:
            pick["source"] = "selection-scorecard-batch"
            return pick
    return None


def pick_next_project_from_selection_result(content: str, scheduler_state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    blocked = blocked_project_ids(scheduler_state)
    target_count = scheduler_state.get("target_count") or DEFAULT_TARGET_COUNT

    # 本轮赚钱项目 table (priority)
    ordered = _selection_result_ordered_candidates(content, blocked, max_n=target_count)
    if ordered:
        first = ordered[0]
        return {
            **first,
            "source": "selection-result-batch",
            "_ordered_candidates": ordered,
        }

    # 首笔优先 table
    first_payout_rows = _parse_first_payout_section(content)
    if first_payout_rows:
        name_key = "项目名" if "项目名" in (first_payout_rows[0] or {}) else next(
            (k for k in (first_payout_rows[0] or {}) if "项目" in k or "name" in k.lower()), "项目名"
        )
        action_allowed = {"完整 P0", "完整P0", "轻量扫描", "P0", "轻量"}
        action_key = "建议动作" if any(row.get("建议动作") for row in first_payout_rows) else None
        pick = _pick_from_rows(
            first_payout_rows,
            name_key=name_key,
            blocked=blocked,
            action_key=action_key,
            action_allowed=action_allowed if action_key else None,
        )
        if pick:
            pick["source"] = "selection-result-first-payout"
            return pick

    # Last resort: main table in order
    rows = parse_markdown_table(content)
    for row in rows:
        name = row.get("项目名", "")
        if "~~" in name:
            continue
        pick = _row_to_pick(row, "项目名", blocked)
        if pick:
            pick["source"] = "selection-result"
            return pick

    return None


# ---------------------------------------------------------------------------
# Prompt generation
# ---------------------------------------------------------------------------

def build_prompt(
    project_id: str,
    phase: str = "",
    resume: bool = False,
    mode: str = MODE_FULL_P0,
    max_hours: int = 48,
    max_hypotheses: int = 20,
) -> str:
    if resume:
        prompt = f"请执行 P0 总调度。读取 projects/{project_id}/state.json，从断点继续执行。"
        prompt += " 每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。"
        return prompt

    if mode == MODE_LIGHT_SCAN:
        prompt = (
            f"请执行 P0 轻量扫描。目标项目：{project_id}。"
            f"仅执行：P1.2 立项采集、P1.3 Claims 提取、重点模块快速扫描（代码新鲜度、审计缺口、近期变更分析）、"
            f"acceptability 初筛。时间预算：{max_hours} 小时。"
            f"完成后输出扫描摘要（projects/{project_id}/light-scan-result.md），"
            f"并在 state.json 中记录 upgrade_decision（upgrade_to_full_p0 / add_to_watchlist / skip）。"
            f"若发现 ≥2 个强信号，升级为完整 P0 并继续执行；否则记录 watchlist 理由后退出。"
            f"每步更新 state.json。"
        )
        return prompt

    if mode == MODE_WATCH:
        prompt = (
            f"请记录观察目标 {project_id}：仅获取 Immunefi 页面快照，"
            f"记录 scope/bounty/last-updated 到 projects/{project_id}/watch-note.md，不执行任何分析步骤。"
        )
        return prompt

    if phase:
        prompt = f"请执行 P0 总调度。目标项目：{project_id}。从 {phase} 开始执行。"
    else:
        prompt = (
            f"请执行 P0 总调度。目标项目：{project_id}。"
            f"从 P1.2 立项采集开始，按流程自主执行到完成。"
            f"时间预算：{max_hours} 小时，最多验证 {max_hypotheses} 个假设。"
        )
    prompt += " 每步完成后更新 state.json。遇到可提交漏洞时停止等待人工审阅。"
    return prompt


# ---------------------------------------------------------------------------
# Project state management
# ---------------------------------------------------------------------------

def initialize_project_state(
    projects_dir: Path,
    project_id: str,
    phase: str = "P1",
    step: str = "P1.2",
    force_reset: bool = False,
    mode: str = MODE_FULL_P0,
    max_hours: int = 48,
    max_hypotheses: int = 20,
) -> Path:
    project_dir = projects_dir / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    state_path = project_dir / "state.json"
    if state_path.exists() and not force_reset:
        return state_path

    budget = DEFAULT_BUDGET.get(mode, DEFAULT_BUDGET[MODE_FULL_P0]).copy()
    budget["max_hours"] = max_hours
    budget["max_hypotheses"] = max_hypotheses

    write_data = {
        "project_id": project_id,
        "execution_mode": mode,
        "current_phase": phase,
        "current_step": step,
        "steps_completed": [],
        "gate_review": {"status": "PENDING", "passed": 0, "total": 0, "retries": 0},
        "hypotheses": {"total": 0, "current": None, "verified": 0, "confirmed": 0, "failed": 0, "remaining": 0},
        "budget": budget,
        "upgrade_decision": None,
        "findings": [],
        "external_submissions": [],
        "started_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
        "pending_human_review": False,
        "exit_reason": None,
    }
    atomic_write_json(state_path, write_data)
    return state_path


def find_resumable_project(
    projects_dir: Path,
    preferred_project: str = "",
    strict_preferred: bool = False,
) -> Optional[Dict[str, Any]]:
    if preferred_project:
        state = load_project_state(projects_dir, preferred_project)
        if is_resumable_project_state(state):
            return {"project_id": preferred_project, "state": state}
        if strict_preferred:
            return None

    candidates: List[Dict[str, Any]] = []
    for project_id, state, state_file in iter_project_states(projects_dir):
        if is_resumable_project_state(state):
            candidates.append({
                "project_id": project_id,
                "state": state,
                "state_file": state_file,
                "updated_at": state.get("updated_at") or "",
            })
    if not candidates:
        return None
    candidates.sort(key=lambda item: item["updated_at"], reverse=True)
    return candidates[0]


# ---------------------------------------------------------------------------
# Feedback helpers
# ---------------------------------------------------------------------------

def add_to_watchlist(scheduler_state: Dict[str, Any], project_id: str, reason: str = "") -> None:
    watchlist = scheduler_state.get("watchlist_projects") or []
    if not any((w.get("id") if isinstance(w, dict) else w) == project_id for w in watchlist):
        watchlist.append({"id": project_id, "reason": reason, "added_at": utc_now_iso()})
    scheduler_state["watchlist_projects"] = watchlist


def add_to_human_review_pending(
    scheduler_state: Dict[str, Any], project_id: str, finding_id: str = ""
) -> None:
    pending = scheduler_state.get("human_review_pending") or []
    if not any(
        (p.get("project_id") if isinstance(p, dict) else p) == project_id
        for p in pending
    ):
        pending.append({
            "project_id": project_id,
            "finding_id": finding_id,
            "added_at": utc_now_iso(),
        })
    scheduler_state["human_review_pending"] = pending


def remove_from_human_review_pending(scheduler_state: Dict[str, Any], project_id: str) -> None:
    scheduler_state["human_review_pending"] = [
        p for p in (scheduler_state.get("human_review_pending") or [])
        if (p.get("project_id") if isinstance(p, dict) else p) != project_id
    ]


def update_scheduler_after_project(
    scheduler_path: Path,
    project_id: str,
    exit_reason: str,
    confirmed: int = 0,
    false_positives: int = 0,
    hypotheses_total: int = 0,
    mode: str = MODE_FULL_P0,
    pending_human_review: bool = False,
    watchlist_add: bool = False,
    watchlist_reason: str = "",
) -> Dict[str, Any]:
    """Record project outcome in scheduler state; return updated state.

    Call after each project's P0 run completes. Can also be called via CLI:
        python3 scripts/orchestrator.py update --project <id> --exit-reason <reason> \\
            --confirmed 0 --hypotheses 15
    """
    state = load_scheduler_state(scheduler_path)

    # Move current project to completed
    if project_id:
        completed = state.get("completed_projects") or []
        already = any(e.get("id") == project_id for e in completed if isinstance(e, dict))
        if not already:
            completed.insert(0, {
                "id": project_id,
                "status": "human_review_pending" if pending_human_review else "closed",
                "mode": mode,
                "hypotheses_total": hypotheses_total,
                "confirmed": confirmed,
                "false_positives": false_positives,
                "exit_reason": exit_reason,
                "closed_at": utc_now_iso()[:10],
            })
        state["completed_projects"] = completed

    # Exit reasons that do NOT count against consecutive_zero_findings
    _NON_ZERO_REASONS = {"light_scan_no_upgrade", "gate_passed_but_no_strong_attack_surface"}

    # Update consecutive_zero_findings
    if pending_human_review or confirmed > 0:
        state["consecutive_zero_findings"] = 0
    elif exit_reason in _NON_ZERO_REASONS:
        pass  # watchlist exits don't penalise the counter
    elif confirmed == 0:
        state["consecutive_zero_findings"] = (state.get("consecutive_zero_findings") or 0) + 1

    # Clear current project if it matches
    if state.get("current_project") == project_id:
        state["current_project"] = None
        state["active_project_budget"] = None
    # Also remove from queue and queue_details if present
    state["project_queue"] = [p for p in state.get("project_queue") or [] if p != project_id]
    state["queue_details"] = [d for d in state.get("queue_details") or []
                               if isinstance(d, dict) and d.get("id") != project_id]

    # Handle human review parking
    if pending_human_review:
        add_to_human_review_pending(state, project_id)
    else:
        remove_from_human_review_pending(state, project_id)

    # Watchlist
    if watchlist_add:
        add_to_watchlist(state, project_id, watchlist_reason)

    state["total_runs"] = (state.get("total_runs") or 0) + 1
    state["last_run"] = utc_now_iso()
    save_scheduler_state(scheduler_path, state)
    return state


# ---------------------------------------------------------------------------
# Main run planner
# ---------------------------------------------------------------------------

def determine_run_plan(
    root: Path,
    project: str = "",
    phase: str = "",
    resume: bool = False,
    no_resume: bool = False,
    target_count: int = 0,
) -> Dict[str, Any]:
    projects_dir = root / "projects"
    scheduler_path = root / "config" / "scheduler-state.json"
    scheduler_state = load_scheduler_state(scheduler_path)

    if target_count > 0:
        scheduler_state["target_count"] = target_count
    effective_target_count = scheduler_state.get("target_count") or DEFAULT_TARGET_COUNT

    # ── Resume mode ──────────────────────────────────────────────────────────
    if resume:
        resumable = find_resumable_project(
            projects_dir,
            project or scheduler_state.get("current_project") or "",
            strict_preferred=bool(project),
        )
        if not resumable:
            raise ValueError("No resumable project state found.")
        project_id = resumable["project_id"]
        proj_state = resumable["state"]
        mode = proj_state.get("execution_mode") or MODE_FULL_P0
        budget = proj_state.get("budget") or DEFAULT_BUDGET[mode]
        scheduler_state["current_project"] = project_id
        scheduler_state["last_run"] = utc_now_iso()
        save_scheduler_state(scheduler_path, scheduler_state)
        return {
            "project_id": project_id,
            "phase": phase or proj_state.get("current_phase") or "",
            "mode": mode,
            "resume": True,
            "prompt": build_prompt(project_id, phase=phase, resume=True),
            "source": "resume",
        }

    # ── Explicit project ──────────────────────────────────────────────────────
    if project:
        project_id = slugify_project_name(project)
        mode = normalize_exec_mode(phase) if phase in {MODE_LIGHT_SCAN, "light_scan", "轻量扫描"} else MODE_FULL_P0
        budget = DEFAULT_BUDGET[mode]
        initialize_project_state(
            projects_dir,
            project_id,
            phase="P2" if phase == "P2" else "P1",
            step="P2.1" if phase == "P2" else "P1.2",
            force_reset=True,
            mode=mode,
            max_hours=budget["max_hours"],
            max_hypotheses=budget["max_hypotheses"],
        )
        scheduler_state["current_project"] = project_id
        scheduler_state["active_project_budget"] = {
            "mode": mode, **budget,
        }
        scheduler_state["last_run"] = utc_now_iso()
        save_scheduler_state(scheduler_path, scheduler_state)
        return {
            "project_id": project_id,
            "phase": phase or "P1.2",
            "mode": mode,
            "resume": False,
            "prompt": build_prompt(project_id, phase=phase, mode=mode,
                                   max_hours=budget["max_hours"],
                                   max_hypotheses=budget["max_hypotheses"]),
            "source": "explicit-project",
        }

    # ── Auto-resume in-progress project ──────────────────────────────────────
    if not no_resume:
        resumable = find_resumable_project(projects_dir, scheduler_state.get("current_project") or "")
        if resumable:
            project_id = resumable["project_id"]
            proj_state = resumable["state"]
            mode = proj_state.get("execution_mode") or MODE_FULL_P0
            scheduler_state["current_project"] = project_id
            scheduler_state["last_run"] = utc_now_iso()
            save_scheduler_state(scheduler_path, scheduler_state)
            return {
                "project_id": project_id,
                "phase": proj_state.get("current_phase") or "",
                "mode": mode,
                "resume": True,
                "prompt": build_prompt(project_id, resume=True),
                "source": "active-project",
            }

    # ── Drain explicit queue ──────────────────────────────────────────────────
    completed_ids = completed_project_ids(scheduler_state)
    queue = [
        pid for pid in scheduler_state.get("project_queue", [])
        if pid not in completed_ids
    ]
    if queue:
        project_id = queue.pop(0)
        # Look up per-project budget from queue_details (preserves budgets set at selection time)
        details_map = {
            d["id"]: d for d in (scheduler_state.get("queue_details") or [])
            if isinstance(d, dict) and d.get("id")
        }
        detail = details_map.get(project_id, {})
        mode = detail.get("mode") or MODE_FULL_P0
        max_hours = detail.get("max_hours") or DEFAULT_BUDGET[mode]["max_hours"]
        max_hypotheses = detail.get("max_hypotheses") or DEFAULT_BUDGET[mode]["max_hypotheses"]
        initialize_project_state(projects_dir, project_id, force_reset=True,
                                  mode=mode, max_hours=max_hours, max_hypotheses=max_hypotheses)
        # Remove consumed project from queue_details
        updated_details = [d for d in (scheduler_state.get("queue_details") or [])
                           if isinstance(d, dict) and d.get("id") != project_id]
        scheduler_state["current_project"] = project_id
        scheduler_state["project_queue"] = queue
        scheduler_state["queue_details"] = updated_details
        scheduler_state["active_project_budget"] = {
            "mode": mode, "max_hours": max_hours, "max_hypotheses": max_hypotheses,
        }
        scheduler_state["last_run"] = utc_now_iso()
        save_scheduler_state(scheduler_path, scheduler_state)
        return {
            "project_id": project_id,
            "phase": "P1.2" if mode == MODE_FULL_P0 else "light_scan",
            "mode": mode,
            "resume": False,
            "prompt": build_prompt(project_id, mode=mode, max_hours=max_hours, max_hypotheses=max_hypotheses),
            "source": "scheduler-queue",
        }

    # ── Pick from selection files ─────────────────────────────────────────────
    batch_path = projects_dir / "selection-scorecard-batch.md"
    selection_result_path = projects_dir / "selection-result.md"
    choice: Optional[Dict[str, Any]] = None
    if batch_path.exists():
        choice = pick_next_project_from_batch(batch_path.read_text(encoding="utf-8"), scheduler_state)
    if not choice and selection_result_path.exists():
        choice = pick_next_project_from_selection_result(
            selection_result_path.read_text(encoding="utf-8"), scheduler_state
        )
    if not choice:
        raise ValueError("No candidate project available in selection files.")

    project_id = choice["project_id"]
    mode = choice.get("mode") or MODE_FULL_P0
    max_hours = choice.get("max_hours") or DEFAULT_BUDGET[mode]["max_hours"]
    max_hypotheses = choice.get("max_hypotheses") or DEFAULT_BUDGET[mode]["max_hypotheses"]

    initialize_project_state(
        projects_dir, project_id, force_reset=True,
        mode=mode, max_hours=max_hours, max_hypotheses=max_hypotheses,
    )

    # Build queue for remaining candidates (up to target_count - 1)
    remaining: List[str] = []
    remaining_details: List[Dict[str, Any]] = []
    blocked_after = blocked_project_ids(scheduler_state)
    blocked_after.add(project_id)

    if choice.get("_ordered_candidates"):
        for c in choice["_ordered_candidates"][1:effective_target_count]:
            if c["project_id"] not in blocked_after and c["project_id"] not in remaining:
                remaining.append(c["project_id"])
                remaining_details.append({
                    "id": c["project_id"],
                    "mode": c.get("mode") or MODE_FULL_P0,
                    "max_hours": c.get("max_hours") or DEFAULT_BUDGET[c.get("mode") or MODE_FULL_P0]["max_hours"],
                    "max_hypotheses": c.get("max_hypotheses") or DEFAULT_BUDGET[c.get("mode") or MODE_FULL_P0]["max_hypotheses"],
                })
    elif batch_path.exists():
        rows = parse_markdown_table(batch_path.read_text(encoding="utf-8"))
        for row in rows:
            action = row.get("建议动作", "")
            if action not in {"轻量扫描", "完整 P0"}:
                continue
            slug = re.sub(r"[^a-z0-9]+", "-", (row.get("项目") or "").lower()).strip("-")
            candidate_id = canonical_project_id(slug)
            if candidate_id and candidate_id not in blocked_after and candidate_id not in remaining:
                r_mode = normalize_exec_mode(action)
                remaining.append(candidate_id)
                remaining_details.append({
                    "id": candidate_id,
                    "mode": r_mode,
                    "max_hours": _parse_int(row.get("max_hours"), DEFAULT_BUDGET[r_mode]["max_hours"]),
                    "max_hypotheses": _parse_int(row.get("max_hypotheses"), DEFAULT_BUDGET[r_mode]["max_hypotheses"]),
                })
                if len(remaining) >= effective_target_count - 1:
                    break
    elif selection_result_path.exists() and choice.get("source", "").startswith("selection-result"):
        sel_content = selection_result_path.read_text(encoding="utf-8")
        ordered = _selection_result_ordered_candidates(sel_content, blocked_after, max_n=effective_target_count)
        for c in ordered:
            if c["project_id"] != project_id and len(remaining) < effective_target_count - 1:
                remaining.append(c["project_id"])
                remaining_details.append({
                    "id": c["project_id"],
                    "mode": c.get("mode") or MODE_FULL_P0,
                    "max_hours": c.get("max_hours") or DEFAULT_BUDGET[c.get("mode") or MODE_FULL_P0]["max_hours"],
                    "max_hypotheses": c.get("max_hypotheses") or DEFAULT_BUDGET[c.get("mode") or MODE_FULL_P0]["max_hypotheses"],
                })

    # Record selection snapshot
    snapshot = {
        "project_id": project_id,
        "mode": mode,
        "source": choice.get("source"),
        "queue": remaining,
        "snapshotted_at": utc_now_iso(),
    }

    scheduler_state["current_project"] = project_id
    scheduler_state["project_queue"] = remaining
    scheduler_state["queue_details"] = remaining_details
    scheduler_state["active_project_budget"] = {
        "mode": mode,
        "max_hours": max_hours,
        "max_hypotheses": max_hypotheses,
    }
    scheduler_state["selection_snapshot"] = snapshot
    scheduler_state["last_run"] = utc_now_iso()
    save_scheduler_state(scheduler_path, scheduler_state)

    return {
        "project_id": project_id,
        "phase": "P1.2" if mode == MODE_FULL_P0 else "light_scan",
        "mode": mode,
        "resume": False,
        "prompt": build_prompt(project_id, mode=mode, max_hours=max_hours, max_hypotheses=max_hypotheses),
        "source": choice["source"],
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cmd_plan(args: argparse.Namespace) -> int:
    plan = determine_run_plan(
        Path(args.root),
        project=args.project,
        phase=args.phase,
        resume=args.resume,
        no_resume=args.no_resume,
        target_count=args.target_count or 0,
    )
    print(json.dumps(plan, ensure_ascii=False))
    return 0


def _cmd_update(args: argparse.Namespace) -> int:
    """Record a project outcome and update scheduler state."""
    root = Path(args.root)
    scheduler_path = root / "config" / "scheduler-state.json"
    if not args.project:
        print("Error: --project is required for update command")
        return 1
    state = update_scheduler_after_project(
        scheduler_path=scheduler_path,
        project_id=args.project,
        exit_reason=args.exit_reason or "closed",
        confirmed=args.confirmed or 0,
        false_positives=args.false_positives or 0,
        hypotheses_total=args.hypotheses or 0,
        mode=args.mode or MODE_FULL_P0,
        pending_human_review=args.pending_human_review,
        watchlist_add=args.watchlist,
        watchlist_reason=args.watchlist_reason or "",
    )
    print(json.dumps({
        "updated": True,
        "project_id": args.project,
        "consecutive_zero_findings": state.get("consecutive_zero_findings"),
        "human_review_pending_count": len(state.get("human_review_pending") or []),
        "watchlist_count": len(state.get("watchlist_projects") or []),
    }, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Profit-first serial scheduler for bug hunter workflow.")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]), help="Workspace root")

    sub = parser.add_subparsers(dest="command")

    # plan subcommand
    plan_p = sub.add_parser("plan", help="Determine next project to run and output prompt")
    plan_p.add_argument("--project", default="", help="Explicit project id or name")
    plan_p.add_argument("--phase", default="", help="Optional phase hint")
    plan_p.add_argument("--resume", action="store_true", help="Resume from state.json")
    plan_p.add_argument("--no-resume", action="store_true", dest="no_resume",
                        help="Skip resumable; use queue or selection files")
    plan_p.add_argument("--target-count", type=int, default=0, dest="target_count",
                        help=f"How many projects to queue (default {DEFAULT_TARGET_COUNT})")

    # update subcommand
    update_p = sub.add_parser("update", help="Record project outcome in scheduler state")
    update_p.add_argument("--project", required=True, help="Project id")
    update_p.add_argument("--exit-reason", default="closed", dest="exit_reason")
    update_p.add_argument("--confirmed", type=int, default=0, help="Confirmed findings count")
    update_p.add_argument("--false-positives", type=int, default=0, dest="false_positives")
    update_p.add_argument("--hypotheses", type=int, default=0, help="Total hypotheses verified")
    update_p.add_argument("--mode", default=MODE_FULL_P0, help="Execution mode used")
    update_p.add_argument("--pending-human-review", action="store_true", dest="pending_human_review")
    update_p.add_argument("--watchlist", action="store_true", help="Add to watchlist")
    update_p.add_argument("--watchlist-reason", default="", dest="watchlist_reason")

    args = parser.parse_args()

    if args.command == "plan":
        return _cmd_plan(args)
    if args.command == "update":
        return _cmd_update(args)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
