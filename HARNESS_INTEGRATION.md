# Harness Integration Guide

`agent-devkit` is designed **universal-first**: ~85% of the repository works in **any** coding agent harness (Antigravity, Devin, OpenAI Codex, Claude Code, Cursor, Windsurf, Copilot, or plain developer CLI) with zero vendor lock-in.

---

## 1. Universal Consumption Pattern (Recommended: Pinned Git Submodule)

Mount `agent-devkit` at `.agent-devkit/` inside a consumer repository, pinned to an explicit SemVer tag or commit SHA:

```bash
git submodule add <agent-devkit-url> .agent-devkit
git -C .agent-devkit checkout v0.1.0
```

Then add two thin files inside the consumer repository:
1. **`.agents/devkit.json`** — Declarative repo settings (`scan_dirs`, `area_labels`, `seam_files`, `venv_candidates`, `extra_checks_module`).
2. **`scripts/rule0_repo_checks.py`** *(optional)* — Domain-only Rule 0 checks (`audit_repo(repo_root, config) -> list[str]`).

And enable universal mechanical enforcement at the Git + CI boundary:
```bash
sh .agent-devkit/enforcement/git-hooks/install_hooks.sh
```
Plus reference `.agent-devkit/enforcement/github-actions/rule0-ci.yml` from `.github/workflows/ci.yml`.

---

## 2. How Each Harness Consumes the Universal Layer

| Capability | Universal Source in `agent-devkit` | How Any Harness Wires It |
| :--- | :--- | :--- |
| **Always-on operational rules** | Consumer root `AGENTS.md` pointing to `.agent-devkit/standards/*.md` | Read natively by Antigravity, Devin, Codex, Cursor, Copilot, etc. For harnesses reading `CLAUDE.md`, add a 1-line `CLAUDE.md` referencing `AGENTS.md`. |
| **On-demand workflows / playbooks** | `.agent-devkit/skills/<name>/SKILL.md` | Natively discovered by Open Agent Skills harnesses (Antigravity via `.agents/skills.json`, Codex, Claude Code, Cursor); directly usable as plain-Markdown playbooks in Devin or any other harness. |
| **Mechanical Rule 0 gates** | `core/rule0_guard.py` + `enforcement/git-hooks/` + `enforcement/github-actions/` | Runs automatically on every `git commit`, `git push`, and PR CI run — regardless of which agent or human authored the diff. |
| **Cold-context diff review** | `skills/rule0-diff-audit/SKILL.md` | Dispatch via whatever fresh-context mechanism the harness offers (read-only subagent, second review session, or PR review bot). |
| **Parallel multi-worker SDLC** | `standards/WORK_QUEUE_AND_TRAIN.md` + `skills/work-queue/SKILL.md` | Stateless remote cloud sessions (Devin, Antigravity Cloud, Codex Cloud) pull `greenlit:cloud` / `greenlit:cloud-draft` issues and open PRs targeting `integrate/train`. |
| **Harness-native extras** | `adapters/<harness>/` | Optional. Currently ships [`adapters/antigravity/`](adapters/antigravity/) for Antigravity lifecycle hooks (`PreInvocation`/`PreToolUse`/`Stop`), plugin manifest, Gemini-only policy, and `/swarm` Mode A orchestration. |

---

## 3. Resolving Cross-Project Differences Without Breaking Siblings

1. **Pin per consumer repo:** Every consumer pins a specific tag/SHA of `.agent-devkit`. Updating `agent-devkit` for Repo B never silently breaks Repo A.
2. **Use typed config knobs (`.agents/devkit.json`), never repo-name checks:** Optional behaviors (e.g., `check_inline_vocab_in_diff`, `enforce_dependabot_gate`, `check_hardcoded_paths_in_src`) are explicit booleans/fields in `.agents/devkit.json`.
3. **Keep domain invariants in `scripts/rule0_repo_checks.py`:** Anything tied to one project's stack (simulator parity, search-engine index rules, Pydantic↔TS schemas) stays out of `agent-devkit` core.
4. **Workspace precedence:** If a single consumer must override a shared skill, placing `.agents/skills/<name>/SKILL.md` in that workspace cleanly takes precedence over the shared skill.
