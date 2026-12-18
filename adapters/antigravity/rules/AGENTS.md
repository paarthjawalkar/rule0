# Rule 0 — Universal & Antigravity Operational Rules

1. **Rule 0 (Zero Hacks, Fail-Closed Defaults, Zero Shims):** Follow [`standards/RULE0.md`](../../../standards/RULE0.md). State the two-line Pre-Edit Contract (fail-closed error + exact deletions) before coding; never invent silent `="auto"` downgrades or leave backwards-compatibility shims; classify diff audit findings cleanly as `FIX_NOW`, `LOG_ISSUE`, or `ASK_USER` (`"do the workaround"` verbal gate).
2. **Clickable GitHub Links & T-Shirt Sizing:** Never cite GitHub issues or PRs by bare number alone; always include topic context and a clickable URL, and size effort strictly as `XS`/`S`/`M`/`L`/`XL` ([`standards/GITHUB_WORKFLOW.md`](../../../standards/GITHUB_WORKFLOW.md)).
3. **Human Authorization Gate:** Never merge to `main`, close raw `dependabot/*` PRs before `origin/main` advances, cut a release tag, or deploy without explicit user authorization.
4. **Session Shutdown Check (`ssc`) & Close The Worktree (`ctw`):** When the user types `ssc` / `session shutdown check` or `ctw` / `close the worktree`, load and execute the corresponding skill strictly read-only-first and fail-closed.
5. **Active Long-Job Monitoring:** Actively monitor launched local/cloud GPU or long simulation jobs via `schedule` (`+3–5 min`, then `10–15 min`) until completion or failure diagnosis ([`standards/LONG_JOB_MONITORING.md`](../../../standards/LONG_JOB_MONITORING.md)).
6. **End-of-Response Footer:** End implementation/audit responses with `### ✅ Warnings & Audit Summary` (`0` warnings) or `### ⚠️ Warnings & Audit Summary` (`> 0` warnings).
