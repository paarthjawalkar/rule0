"""Unit tests for core.config fail-closed loading and validation."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from core.config import DevkitConfigError, load_devkit_config

DEVKIT_ROOT = Path(__file__).resolve().parent.parent


class TestDevkitConfig(unittest.TestCase):
    def test_loads_self_and_reference_examples(self) -> None:
        self_cfg = load_devkit_config(DEVKIT_ROOT, require_config=True)
        self.assertEqual(self_cfg.repo_name, "agent-devkit")
        self.assertIn("core", self_cfg.rule0.scan_dirs)

        single_cfg = load_devkit_config(
            DEVKIT_ROOT,
            config_path=DEVKIT_ROOT / "examples" / "single-package" / "devkit.json",
        )
        self.assertEqual(single_cfg.github_repo, "acme/sample-service")
        self.assertEqual(single_cfg.venv_candidates[0], ".local_env/venv")
        self.assertFalse(single_cfg.rule0.enforce_dependabot_gate)
        self.assertEqual(single_cfg.rule0.extra_checks_module, "scripts/rule0_repo_checks.py")

        mono_cfg = load_devkit_config(
            DEVKIT_ROOT,
            config_path=DEVKIT_ROOT / "examples" / "monorepo" / "devkit.json",
        )
        self.assertEqual(mono_cfg.github_repo, "acme/web-platform")
        self.assertTrue(mono_cfg.rule0.check_inline_vocab_in_diff)
        self.assertTrue(mono_cfg.rule0.enforce_dependabot_gate)
        self.assertIn("area:api", mono_cfg.queue.area_labels)

    def test_fail_closed_on_unknown_keys_and_bad_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg_path = root / ".agents" / "devkit.json"
            cfg_path.parent.mkdir(parents=True)

            cfg_path.write_text(json.dumps({"schema_version": "1.0", "bogus": 1}), encoding="utf-8")
            with self.assertRaises(DevkitConfigError):
                load_devkit_config(root)

            cfg_path.write_text(json.dumps({"schema_version": "2.0"}), encoding="utf-8")
            with self.assertRaises(DevkitConfigError):
                load_devkit_config(root)

            cfg_path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(DevkitConfigError):
                load_devkit_config(root)

    def test_require_config_fails_closed_when_absent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            default_cfg = load_devkit_config(root, require_config=False)
            self.assertEqual(default_cfg.repo_name, root.name)
            with self.assertRaises(DevkitConfigError):
                load_devkit_config(root, require_config=True)


if __name__ == "__main__":
    unittest.main()
