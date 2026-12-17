# agent-devkit

Shared, harness-agnostic standards, Open Agent Skills, pure-stdlib mechanical enforcement CLIs, and optional harness adapters for disciplined agentic software engineering.

## Why This Repo Exists

Projects using AI coding agents rapidly accumulate duplicated governance rules, AST guards, PR merge-train tooling, and session checklists that drift apart across repositories. `agent-devkit` extracts the ~80% that is domain-agnostic into one version-pinned repository while keeping each consumer repo's domain layer thin via `.agents/devkit.json` and an optional `scripts/rule0_repo_checks.py` plugin.

## Layout

- `core/` — Pure-stdlib Python `>= 3.12` engines (`config.py`, `hook_python.py`, `rule0_guard.py`, `ledger_core.py`, `work_queue.py`, `train_sweep.py`, `worktree_cleanup.py`, `session_bootstrap.py`).
- `standards/` — Harness-agnostic engineering policies (`RULE0.md`, `GITHUB_WORKFLOW.md`, `LOOKING_FOR_TROUBLE.md`, `WORK_QUEUE_AND_TRAIN.md`, `EXPERIMENT_LEDGER.md`, `LONG_JOB_MONITORING.md`).
- `skills/` — Open Agent Skills (`SKILL.md` with YAML frontmatter, written in capability terms for any harness).
- `enforcement/` — Portable Git hooks (`pre-commit`, `pre-push`) and reusable GitHub Actions CI (`rule0-ci.yml`).
- `adapters/antigravity/` — Optional Antigravity plugin bundle, lifecycle hooks (`PreInvocation`/`PreToolUse`/`Stop`), Gemini-only policy, and `/swarm` Mode A orchestration.
- `examples/` — Reference `.agents/devkit.json` and repo-check plugins for both single-package (`examples/single-package/`) and monorepo (`examples/monorepo/`) profiles.
- `tests/` — Dual-profile unit test suite covering Profile A (`src/`+`scripts/`) and Profile B (`backend/`+`frontend/`+worktrees).

## Quick Verification

```bash
python3 core/rule0_guard.py --repo-root . --check --no-cache
python3 -m unittest discover -s tests -v
```

See [`HARNESS_INTEGRATION.md`](HARNESS_INTEGRATION.md) for mounting `agent-devkit` in Antigravity, Devin, Codex, Claude Code, Cursor, or CI.

## License

Licensed under the [Apache License, Version 2.0](LICENSE) (see also [`NOTICE`](NOTICE)).

`agent-devkit` is a general developer workflow and static-check toolkit provided on an **"AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND**, either express or implied. Users remain solely responsible for independently verifying any code, configurations, or systems in which it is used.
