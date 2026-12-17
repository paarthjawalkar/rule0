"""Unit tests for core.train_sweep config-driven rolling integration sweep."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from core.train_sweep import CommandResult, TrainSweepError, run_sweep


class TestTrainSweep(unittest.TestCase):
    def test_rejects_main_base_and_mark_integrated_without_push(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(TrainSweepError):
                run_sweep(prs=[10], base="main", repo_dir=Path(td))
            with self.assertRaises(TrainSweepError):
                run_sweep(prs=[10], base="integrate/train", mark_integrated=[5], push=False, repo_dir=Path(td))

    def test_dry_run_and_dirty_tree_fail_closed(self) -> None:
        def dirty_runner(cmd, cwd, env):
            if cmd[:2] == ["git", "status"]:
                return CommandResult(0, stdout=" M src/foo.py\n")
            return CommandResult(0)

        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(TrainSweepError) as ctx:
                run_sweep(prs=[12], base="integrate/train", repo_dir=Path(td), runner=dirty_runner)
            self.assertIn("dirty", str(ctx.exception).lower())

        def clean_runner(cmd, cwd, env):
            if cmd[:2] == ["git", "status"]:
                return CommandResult(0, stdout="")
            if cmd[:3] == ["git", "rev-parse", "--verify"] and cmd[3] == "origin/integrate/train":
                return CommandResult(0, stdout="abc1234\n")
            if cmd[:3] == ["git", "rev-list", "--count"]:
                return CommandResult(0, stdout="0\n")
            if cmd[:2] == ["git", "show-ref"]:
                return CommandResult(1)
            if cmd[:2] == ["git", "log"]:
                return CommandResult(0, stdout="Merge PR #1 into integrate/train\n")
            return CommandResult(0)

        with tempfile.TemporaryDirectory() as td:
            res = run_sweep(prs=[12, 13], base="integrate/train", dry_run=True, drift_cap_prs=3, repo_dir=Path(td), runner=clean_runner)
            self.assertEqual(res["status"], "dry_run")
            self.assertEqual(res["prs_ahead_of_main"], 3)
            self.assertTrue(res["drift_cap_reached"])

    def test_full_sweep_rolls_back_on_rule0_failure(self) -> None:
        calls = []

        def runner(cmd, cwd, env):
            calls.append(list(cmd))
            if cmd[:2] == ["git", "status"]:
                return CommandResult(0, stdout="")
            if cmd[:3] == ["git", "rev-parse", "--verify"] and cmd[3] == "origin/integrate/train":
                return CommandResult(0, stdout="base111\n")
            if cmd[:3] == ["git", "rev-list", "--count"]:
                return CommandResult(0, stdout="0\n")
            if cmd[:2] == ["git", "show-ref"]:
                return CommandResult(1)
            if cmd[:2] == ["git", "log"]:
                return CommandResult(0, stdout="")
            if cmd[:2] == ["git", "rev-parse"] and cmd[2] == "HEAD":
                return CommandResult(0, stdout="merged222\n")
            if any("rule0_guard.py" in str(x) for x in cmd):
                return CommandResult(1, stdout="VIOLATION: bad except\n")
            return CommandResult(0)

        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(TrainSweepError) as ctx:
                run_sweep(prs=[42], base="integrate/train", skip_retarget=True, repo_dir=Path(td), runner=runner)
            self.assertEqual(ctx.exception.details["rolled_back_to"], "base111")
            self.assertTrue(any(c == ["git", "reset", "--hard", "base111"] for c in calls))


if __name__ == "__main__":
    unittest.main()
