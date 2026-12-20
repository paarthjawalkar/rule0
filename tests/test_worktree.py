"""Unit tests for rule0.worktree fail-closed audit, symlink safety, and teardown."""

from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import unittest

from rule0.worktree import apply_cleanup, collect_audit, safe_remove_tree


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


class TestWorktreeCleanup(unittest.TestCase):
    def test_safe_remove_tree_never_recurses_into_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            external = root / "external_mirror"
            external.mkdir()
            sentinel = external / "keep.txt"
            sentinel.write_text("precious", encoding="utf-8")

            orphan = root / "orphan_wt"
            (orphan / "data" / "dev").mkdir(parents=True)
            (orphan / "data" / "dev" / "media").symlink_to(external, target_is_directory=True)
            (orphan / ".env.local").write_text("PORT=8001\n", encoding="utf-8")

            safe_remove_tree(orphan)
            self.assertFalse(orphan.exists())
            self.assertTrue(sentinel.is_file())
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "precious")

    def test_audit_and_apply_removes_merged_clean_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            primary = base / "repo"
            primary.mkdir()
            _git(primary, "init", "-b", "main")
            _git(primary, "config", "user.email", "t@e.com")
            _git(primary, "config", "user.name", "T")
            (primary / "a.txt").write_text("1\n", encoding="utf-8")
            _git(primary, "add", "-A")
            _git(primary, "commit", "-m", "init")

            wt_root = base / "repo_worktrees"
            wt_root.mkdir()
            merged_wt = wt_root / "merged-feat"
            unmerged_wt = wt_root / "unmerged-feat"
            empty_orphan = wt_root / "empty-orphan"
            empty_orphan.mkdir()

            _git(primary, "worktree", "add", str(merged_wt), "-b", "feat/merged", "main")
            _git(primary, "worktree", "add", str(unmerged_wt), "-b", "feat/unmerged", "main")
            (unmerged_wt / "b.txt").write_text("2\n", encoding="utf-8")
            _git(unmerged_wt, "add", "-A")
            _git(unmerged_wt, "commit", "-m", "wip")

            audit = collect_audit(primary, orphan_roots=[wt_root], merge_target="main")
            self.assertEqual(len(audit["safe_merged_clean"]), 1)
            self.assertEqual(len(audit["unmerged"]), 1)
            self.assertEqual(len(audit["orphan_empty"]), 1)

            res = apply_cleanup(primary, audit, run_gc=False)
            self.assertEqual(res["errors"], [])
            self.assertFalse(merged_wt.exists())
            self.assertTrue(unmerged_wt.exists())
            self.assertFalse(empty_orphan.exists())
            self.assertIn("feat/merged", res["deleted_branches"])

    def test_submodule_worktree_dirty_blocks_and_clean_deinits_and_removes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            sub_origin = base / "sub_origin"
            sub_origin.mkdir()
            _git(sub_origin, "init", "-b", "main")
            _git(sub_origin, "config", "user.email", "t@e.com")
            _git(sub_origin, "config", "user.name", "T")
            (sub_origin / "lib.py").write_text("X = 1\n", encoding="utf-8")
            _git(sub_origin, "add", "-A")
            _git(sub_origin, "commit", "-m", "sub init")

            primary = base / "repo"
            primary.mkdir()
            _git(primary, "init", "-b", "main")
            _git(primary, "config", "user.email", "t@e.com")
            _git(primary, "config", "user.name", "T")
            (primary / "a.txt").write_text("1\n", encoding="utf-8")
            _git(primary, "add", "-A")
            _git(primary, "commit", "-m", "init")
            _git(primary, "-c", "protocol.file.allow=always", "submodule", "add", str(sub_origin), ".rule0")
            _git(primary, "commit", "-m", "add submodule")

            wt_root = base / "repo_worktrees"
            wt_root.mkdir()
            sub_wt = wt_root / "merged-with-sub"
            _git(primary, "worktree", "add", str(sub_wt), "-b", "feat/sub-merged", "main")
            _git(sub_wt, "-c", "protocol.file.allow=always", "submodule", "update", "--init", "--recursive")

            # Dirty file inside submodule MUST block cleanup fail-closed
            (sub_wt / ".rule0" / "dirty.txt").write_text("untracked\n", encoding="utf-8")
            audit_dirty = collect_audit(primary, orphan_roots=[wt_root], merge_target="main")
            self.assertEqual(len(audit_dirty["safe_merged_clean"]), 0)
            self.assertEqual(len(audit_dirty["merged_blocked"]), 1)

            # Remove dirty file -> now clean & merged, so apply_cleanup must deinit & remove cleanly
            (sub_wt / ".rule0" / "dirty.txt").unlink()
            audit_clean = collect_audit(primary, orphan_roots=[wt_root], merge_target="main")
            self.assertEqual(len(audit_clean["safe_merged_clean"]), 1)
            self.assertEqual(len(audit_clean["merged_blocked"]), 0)

            res = apply_cleanup(primary, audit_clean, run_gc=False)
            self.assertEqual(res["errors"], [])
            self.assertFalse(sub_wt.exists())
            self.assertIn("feat/sub-merged", res["deleted_branches"])

            # Regression test: removing a linked submodule worktree MUST preserve primary repo's
            # `.git/config` submodule registration (leading space in `git submodule status`, not `-`).
            sub_status = subprocess.run(
                ["git", "-C", str(primary), "submodule", "status"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            self.assertTrue(sub_status.startswith(" "), f"Primary submodule was unregistered: {sub_status!r}")

    def test_default_merge_target_honors_config_default_branch(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            bare = base / "remote.git"
            primary = base / "repo"
            subprocess.run(["git", "init", "--bare", "-b", "develop", str(bare)], check=True, capture_output=True)
            _git(base, "clone", str(bare), str(primary))
            _git(primary, "config", "user.email", "t@e.com")
            _git(primary, "config", "user.name", "T")
            (primary / ".agents").mkdir()
            (primary / ".agents" / "rule0.json").write_text(
                json.dumps({"schema_version": "1.0", "worktree": {"default_branch": "develop"}}),
                encoding="utf-8",
            )
            (primary / "a.txt").write_text("1\n", encoding="utf-8")
            _git(primary, "add", "-A")
            _git(primary, "commit", "-m", "init")
            _git(primary, "push", "-u", "origin", "develop")

            wt_root = base / "repo_worktrees"
            wt_root.mkdir()
            merged_wt = wt_root / "merged-dev"
            _git(primary, "worktree", "add", str(merged_wt), "-b", "feat/dev-merged", "develop")

            audit = collect_audit(primary, orphan_roots=[wt_root])
            self.assertEqual(len(audit["safe_merged_clean"]), 1)
            self.assertEqual(audit["safe_merged_clean"][0]["branch"], "feat/dev-merged")

    def test_bootstrap_repo_root_overrides_workspace_paths_and_format_plain(self) -> None:
        import io
        import json
        from unittest.mock import patch
        from rule0 import bootstrap as bs

        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            repo_a = base / "repo_a"
            repo_b = base / "repo_b"
            for r, name in ((repo_a, "repo-a"), (repo_b, "repo-b")):
                r.mkdir()
                _git(r, "init", "-b", "main")
                _git(r, "config", "user.email", "t@e.com")
                _git(r, "config", "user.name", "T")
                (r / ".agents").mkdir()
                (r / ".agents" / "rule0.json").write_text(
                    json.dumps({"schema_version": "1.0", "repo_name": name}),
                    encoding="utf-8",
                )
                (r / "f.txt").write_text("1\n", encoding="utf-8")
                _git(r, "add", "-A")
                _git(r, "commit", "-m", "init")

            stdin_payload = json.dumps({"workspacePaths": [str(repo_a)]})
            buf_plain = io.StringIO()
            with (
                patch("sys.stdin", io.StringIO(stdin_payload)),
                patch("sys.stdin.isatty", return_value=False),
                patch("sys.stdout", buf_plain),
            ):
                rc = bs.main(["--repo-root", str(repo_b), "--no-fetch", "--format", "plain"])
            self.assertEqual(rc, 0)
            out_plain = json.loads(buf_plain.getvalue())
            self.assertNotIn("injectSteps", out_plain)
            self.assertEqual(out_plain["repo"], "repo-b")
            self.assertIn("repo=repo-b", out_plain["summary"])

            # Default --format auto preserves injectSteps + summary and still honors --repo-root
            payload_override = {"workspacePaths": [str(repo_a)], "cwd": str(repo_b)}
            payload_override["workspacePaths"] = [str(repo_b)]
            out_auto = bs.bootstrap_worktree_session(payload_override, fetch=False)
            self.assertIn("injectSteps", out_auto)
            self.assertIn("repo=repo-b", out_auto["summary"])


if __name__ == "__main__":
    unittest.main()
