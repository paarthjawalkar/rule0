"""Example repository-specific Rule 0 extension plugin (`scripts/rule0_repo_checks.py`).

Loaded dynamically by `rule0/guard.py` when declared in `.agents/rule0.json`:
  `"extra_checks_module": "scripts/rule0_repo_checks.py"`
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
from typing import Any, List


def _reject_bad_json_constant(const_str: str) -> Any:
    raise ValueError(f"Non-finite JSON constant {const_str!r}")


def audit_repo(repo_root: Path, config: Any) -> List[str]:
    """Run domain-specific structural invariants (e.g., readonly vendor dir & JSONL ledger integrity)."""
    _ = config
    root = Path(repo_root).resolve()
    violations: List[str] = []

    ro_dir = root / "vendor_readonly"
    if (root / ".git").exists() and ro_dir.is_dir():
        try:
            st_ro = subprocess.run(
                ["git", "-C", str(root), "status", "--porcelain", "--", "vendor_readonly"],
                capture_output=True,
                text=True,
                check=True,
                timeout=15.0,
            )
            if st_ro.stdout.strip():
                violations.append(f"[ReadonlyViolation] vendor_readonly/ modified:\n{st_ro.stdout.strip()}")
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            violations.append(f"[ReadonlyCheckFail] Could not verify vendor_readonly/: {exc}")

    ledger_jsonl = root / "experiments" / "ledger.jsonl"
    ledger_md = root / "experiments" / "LEDGER.md"
    if ledger_jsonl.is_file():
        for idx, line in enumerate(ledger_jsonl.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                json.loads(line, parse_constant=_reject_bad_json_constant)
            except ValueError as exc:
                violations.append(f"[LedgerCorrupt] experiments/ledger.jsonl:{idx}: {exc}")
                break
        if not ledger_md.is_file() or ledger_md.stat().st_size == 0:
            violations.append("[LedgerMissing] experiments/LEDGER.md missing or empty")

    return violations
