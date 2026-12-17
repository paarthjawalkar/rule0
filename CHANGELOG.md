# Changelog

All notable changes to `agent-devkit` are documented here. Consumer repositories should pin explicit tags or commit SHAs before upgrading.

## 0.2.1 — Rule 0 Parity Patch

- `core/rule0_guard.py`: Treat HTTP error-response calls (`send_error`, `send_response`, `send_json`, `_send_json`), `append`/`add`, and error/status variable assignments (`err`, `warn`, `fail`, `bad`, `drop`, `status`, `ok`) as recorded handlers in `_handler_records_or_logs`.
- `core/rule0_guard.py`: Preserve leading dot prefix on relative private imports (e.g., `from .mod import _hidden`).

## 0.2.0 — Initial Public Release (Phases 1 & 2)

- **Core (pure stdlib, Python >= 3.12):**
  - `core/config.py`: Fail-closed `.agents/devkit.json` / `.devkit.json` loader and strict schema validator (`rule0`, `queue`, `train`, `worktree`, `ledger`).
  - `core/hook_python.py`: Generalized Python >= 3.12 re-exec helper probing configured `venv_candidates` + system/Homebrew paths.
  - `core/rule0_guard.py`: Unified AST, diff, swallower, AST cache, PR `--squash` / Dependabot command guard, `extra_checks_module` plugin loader, and lifecycle hook responder with `PreInvocation` turn-baseline tracking to eliminate read-only `Stop` false positives.
  - `core/ledger_core.py`: Strict finite-JSON append-only JSONL ledger, Git SHA-256 provenance, tamper-evident golden checkpoint vault locking/restoration, and optional local SQLite MLflow sync.
  - `core/train_sweep.py`: Config-driven `--no-ff` batch merge-train sweep CLI with drift-cap tracking, `origin/main` drift guard, conflict abort/rollback, and `mark-integrated` hook.
  - `core/worktree_cleanup.py`: Fail-closed dry-run worktree audit & cleanup CLI with Windows extended-length path & symlink/junction-safe removal, repo `pre_clean_command`, and optional harness state DB workspace protection.
  - `core/session_bootstrap.py`: Harness-agnostic `SessionStart` worktree sync and `.env.local` status emitter.
  - `core/work_queue.py`: Config-driven GitHub Issues queue CLI (REST/GraphQL, `ensure-labels`, `list`, `view`, `create`, `claim` with target-file overlap locking + fail-closed `area:*` fallback, `flag-context`, `complete`, `retarget-pr`, `promote`, `mark-integrated`, `resolve`, `dispatch-plan` + cross-platform host resource probe).
- **Harness-Agnostic Standards & Skills:** `standards/*.md`, `skills/*/SKILL.md`, `HARNESS_INTEGRATION.md`.
- **Portable Enforcement:** `enforcement/git-hooks/` (`pre-commit`, `pre-push`, installer) and `enforcement/github-actions/rule0-ci.yml`.
- **Optional Adapters & Reference Examples:** `adapters/antigravity/` plugin/hooks/`start-sdlc-session`, plus generic `examples/single-package/` and `examples/monorepo/` templates.
