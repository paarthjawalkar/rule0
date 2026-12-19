# Experiment Ledger & Golden Checkpoint Standard

> Harness-agnostic scientific reproducibility rules backed by `rule0/ledger.py`. For iterative modeling methodology (grouped splits, synthetic grounding, ablation attribution, `Tier 0–3` retraining, capacity-wall stop rule, and regime-conditional routing), see [`ML_HILL_CLIMBING.md`](ML_HILL_CLIMBING.md).

---

## 1. Core Rules

1. **Consult Before Running:** Inspect the repository's JSONL experiment ledger and benchmark history notes before designing ablations so prior `baseline`, `pareto_tradeoff`, and `rejected_dead_end` findings are never repeated.
2. **Log Both Wins and Negative Results:** Record every meaningful ablation, baseline, Pareto trade-off, promoted run, and rejected dead end with honest metrics, git/artifact SHA-256 provenance, `hypothesis`, and `finding`.
3. **Strict Finite JSON (`allow_nan=False`):** Never write `NaN` or `Inf` into any ledger file; never hand-edit aggregate summaries outside the ledger pipeline.
4. **Zero Holdout Leakage:** Never tune thresholds, hyperparameters, or rules against designated zero-shot holdout benchmarks.
5. **Golden Checkpoint Vault Locking:** Before retraining or overwriting a promoted model artifact along an investigative track, create an immutable SHA-256 lock (`locked_checkpoints.json` + read-only vault copy via `rule0/ledger.py`) so known-good artifacts can always be verified and restored cleanly.
