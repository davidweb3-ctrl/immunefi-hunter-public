import json
import tempfile
import unittest
from pathlib import Path

from scripts.orchestrator import (
    determine_run_plan,
    is_resumable_project_state,
    load_scheduler_state,
    pick_next_project_from_batch,
    save_scheduler_state,
)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class OrchestratorTests(unittest.TestCase):
    def test_pick_next_project_skips_completed_and_closed(self) -> None:
        batch_content = """# 候选项目批量筛选总表

| 项目 | Immunefi URL | 链 | 赏金上限 | 强信号数 | 弱信号数 | 反信号数 | 正式总分 | 层级 | 建议动作 | 备注 |
|------|--------------|----|----------|----------|----------|----------|----------|------|----------|------|
| Stargate | https://immunefi.com/bug-bounty/stargate/information/ | multi | $10M | 2 | 4 | 1 | 78 | Tier 1 | 轻量扫描 | next |
| LayerZero | https://immunefi.com/bug-bounty/layerzero/information/ | multi | $15M | 2 | 4 | 1 | 69 | Tier 2 | 轻量扫描 | later |
| Olympus | https://immunefi.com/bug-bounty/olympus/ | multi | $3.3M | 2 | 3 | 1 | 66 | Tier 2 | 仅跟踪更新 | skip |
"""
        scheduler_state = {
            "completed_projects": [
                {"id": "stargate", "status": "closed"},
            ]
        }

        next_project = pick_next_project_from_batch(batch_content, scheduler_state)

        self.assertEqual(next_project["project_id"], "layerzero")
        self.assertEqual(next_project["source"], "selection-scorecard-batch")

    def test_determine_run_plan_prefers_resume_for_in_progress_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            write_json(
                root / "config" / "scheduler-state.json",
                {
                    "current_project": "stargate",
                    "project_queue": [],
                    "completed_projects": [],
                },
            )
            write_json(
                root / "projects" / "stargate" / "state.json",
                {
                    "project_id": "stargate",
                    "current_phase": "P1",
                    "current_step": "P1.3",
                    "pending_human_review": False,
                    "exit_reason": None,
                },
            )
            (root / "projects" / "selection-scorecard-batch.md").write_text("", encoding="utf-8")

            plan = determine_run_plan(root)

            self.assertEqual(plan["project_id"], "stargate")
            self.assertTrue(plan["resume"])
            self.assertIn("从断点继续执行", plan["prompt"])

    def test_determine_run_plan_selects_new_project_and_updates_scheduler(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            write_json(
                root / "config" / "scheduler-state.json",
                {
                    "current_project": None,
                    "project_queue": [],
                    "completed_projects": [
                        {"id": "compound", "status": "closed"},
                    ],
                },
            )
            (root / "projects").mkdir(parents=True, exist_ok=True)
            (root / "projects" / "selection-scorecard-batch.md").write_text(
                """# 候选项目批量筛选总表

| 项目 | Immunefi URL | 链 | 赏金上限 | 强信号数 | 弱信号数 | 反信号数 | 正式总分 | 层级 | 建议动作 | 备注 |
|------|--------------|----|----------|----------|----------|----------|----------|------|----------|------|
| Stargate | https://immunefi.com/bug-bounty/stargate/information/ | multi | $10M | 2 | 4 | 1 | 78 | Tier 1 | 轻量扫描 | next |
| LayerZero | https://immunefi.com/bug-bounty/layerzero/information/ | multi | $15M | 2 | 4 | 1 | 69 | Tier 2 | 轻量扫描 | later |
""",
                encoding="utf-8",
            )

            plan = determine_run_plan(root)
            updated = load_scheduler_state(root / "config" / "scheduler-state.json")

            self.assertEqual(plan["project_id"], "stargate")
            self.assertFalse(plan["resume"])
            self.assertEqual(updated["current_project"], "stargate")
            self.assertEqual(updated["project_queue"], ["layerzero"])

    def test_save_scheduler_state_writes_pretty_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "config" / "scheduler-state.json"
            save_scheduler_state(path, {"current_project": "stargate"})
            content = path.read_text(encoding="utf-8")

            self.assertIn('\n  "current_project": "stargate"\n', content)

    def test_determine_run_plan_consumes_existing_queue_before_reparsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            write_json(
                root / "config" / "scheduler-state.json",
                {
                    "current_project": None,
                    "project_queue": ["layerzero", "olympus"],
                    "completed_projects": [{"id": "stargate", "status": "closed"}],
                },
            )
            (root / "projects").mkdir(parents=True, exist_ok=True)
            (root / "projects" / "selection-scorecard-batch.md").write_text("", encoding="utf-8")

            plan = determine_run_plan(root)
            updated = load_scheduler_state(root / "config" / "scheduler-state.json")

            self.assertEqual(plan["project_id"], "layerzero")
            self.assertEqual(updated["current_project"], "layerzero")
            self.assertEqual(updated["project_queue"], ["olympus"])

    def test_resume_with_explicit_project_does_not_fall_back_to_other_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            write_json(
                root / "config" / "scheduler-state.json",
                {
                    "current_project": "compound",
                    "project_queue": [],
                    "completed_projects": [],
                },
            )
            write_json(
                root / "projects" / "compound" / "state.json",
                {
                    "project_id": "compound",
                    "current_phase": "done",
                    "current_step": "done",
                    "pending_human_review": False,
                    "exit_reason": "all_hypotheses_verified_no_submittable",
                },
            )
            write_json(
                root / "projects" / "stargate" / "state.json",
                {
                    "project_id": "stargate",
                    "current_phase": "P1",
                    "current_step": "P1.3",
                    "pending_human_review": False,
                    "exit_reason": None,
                },
            )
            (root / "projects" / "selection-scorecard-batch.md").write_text("", encoding="utf-8")

            with self.assertRaises(ValueError):
                determine_run_plan(root, project="compound", resume=True)

    def test_explicit_project_reinitializes_existing_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            write_json(root / "config" / "scheduler-state.json", DEFAULT_SCHEDULER_STATE())
            write_json(
                root / "projects" / "stargate" / "state.json",
                {
                    "project_id": "stargate",
                    "current_phase": "done",
                    "current_step": "done",
                    "steps_completed": ["P1.2", "P1.3"],
                    "gate_review": {"status": "PASS", "passed": 8, "total": 8, "retries": 0},
                    "hypotheses": {"total": 4, "current": None, "verified": 4, "confirmed": 0, "failed": 4, "remaining": 0},
                    "findings": ["old"],
                    "external_submissions": [],
                    "pending_human_review": False,
                    "exit_reason": "all_hypotheses_verified_no_submittable",
                },
            )

            determine_run_plan(root, project="stargate")
            refreshed = json.loads((root / "projects" / "stargate" / "state.json").read_text(encoding="utf-8"))

            self.assertEqual(refreshed["current_step"], "P1.2")
            self.assertEqual(refreshed["steps_completed"], [])
            self.assertEqual(refreshed["findings"], [])
            self.assertIsNone(refreshed["exit_reason"])

    def test_non_terminal_exit_reason_can_still_resume(self) -> None:
        state = {
            "project_id": "stargate",
            "current_phase": "P2",
            "current_step": "P2.3",
            "pending_human_review": False,
            "exit_reason": "paused_after_compile_errors",
        }

        self.assertTrue(is_resumable_project_state(state))

    def test_queue_selection_resets_stale_terminal_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            write_json(
                root / "config" / "scheduler-state.json",
                {
                    "current_project": None,
                    "project_queue": ["stargate"],
                    "completed_projects": [],
                },
            )
            write_json(
                root / "projects" / "stargate" / "state.json",
                {
                    "project_id": "stargate",
                    "current_phase": "done",
                    "current_step": "done",
                    "steps_completed": ["P1.2"],
                    "gate_review": {"status": "PASS", "passed": 8, "total": 8, "retries": 0},
                    "hypotheses": {"total": 1, "current": None, "verified": 1, "confirmed": 0, "failed": 1, "remaining": 0},
                    "findings": ["old"],
                    "external_submissions": [],
                    "pending_human_review": False,
                    "exit_reason": "all_hypotheses_verified_no_submittable",
                },
            )
            (root / "projects" / "selection-scorecard-batch.md").write_text("", encoding="utf-8")

            plan = determine_run_plan(root)
            refreshed = json.loads((root / "projects" / "stargate" / "state.json").read_text(encoding="utf-8"))

            self.assertEqual(plan["project_id"], "stargate")
            self.assertEqual(refreshed["current_step"], "P1.2")
            self.assertEqual(refreshed["steps_completed"], [])
            self.assertIsNone(refreshed["exit_reason"])


def DEFAULT_SCHEDULER_STATE() -> dict:
    return {
        "current_project": None,
        "project_queue": [],
        "completed_projects": [],
    }


if __name__ == "__main__":
    unittest.main()
