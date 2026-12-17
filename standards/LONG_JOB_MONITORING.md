# Active Monitoring Protocol for Long-Running Jobs

> Applies to launched local/cloud GPU training, distributed inference, Spot instances, or long simulation runs in any coding harness.

---

## 1. Core Rule

Whenever an agent launches a long-running local or cloud job (GPU training, cloud/Spot worker, large batch simulation), it **MUST actively monitor the job through completion or explicit failure diagnosis** — never leave a launched job unattended and never hand the user a manual `status` command to watch it themselves.

---

## 2. Monitoring Protocol

1. **Immediate Post-Launch Health Check (`+3–5 min`):**
   - Use your harness's non-blocking timer/wakeup mechanism (never a blocking shell `sleep` loop where non-blocking scheduling exists) to verify:
     - The compute process/instance is still running,
     - A fresh heartbeat/telemetry artifact shows forward progress (`processed > 0` or active downloading/epoch progress),
     - Zero early exit tracebacks exist in logs.
2. **Sustained Monitoring Until Completion:**
   - Schedule periodic follow-up checks (`10–15 min` cadence for cloud jobs; reactive completion wakeups for local background tasks) until the job reaches a terminal state (`completed` or `failed`) and any ephemeral cloud instance terminates, or until the user explicitly tells you to stop monitoring.
3. **Fail-Closed Crash & Preemption Triage:**
   - On early termination, stall, or Spot/preemption interruption: fetch logs, heartbeat state, and provider termination reason, diagnose root cause, and either fix + re-validate or escalate with full evidence.
