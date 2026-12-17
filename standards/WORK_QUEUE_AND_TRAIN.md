# Parallel Work Queue & Rolling Integration Train Standard

> Harness-agnostic multi-worker SDLC workflow supporting both coordinated local workspaces and parallel remote cloud workers (Devin, Antigravity Cloud, Codex Cloud, CI workers).

---

## 1. Conflict-Free Parallelism (`area:*` & Target-File Locking)

1. **Declare `## Target Files` on Every Queue Issue:** Workers touching disjoint non-seam source files inside the same subsystem may run concurrently when **both** issues declare `## Target Files`.
2. **Fail-Closed Subsystem Fallback:** If either issue lacks declared target files, claiming fails closed to strict `area:*` mutex locking across active `in-progress:*` and `pr-open:*` work.
3. **Append-Only Seam Files:** Cross-cutting files listed in `.agents/devkit.json` (`queue.seam_files`) do not block cross-area parallelism on their own and are reconciled cleanly during integration.

---

## 2. Remote Sandbox Boundary & Representative Validation Gate

When executing inside a stateless remote sandbox that lacks local datasets, GPUs, simulators, or cloud credentials:

- **STOP immediately** — never fabricate data, weaken assertions, or sign off on toy fixtures when full-corpus/hardware validation is required.
- Run all available unit/static gates (including `core/rule0_guard.py --check --check-diff`), commit & push the WIP branch, open a **Draft PR**, label the issue `needs-local-context`, and provide an exact local validation plan (cohorts, commands, acceptance criteria).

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
- Whether to push + open a PR (and its target `--base` branch), open a Draft PR handoff, or stay strictly read-only,
- Explicit stop boundary (never merge to `main`, tag, or deploy without authorization),
- A mandatory `Follow-ups / Unlogged Discoveries:` block (or `None`) so discovered issues never evaporate between sessions.
