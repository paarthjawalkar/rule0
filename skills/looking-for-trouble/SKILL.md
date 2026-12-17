---
name: looking-for-trouble
description: Proactive full-codebase and live-system audit combining GitHub issue history, deterministic Rule 0 AST/swallower sweeps, cold-context deep review, and standardized 4-bucket P0-P2 triage.
---

# Looking-for-Trouble Proactive Audit (`looking-for-trouble`)

Execute the unified methodology defined in `standards/LOOKING_FOR_TROUBLE.md` paired with the repository's domain probe checklist.

## Step 1 — Baseline Commit & Historical Memory

1. Record the audited release/commit SHA and diff against `origin/main` (and `origin/integrate/train` if active).
2. Pull recent open & closed GitHub issues (`gh issue list --state all --limit 100 --json number,title,state,labels,url`) plus any experiment ledger / changelog history so already-tracked or fixed items are never duplicated.
3. **Fail closed:** If the baseline SHA or issue history cannot be fetched, report the baseline as unverified and do not claim findings as confirmed `NEW`.

## Step 2 — Deterministic Rule 0 & Swallower Sweep

```bash
python3 <devkit>/core/rule0_guard.py --repo-root . --check --no-cache
python3 <devkit>/core/rule0_guard.py --repo-root . --list-swallowers <scan_dirs>
python3 <devkit>/core/rule0_guard.py --repo-root . --list-data-swallowers <scan_dirs>
```

## Step 3 — Cold-Context Deep Domain Probes

Dispatch a zero-backstory read-only review pass across the repository's configured source directories and domain-specific probe checklist (e.g., safety invariants, sim/flight parity, serving/media invariants, destructive cleanup fail-closed paths, test & ledger integrity). Write any temporary audit scripts strictly outside the Git working tree.

## Step 4 — Four-Bucket `P0`–`P2` Report & Approval Gate

Bucket every confirmed finding anchored to exact `file:line`, upstream trigger, and concrete impact into:
1. **`NEW`** (`P0` → `P1` → `P2`, with `area:*`, T-shirt size, target files, queue lane, and Rule 0 pre-edit contract)
2. **`Existing Open Issue`** (clickable URL + newly measured blast radius)
3. **`Fixed on main / integrate/train`** (fixing SHA/PR, no new ticket)
4. **`Regressed`** (clickable URL to closed issue + repro proof)

Present numbered proposed actions and wait for explicit user approval before creating or commenting on GitHub issues (unless explicitly pre-authorized).
