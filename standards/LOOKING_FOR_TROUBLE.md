# "Looking for Trouble" Proactive Audit Framework

> Shared methodology for structured codebase, infrastructure, and live-system audits. Each repository attaches its own domain-specific probe checklist.

---

## 1. Core Audit Philosophy

1. **Historical Bug Memory First:** Inspect open and closed GitHub issues plus recent change logs/experiment ledgers before probing, so regressions and sibling bugs across parallel modules are caught automatically.
2. **Deterministic Sweep First, Cold Deep Audit Second:** Run deterministic AST/swallower checks (`core/rule0_guard.py --check --no-cache`, `--list-swallowers`, `--list-data-swallowers`) first, then run a zero-backstory cold-context review across target subsystems.
3. **Zero Blind Duplicates or Unanchored Claims:** Reconcile the audited commit/release SHA against `origin/main` (and `origin/integrate/train` when active), deduplicate against open/closed issues, and anchor every confirmed defect to an exact `file:line`, upstream trigger, and concrete impact.

---

## 2. Hard Operational Guardrails

- **Read-Only Live Systems:** Never mutate live production hosts, databases, buckets, or control planes during an audit; ship fixes solely through PRs, CI, and authorized releases.
- **Scratch-Only Outputs:** Write temporary audit scripts, logs, and dumps outside the Git working tree (e.g., an ephemeral scratch directory), never inside tracked repo directories.
- **Explicit Approval Before GitHub Writes:** Present numbered proposed filings first unless the user explicitly authorized filing issues in advance.

---

## 3. Standardized Four-Bucket Triage

Classify every confirmed finding into **exactly one** bucket:

| Bucket | Definition | Action (After Approval) |
| :--- | :--- | :--- |
| **`NEW`** | Reproduces on target commit, absent from open issues, unfixed on `origin/main` / `integrate/train`. | Propose new issue (`P0`–`P2`) with `area:*`, T-shirt size, target files, and Rule 0 pre-edit contract. |
| **`Existing Open Issue`** | Already tracked; audit adds blast radius, reproducer, or sibling sites. | Propose evidence comment on existing issue (clickable link). |
| **`Fixed on main / integrate/train`** | Reproduces on deployed release, already fixed in undeployed commits. | Do **not** file a duplicate; cite fixing SHA/PR. |
| **`Regressed`** | Linked to a closed issue already shipped, yet reproducing again. | Propose reopening or filing a linked regression issue. |

---

## 4. `P0`–`P2` Root-Cause Report Schema

- **`P0`:** Safety/security breach, data corruption, outage, or broken core contract.
- **`P1`:** High-impact correctness, accuracy, or operational drift defect.
- **`P2`:** Localized hygiene or low-blast-radius issue.

Report structure: **Baseline & Scope** → **Bucket 1 (`NEW`, `P0`→`P2`)** → **Bucket 2 (`Existing Open Issue`)** → **Bucket 3 (`Fixed on main / train`)** → **Bucket 4 (`Regressed`)** → **Verified Passing Controls** → **Numbered Proposed Actions**.
