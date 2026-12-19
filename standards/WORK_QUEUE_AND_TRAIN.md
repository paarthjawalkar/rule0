# Parallel Work Queue & Rolling Integration Train Standard

> Harness-agnostic multi-worker SDLC workflow supporting both coordinated local workspaces and parallel remote cloud workers (Devin, Antigravity Cloud, Codex Cloud, CI workers).

---

## 1. Conflict-Free Parallelism (`area:*` & Target-File Locking)

1. **Declare `## Target Files` on Every Queue Issue:** Workers touching disjoint non-seam source files inside the same subsystem may run concurrently when **both** issues declare `## Target Files`.
2. **Fail-Closed Subsystem Fallback:** If either issue lacks declared target files, claiming fails closed to strict `area:*` mutex locking across active `in-progress:*` and `pr-open:*` work.
3. **Append-Only Seam Files:** Cross-cutting files listed in `.agents/rule0.json` (`queue.seam_files`) do not block cross-area parallelism on their own and are reconciled cleanly during integration.

---

## 2. Remote Sandbox Boundary & Representative Validation Gate

When executing inside a stateless remote sandbox that lacks local datasets, GPUs, simulators, or cloud credentials:

- **STOP immediately** — never fabricate data, weaken assertions, or sign off on toy fixtures when full-corpus/hardware validation is required.
- Run all available unit/static gates (including `rule0/guard.py --check --check-diff`), commit & push the WIP branch, open a **Draft PR**, label the issue `needs-local-context`, and provide an exact local validation plan (cohorts, commands, acceptance criteria).

---

## 3. Rolling Integration Branch (`integrate/train`) & `--no-ff` Provenance

1. **Preserve Constituent PR Commit SHAs (`--no-ff` ONLY — NEVER `--squash`):**
   - Merge PRs into `integrate/train` via `git merge --no-ff` and promote `integrate/train -> main` via fast-forward (`git push origin HEAD:main`) or `--merge`.
   - Never cherry-pick or squash integration trains — rewriting commit SHAs prevents GitHub from auto-marking constituent PRs as `MERGED`.
2. **Ordering Inside a Train Batch:**
   - **Slot 1:** Consolidated dependency bumps (`chore(deps)`) and runtime/CI config.
   - **Slot 2:** `priority:high` stability fixes and isolated `XS`/`S` PRs grouped by `area:*`.
   - **Slot 3:** Higher-complexity cross-cutting PRs last so a bad PR can be popped cleanly (`git reset --hard <sha-before-pr>`).
3. **Drift Cap & Human Promotion Gate:**
   - Pause auto-merging onto `integrate/train` once `>= drift_cap_prs` (default `15`) PRs or `>= 3` batches sit ahead of `origin/main`, or if `origin/main` advances out-of-band.
   - Present the **Integration Train Manifest** and wait for explicit human approval before touching `origin/main`.

---

## 4. Worker Prompt Deliverable Contract

Every prompt generated for a local or remote worker MUST end with an explicit **Expected Deliverable** block specifying:
- Exact verification commands to pass before committing,
- **Lane-specific end state:**
  - *Local worktree implementation:* commit, push, open a properly labeled PR targeting `--base <branch>` referencing the issue (`Closes #<N>` + clickable URL), and stop strictly before merging to `main`, tagging, or deploying.
  - *Remote sandbox implementation:* claim via queue tooling, run full pre-push unit/static checks, push and open a PR (or Draft PR `needs-local-context` handoff when local data/hardware/credentials are absent).
  - *Read-only investigation:* explicitly state zero file edits, zero commits, and zero PRs.
- **Zero silent `"pre-existing"` waivers:** Workers MUST NOT dismiss failing checks as `"pre-existing"` without citing (or flagging for creation) a tracking GitHub issue.
- A mandatory `Follow-ups / Unlogged Discoveries:` block (or `None`) so discovered issues never evaporate between sessions.

---

## 5. Multi-Agent Swarm Efficiency & Context Hygiene

When running parallel multi-agent sessions against a rolling integration train:

1. **Fresh Worker Rotation:** Rotate/retire coding workers every `1–2` merged PRs (or immediately after any `M`/`L`/ML task) with fresh unique session names to avoid context-age bloat. Reset long-lived coordinator, triage, and merge-train roles every `~10` batches at a `main` promotion checkpoint. Clean up any isolated local services/indices before permanently deleting a worker's workspace.
2. **Zero Board Chatter & Non-Blocking Coordination:** Ban `"standing by"` and acknowledgment-only messages. Idle workers wait silently until explicitly `@mentioned`; coordinators end user-facing turns cleanly without blocking the UI on wait calls.
3. **Single-Call Scripted Verification & Sweeps:** Prefer one combined pre-push verification command per PR and one deterministic merge-train sweep command (`rule0/train.py`) over multi-turn manual shell loops.
4. **Complexity-Based Model Tiering:** Use lighter/faster models for routine `XS`, triage, and merge-train sweep roles; reserve stronger models for `S`–`L`, ML/research, and non-trivial conflict escalations (while strictly respecting any user-configured model-family policy).
5. **Two-Phase Detached Long Jobs:** Launch long training/build/evaluation runs detached and wake on scheduled timers with explicit exit conditions ([`LONG_JOB_MONITORING.md`](LONG_JOB_MONITORING.md)) rather than polling in tight loops.
6. **Resource-Aware Mutexes & Selective 2-Deep Stacking:** Probe host CPU, RAM, accelerator, and shared-service availability fail-closed before scaling parallel workers (`<= 1` mutex for exclusive heavy resources such as GPUs or shared local services). Standard single-PR branching off `integrate/train` is the default; allow at most **2-deep** branch stacking strictly across file-disjoint frozen API-to-UI contracts (never hub files or binary ML checkpoints).
7. **Micro-`ssc` Follow-Up Harvest:** Whenever a worker reports non-`None` items under `Follow-ups / Unlogged Discoveries:` (and at every drift-cap checkpoint), triage and file actionable items as tracked GitHub issues so discoveries are never lost between sprints.
