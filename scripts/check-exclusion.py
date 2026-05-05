#!/usr/bin/env python3
"""Hard-exclusion checker for the high-hit-rate project selector.

Usage
-----
# Check a single project interactively
python3 scripts/check-exclusion.py --project "ProtocolA" --audit-count 5 \
    --latest-audit-months-ago 2 --code-change-days 180 \
    --total-paid-usd 3000000 --new-module false

# Batch check via JSON lines (one project per line)
echo '{"name":"ProtocolA","audit_count":5,"latest_audit_months_ago":2,"code_change_days":180,"total_paid_usd":3000000,"new_module":false}' \
  | python3 scripts/check-exclusion.py --stdin

# Check all projects.csv entries with defaults
python3 scripts/check-exclusion.py --csv projects/projects.csv

Output
------
JSON to stdout:
  {
    "project": "ProtocolA",
    "excluded": true,
    "rule": "E1",
    "reason": "老蓝筹 + 多轮深度审计",
    "recommended_mode": "watch"
  }
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

KNOWN_BLUE_CHIPS = {
    "aave", "compound", "uniswap", "makerdao", "sky", "curve",
    "balancer", "yearn", "convex", "frax", "lido", "synthetix",
    "chainlink", "dydx", "gmx", "perpetual-protocol",
}

EXCLUSION_REQUIRED_FIELDS = {
    "audit_count", "latest_audit_months_ago", "code_change_days",
    "total_paid_usd", "new_module", "known_issues_count",
    "core_age_years", "no_new_module_months",
}


def parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).lower() in {"1", "true", "yes", "y"}


def check_exclusion(project: Dict[str, Any], completed_ids: set[str]) -> Dict[str, Any]:
    """Return exclusion verdict for a single project dict.

    Expected keys (all optional, conservative defaults used when absent):
        name                    str
        audit_count             int   (number of distinct audit firms)
        latest_audit_months_ago int   (months since most recent audit)
        code_change_days        int   (days since last structural code change)
        total_paid_usd          float
        new_module              bool  (new module added recently)
        new_on_immunefi_months  int   (months since Immunefi program launch)
        known_issues_count      int   (number of known issues / OOS entries)
        core_age_years          float (years since core contract deployed)
        no_new_module_months    int   (months without a new module)
    """
    name = (project.get("name") or "").strip()
    slug = name.lower().replace(" ", "-").replace("_", "-")

    # --- E5: Already completed ---
    if slug in completed_ids or name.lower() in completed_ids:
        return _excluded(name, "E5", "已完成项目", "watch")

    # Warn about missing metadata fields (Y3)
    present_keys = set(project.keys())
    missing = EXCLUSION_REQUIRED_FIELDS - present_keys
    warn_limited = bool(missing)

    audit_count = int(project.get("audit_count") or 0)
    latest_audit_months_ago = int(project.get("latest_audit_months_ago") or 99)
    code_change_days = int(project.get("code_change_days") or 365)
    total_paid_usd = float(project.get("total_paid_usd") or 0)
    new_module = parse_bool(project.get("new_module") or False)
    new_on_immunefi_months = int(project.get("new_on_immunefi_months") or 36)
    known_issues_count = int(project.get("known_issues_count") or 0)
    core_age_years = float(project.get("core_age_years") or 0)
    no_new_module_months = int(project.get("no_new_module_months") or 0)

    # --- E1: 老蓝筹 + 多轮深度审计 ---
    if (
        audit_count >= 3
        and latest_audit_months_ago <= 6
        and code_change_days >= 90
        and not new_module
    ):
        return _excluded(name, "E1", "≥3 家审计 + 近期已覆盖 + 无结构变更", "watch")

    # --- E2: 核心代码长期冻结 ---
    if (
        core_age_years >= 2
        and no_new_module_months >= 12
        and code_change_days >= 180
    ):
        return _excluded(name, "E2", "核心合约 ≥2 年 + 12 个月无新模块", "watch")

    # --- E3: Known Issues 封死攻击面 ---
    if (
        known_issues_count >= 10
        and code_change_days >= 90
        and not new_module
    ):
        return _excluded(name, "E3", f"known issues {known_issues_count} 条 + 无新代码", "watch")

    # --- E4: 已挖透信号 ---
    if (
        total_paid_usd >= 2_000_000
        and code_change_days >= 180
        and not new_module
    ):
        return _excluded(
            name, "E4",
            f"total_paid ${total_paid_usd:,.0f} + 6 个月无重大版本更新",
            "watch",
        )

    # --- E6: Known blue-chip with no fresh signal ---
    if slug in KNOWN_BLUE_CHIPS and code_change_days >= 90 and not new_module:
        return _excluded(name, "E6", "已知老蓝筹协议 + 无近期新代码", "watch")

    result: Dict[str, Any] = {
        "project": name,
        "excluded": False,
        "rule": None,
        "reason": None,
        "recommended_mode": None,
        "provisional_hint": _provisional_hint(
            audit_count, latest_audit_months_ago, code_change_days,
            new_module, new_on_immunefi_months,
        ),
    }
    if warn_limited:
        result["warning"] = f"缺少字段 {sorted(missing)}，使用保守默认值，排除判定可能不准确"
    return result


def _excluded(name: str, rule: str, reason: str, mode: str) -> Dict[str, Any]:
    return {
        "project": name,
        "excluded": True,
        "rule": rule,
        "reason": reason,
        "recommended_mode": mode,
    }


def _provisional_hint(
    audit_count: int,
    latest_audit_months_ago: int,
    code_change_days: int,
    new_module: bool,
    new_on_immunefi_months: int,
) -> str:
    """Heuristic hint before full scoring — not authoritative.

    The actual recommended_mode is determined by the 100-point scoring
    in P1-high-hit-selector.md. This hint is for quick triage only.
    """
    if new_module or new_on_immunefi_months <= 3:
        return "full_p0"
    if audit_count <= 1 and code_change_days <= 60:
        return "full_p0"
    if code_change_days <= 30:
        return "full_p0"
    if code_change_days <= 90 or latest_audit_months_ago >= 6:
        return "light_scan"
    return "watch"


# ---------------------------------------------------------------------------
# Completed project IDs from scheduler state
# ---------------------------------------------------------------------------

def load_completed_ids(root: Path) -> set[str]:
    scheduler_path = root / "config" / "scheduler-state.json"
    if not scheduler_path.exists():
        return set()
    try:
        data = json.loads(scheduler_path.read_text(encoding="utf-8"))
        return {e.get("id", "") for e in data.get("completed_projects", []) if e.get("id")}
    except Exception:
        return set()


# ---------------------------------------------------------------------------
# CSV batch processing
# ---------------------------------------------------------------------------

def process_csv(csv_path: Path, completed_ids: set[str]) -> List[Dict[str, Any]]:
    results = []
    with csv_path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            results.append(check_exclusion(dict(row), completed_ids))
    return results


def process_stdin(completed_ids: set[str]) -> List[Dict[str, Any]]:
    results = []
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            project = json.loads(line)
        except json.JSONDecodeError:
            sys.stderr.write(f"Skipping invalid JSON line: {line}\n")
            continue
        results.append(check_exclusion(project, completed_ids))
    return results


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    root = Path(__file__).resolve().parents[1]
    completed_ids = load_completed_ids(root)

    parser = argparse.ArgumentParser(
        description="Hard-exclusion checker for Immunefi project selection."
    )
    parser.add_argument("--project", default="", help="Project name")
    parser.add_argument("--audit-count", type=int, default=0, dest="audit_count")
    parser.add_argument("--latest-audit-months-ago", type=int, default=99, dest="latest_audit_months_ago")
    parser.add_argument("--code-change-days", type=int, default=365, dest="code_change_days")
    parser.add_argument("--total-paid-usd", type=float, default=0, dest="total_paid_usd")
    parser.add_argument("--new-module", type=str, default="false", dest="new_module")
    parser.add_argument("--new-on-immunefi-months", type=int, default=36, dest="new_on_immunefi_months")
    parser.add_argument("--known-issues-count", type=int, default=0, dest="known_issues_count")
    parser.add_argument("--core-age-years", type=float, default=0, dest="core_age_years")
    parser.add_argument("--no-new-module-months", type=int, default=0, dest="no_new_module_months")
    parser.add_argument("--stdin", action="store_true", help="Read JSON lines from stdin")
    parser.add_argument("--csv", default="", help="Path to CSV file for batch check")
    parser.add_argument("--summary", action="store_true", help="Print summary table instead of JSON lines")
    args = parser.parse_args()

    if args.stdin:
        results = process_stdin(completed_ids)
    elif args.csv:
        results = process_csv(Path(args.csv), completed_ids)
    elif args.project:
        project = {
            "name": args.project,
            "audit_count": args.audit_count,
            "latest_audit_months_ago": args.latest_audit_months_ago,
            "code_change_days": args.code_change_days,
            "total_paid_usd": args.total_paid_usd,
            "new_module": args.new_module,
            "new_on_immunefi_months": args.new_on_immunefi_months,
            "known_issues_count": args.known_issues_count,
            "core_age_years": args.core_age_years,
            "no_new_module_months": args.no_new_module_months,
        }
        results = [check_exclusion(project, completed_ids)]
    else:
        parser.print_help()
        return 1

    if args.summary:
        print(f"\n{'项目':<25} {'排除':<6} {'规则':<12} {'模式/提示':<12} {'原因'}")
        print("-" * 90)
        for r in results:
            excluded_str = "✗ YES" if r["excluded"] else "✓ NO "
            mode_str = r.get("recommended_mode") or r.get("provisional_hint") or "-"
            reason_str = r.get("reason") or ""
            if r.get("warning"):
                reason_str += f" ⚠ {r['warning']}" if reason_str else f"⚠ {r['warning']}"
            print(
                f"{r['project']:<25} {excluded_str:<6} {(r.get('rule') or '-'):<12} "
                f"{mode_str:<12} {reason_str}"
            )
        excluded_count = sum(1 for r in results if r["excluded"])
        warned_count = sum(1 for r in results if r.get("warning"))
        print(f"\n总计：{len(results)} 个项目，{excluded_count} 个已排除，"
              f"{len(results) - excluded_count} 个进入评分"
              f"{f'，{warned_count} 个缺少元数据' if warned_count else ''}")
    else:
        for r in results:
            print(json.dumps(r, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
