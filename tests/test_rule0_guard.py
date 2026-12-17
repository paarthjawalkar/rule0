"""Dual-profile unit tests for core.rule0_guard (Profile A single-package & Profile B monorepo)."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from core.rule0_guard import (
    audit_diff_rule0_invariants,
    audit_repo_rule0_invariants,
    check_pr_integration_command_guard,
    classify_release_cmd,
    handle_hook_payload,
)


def _init_git_repo(root: Path, *, branch: str = "main") -> None:
    subprocess.run(["git", "-C", str(root), "init", "-b", branch], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.com"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "Test User"], check=True, capture_output=True)


def _git_commit_all(root: Path, msg: str = "init") -> None:
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-m", msg], check=True, capture_output=True)


class TestRule0GuardDualProfile(unittest.TestCase):
    def test_profile_a_detects_all_core_violations_and_honors_rule0_ok(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".agents").mkdir()
            (root / "src").mkdir()
            (root / "scripts").mkdir()
            (root / ".agents" / "devkit.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "repo_name": "profile-a",
                        "rule0": {
                            "scan_dirs": ["src", "scripts"],
                            "strict_src_dirs": ["src"],
                            "agents_md_max_bytes": 2048,
                            "extra_checks_module": "scripts/custom_checks.py",
                        },
                    }
                ),
                encoding="utf-8",
            )
            (root / "AGENTS.md").write_text("x" * 2100, encoding="utf-8")
            (root / "src" / "bad.py").write_text(
                "import json\n"
                "from src.helper import _secret\n"
                "LOCAL = '/Users/alice/data.bin'\n"
                "def run(mode='auto'):\n"
                "    try:\n"
                "        return json.loads('{}')\n"
                "    except json.JSONDecodeError:\n"
                "        return {}\n"
                "def broad():\n"
                "    try:\n"
                "        return 1\n"
                "    except Exception:\n"
                "        return 0\n"
                "def ok_boundary():\n"
                "    try:\n"
                "        return 1\n"
                "    except Exception:  # rule0-ok: external socket boundary\n"
                "        return 0\n",
                encoding="utf-8",
            )
            (root / "scripts" / "custom_checks.py").write_text(
                "def audit_repo(repo_root, config):\n"
                "    return ['[CustomDomainCheck] domain invariant failed']\n",
                encoding="utf-8",
            )

            (root / "src" / "clean.py").write_text(
                "import json\n"
                "def ok_http(resp):\n"
                "    try:\n"
                "        json.loads('{')\n"
                "    except json.JSONDecodeError:\n"
                "        resp.send_error(400)\n"
                "def ok_record():\n"
                "    last_err = None\n"
                "    try:\n"
                "        json.loads('{')\n"
                "    except json.JSONDecodeError as exc:\n"
                "        last_err = exc\n"
                "    return last_err\n",
                encoding="utf-8",
            )
            (root / "src" / "rel_priv.py").write_text("from .clean import _hidden\n", encoding="utf-8")

            violations = audit_repo_rule0_invariants(root, use_cache=False)
            joined = "\n".join(violations)
            self.assertIn("[L4 AGENTS Budget]", joined)
            self.assertIn("[BroadExcept]", joined)
            self.assertIn("[SilentSwallower]", joined)
            self.assertIn("[AutoDefault]", joined)
            self.assertIn("[PrivateImport]", joined)
            self.assertIn("from .clean import _hidden", joined)
            self.assertIn("[HardcodedPath]", joined)
            self.assertIn("[CustomDomainCheck]", joined)
            self.assertNotIn("ok_boundary", joined)
            self.assertNotIn("src/clean.py", joined)

    def test_profile_a_extra_checks_fails_closed_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".agents").mkdir()
            (root / "src").mkdir()
            (root / ".agents" / "devkit.json").write_text(
                json.dumps({"schema_version": "1.0", "rule0": {"extra_checks_module": "scripts/missing.py"}}),
                encoding="utf-8",
            )
            violations = audit_repo_rule0_invariants(root, use_cache=False)
            self.assertTrue(any("[ExtraChecksFailClosed]" in v for v in violations))

    def test_profile_b_diff_inline_vocab_and_ast_cache(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _init_git_repo(root)
            (root / ".agents").mkdir()
            (root / "backend" / "app").mkdir(parents=True)
            (root / ".agents" / "devkit.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "repo_name": "profile-b",
                        "rule0": {
                            "scan_dirs": ["backend/app"],
                            "strict_src_dirs": ["backend/app"],
                            "watch_paths": ["backend/app", "AGENTS.md"],
                            "check_inline_vocab_in_diff": True,
                            "inline_vocab_min_items": 4,
                            "use_ast_cache": True,
                        },
                    }
                ),
                encoding="utf-8",
            )
            (root / "AGENTS.md").write_text("# Clean\n", encoding="utf-8")
            (root / "backend" / "app" / "router.py").write_text("X = 1\n", encoding="utf-8")
            _git_commit_all(root, "initial")

            # First cached sweep creates rule0_ast_cache.json
            self.assertEqual(audit_repo_rule0_invariants(root, use_cache=True), [])
            self.assertTrue((root / ".git" / "rule0_ast_cache.json").is_file())

            # Introduce inline vocab list in diff
            (root / "backend" / "app" / "router.py").write_text(
                "X = 1\nWORDS = {'alpha', 'bravo', 'charlie', 'delta'}\n",
                encoding="utf-8",
            )
            diff_violations = audit_diff_rule0_invariants(root, base_ref="HEAD")
            self.assertTrue(any("[Diff InlineVocab]" in v for v in diff_violations))

    def test_stop_hook_no_false_positive_on_readonly_turn_with_preexisting_untracked(self) -> None:
        """Regression test for tracked Item #1: pre-existing untracked files + read-only run_command."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            art_dir = root / "_artifacts"
            art_dir.mkdir()
            _init_git_repo(root)
            (root / ".agents").mkdir()
            (root / "src").mkdir()
            (root / "sim" / "env_cache").mkdir(parents=True)
            (root / ".agents" / "devkit.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "rule0": {"scan_dirs": ["src"], "watch_paths": ["src", "sim"]},
                    }
                ),
                encoding="utf-8",
            )
            (root / "src" / "clean.py").write_text("VALUE = 42\n", encoding="utf-8")
            _git_commit_all(root, "initial")

            # Pre-existing untracked directory before turn begins
            (root / "sim" / "env_cache" / "scene.dat").write_text("data\n", encoding="utf-8")

            # Transcript contains a read-only run_command call
            transcript = art_dir / "transcript.jsonl"
            transcript.write_text(
                json.dumps({"tool_calls": [{"name": "run_command", "args": {"CommandLine": "ls -la"}}]}) + "\n",
                encoding="utf-8",
            )

            # PreInvocation records baseline diff hash at invocationNum == 0
            pre_res = handle_hook_payload(
                {
                    "hookEventName": "PreInvocation",
                    "invocationNum": 0,
                    "conversationId": "conv-ro-1",
                    "workspacePaths": [str(root)],
                    "artifactDirectoryPath": str(art_dir),
                }
            )
            self.assertEqual(pre_res, {})

            # Stop sees unchanged diff hash -> allows stopping cleanly!
            stop_res = handle_hook_payload(
                {
                    "hookEventName": "Stop",
                    "fullyIdle": True,
                    "terminationReason": "NO_TOOL_CALL",
                    "conversationId": "conv-ro-1",
                    "workspacePaths": [str(root)],
                    "artifactDirectoryPath": str(art_dir),
                    "transcriptPath": str(transcript),
                }
            )
            self.assertEqual(stop_res, {"decision": "stop"})

            # Now mutate a watched file during a new turn -> Stop MUST trigger cold diff audit
            (root / "src" / "clean.py").write_text("VALUE = 99\n", encoding="utf-8")
            stop_mutated = handle_hook_payload(
                {
                    "hookEventName": "Stop",
                    "fullyIdle": True,
                    "terminationReason": "NO_TOOL_CALL",
                    "conversationId": "conv-ro-1",
                    "workspacePaths": [str(root)],
                    "artifactDirectoryPath": str(art_dir),
                    "transcriptPath": str(transcript),
                }
            )
            self.assertEqual(stop_mutated["decision"], "continue")
            self.assertIn("Rule 0 Cold Diff Audit", stop_mutated["reason"])

            # Subsequent Stop on the exact same stamped diff hash stops cleanly
            stop_stamped = handle_hook_payload(
                {
                    "hookEventName": "Stop",
                    "fullyIdle": True,
                    "terminationReason": "NO_TOOL_CALL",
                    "conversationId": "conv-ro-1",
                    "workspacePaths": [str(root)],
                    "artifactDirectoryPath": str(art_dir),
                    "transcriptPath": str(transcript),
                }
            )
            self.assertEqual(stop_stamped, {"decision": "stop"})

    def test_pr_integration_and_dependabot_command_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _init_git_repo(root, branch="integrate/train")
            (root / "README.md").write_text("hi\n", encoding="utf-8")
            _git_commit_all(root, "train commit")

            squash_err = check_pr_integration_command_guard("git merge --squash pr-12", root)
            self.assertIsNotNone(squash_err)
            self.assertIn("PR Integration Gate", squash_err or "")

            gh_squash_err = check_pr_integration_command_guard("gh pr merge integrate/train -s", root)
            self.assertIsNotNone(gh_squash_err)

            dep_close_err = check_pr_integration_command_guard("gh pr close 99", root)
            self.assertIsNotNone(dep_close_err)
            self.assertIn("Dependabot Consolidation Gate", dep_close_err or "")

            self.assertIsNone(check_pr_integration_command_guard("git merge --no-ff pr-12", root))
            is_mut, force_full, _ = classify_release_cmd("git merge --ff-only origin/main", root, root)
            self.assertTrue(is_mut)
            self.assertFalse(force_full)


if __name__ == "__main__":
    unittest.main()
