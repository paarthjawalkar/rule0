# Changelog

All notable changes to `rule0` are documented here. Consumer repositories should pin explicit tags or commit SHAs before upgrading.

## 0.3.0 — Rename to `rule0`, Tightened Package Layout & Evidence-Backed SDD

- **Breaking Clean Rename (Zero Shims):**
  - Renamed repository and package to **`rule0`** (avoiding collision with Google ADK and generic `core.*` imports).
  - Replaced `core/` with tightened `rule0/` modules: `config.py`, `hook_python.py`, `guard.py`, `spec.py`, `ledger.py`, `queue.py`, `train.py`, `worktree.py`, `bootstrap.py`.
  - Renamed CLI entrypoints to `rule0-guard`, `rule0-spec`, `rule0-ledger`, `rule0-queue`, `rule0-train`, `rule0-worktree`.
  - Renamed default submodule directory to `.rule0`, config manifest to `.agents/rule0.json` (fallback `.rule0.json`), config types to `ProjectConfig` / `ConfigError` / `load_config`, and env vars to `RULE0_DIR` / `RULE0_CHECKPOINT_VAULT_ROOT` / `RULE0_MLFLOW_TRACKING_URI` / `_RULE0_HOOK_REEXEC`.
- **Evidence-Backed (Two-Stroke) SDD:**
  - Added `rule0/spec.py`, `standards/EVIDENCE_BACKED_SDD.md`, and `skills/spec-distill-and-audit/SKILL.md` for 5-layer clean-room spec validation and deterministic index compilation.

## 0.2.1 — Rule 0 Parity Patch

- `guard.py`: Treat HTTP error-response calls (`send_error`, `send_response`, `send_json`, `_send_json`), `append`/`add`, and error/status variable assignments as recorded handlers; preserve leading dot prefix on relative private imports.

## 0.2.0 — Initial Public Release (Phases 1 & 2)

- Pure-stdlib `config.py`, `hook_python.py`, `guard.py` (with `PreInvocation` turn-baseline tracking), `ledger.py`, `train.py`, `worktree.py`, `bootstrap.py`, `queue.py`, universal `standards/` & `skills/`, portable Git hooks + CI workflow, Antigravity adapter, and Apache-2.0 license.
