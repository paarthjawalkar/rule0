"""Unit tests for core.hook_python candidate interpreter discovery."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from core.hook_python import candidate_python_paths


class TestHookPython(unittest.TestCase):
    def test_reads_venv_candidates_from_devkit_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".agents").mkdir()
            (root / ".agents" / "devkit.json").write_text(
                json.dumps({"schema_version": "1.0", "venv_candidates": [".custom_venv", "backend/.venv"]}),
                encoding="utf-8",
            )
            cands = candidate_python_paths(root)
            rendered = [p.as_posix() for p in cands]
            self.assertTrue(any(".custom_venv" in p for p in rendered))
            self.assertTrue(any("backend/.venv" in p for p in rendered))


if __name__ == "__main__":
    unittest.main()
