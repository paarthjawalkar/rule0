"""Unit tests for rule0.hook_python candidate interpreter discovery."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from rule0.hook_python import candidate_python_paths


class TestHookPython(unittest.TestCase):
    def test_reads_venv_candidates_from_rule0_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".agents").mkdir()
            (root / ".agents" / "rule0.json").write_text(
                json.dumps({"schema_version": "1.0", "venv_candidates": [".custom_venv", "backend/.venv"]}),
                encoding="utf-8",
            )
            cands = candidate_python_paths(root)
            rendered = [p.as_posix() for p in cands]
            self.assertTrue(any(".custom_venv" in p for p in rendered))
            self.assertTrue(any("backend/.venv" in p for p in rendered))


if __name__ == "__main__":
    unittest.main()
