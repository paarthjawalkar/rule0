---
name: start-sdlc-session
description: Antigravity Option A single-session `/swarm` Coordinator boot sequence for rolling-train SDLC sprints (read-only coordinator, decision concierge, disjoint `share` workers, `--no-ff` merge train, tiered model routing).
---

# Start an SDLC Session — Antigravity `/swarm` Adapter (`start-sdlc-session`)

Triggered when the user sends **`start an sdlc session`** (or `start sdlc`, `start the sdlc train`, `start sdlc swarm`). Coordinates the universal rolling-train standard (`standards/WORK_QUEUE_AND_TRAIN.md`) using Antigravity's native `swarm` tool.

## Fail-Closed Environment Guard

If running inside a stateless remote sandbox without local multi-worktree `/swarm` capacity, **refuse** to fake a local `/swarm` and offer a bounded Mode B remote queue worker pass (`skills/work-queue/SKILL.md`) instead.

## Six Hard Invariants

1. **Read-Only Coordinator & Non-Blocking UI:** `@coordinator` never edits repository code directly, loads `swarm_pane`, and **never** calls `swarm_wait` after sending a user-facing reply (ending the turn cleanly keeps the chat UI responsive while board `@mentions` still wake it).
2. **User Model Policy & Tiering:** Strictly respect any user-configured global or workspace model policy. Use a lighter/faster model tier for `@decision`, `@merge-train`, and `XS` workers, and a higher-capability tier for `@coordinator`, `S`/`M`/`L`/ML workers, and conflict escalations.
3. **Rolling `--no-ff` Train (`origin/integrate/train`):** Merge via `--no-ff` (never `--squash`), respect the Drift Cap (`queue.drift_cap_prs`, default `15` PRs or `3` batches), and hold `origin/main` promotions, Dependabot closures, tags, and deploys behind explicit user sign-off.
4. **Cross-Platform CLI Parity:** Detect OS in Step 0 and use the repository's POSIX vs. PowerShell commands consistently.
5. **Context & Quota Efficiency:** Zero `"standing by"`/ack-only board chatter (idle members sleep silently via `swarm_wait(mentions_only=True)`), rotate `worker-<k>` sessions every `1–2` PRs (or after any `M`/`L`/ML task), and run the repo's worktree cleanup hook **before** `swarm(action="kill")`.
6. **Micro-`ssc` Follow-Up Harvest:** Every worker's `[done]` post includes a `Follow-ups / Unlogged Discoveries:` block (or `None`) triaged by `@decision`.

## Boot Sequence

1. **Step 0 — Pre-Flight Diagnostics:** Read `.agents/rule0.json`, run `git fetch origin --prune`, verify `origin/integrate/train` exists (creating/pushing from `origin/main` if absent), check drift vs. `origin/main`, and inspect open PRs + claimable queue lanes.
2. **Step 1 — Title & Overview:** Load `swarm_pane` and call `swarm(action="title", title="<repo_name> SDLC Rolling Train")`.
3. **Step 2 — Spawn Roster (Check `swarm(action="status")` First):**
   - `decision` (`workspace: "inherit"`): Read-only triage of `needs-decision` / `needs-design-and-approval`, single decision card at a time to `@coordinator`, label updates after approval, micro-`ssc` harvest.
   - `merge-train` (`workspace: "share"`): Persistent `integrate/train` `--no-ff` batch integrator enforcing consolidated Dependabot-first ordering, cold Rule 0 checks, Drift Cap pause, and queue unlock pings.
   - `worker-1`, `worker-2` (`workspace: "share"`): Disjoint `area:*` / `## Target Files` workers branching from `origin/integrate/train`, enforcing Rule 0 + tests + PR targeting `--base integrate/train`, detaching cleanly, and sleeping silently until pinged or rotated.
4. **Step 3 — Steady-State Loop & Clean Shutdown:** Relay one decision card at a time, report crisp milestones with clickable GitHub URLs + `[Open the Swarm UI](sidecar://swarm/swarm_board/?auto_open=false)`, and run `ssc` + clean teardown before closing.
