# Experiment Ledger & Golden Checkpoint Standard

> Harness-agnostic scientific reproducibility rules backed by `core/ledger_core.py`.

---

## 1. Core Rules

1. **Consult Before Running:** Inspect the repository's JSONL experiment ledger and benchmark history notes before designing ablations so prior `baseline`, `pareto_tradeoff`, and `rejected_dead_end` findings are never repeated.
2. **Log Both Wins and Negative Results:** Record every meaningful ablation, baseline, Pareto trade-off, promoted run, and rejected dead end with honest metrics, git/artifact SHA-256 provenance, `hypothesis`, and `finding`.
3. **Strict Finite JSON (`allow_nan=False`):** Never write `NaN` or `Inf` into any ledger file; never hand-edit aggregate summaries outside the ledger pipeline.
4. **Zero Holdout Leakage:** Never tune thresholds, hyperparameters, or rules against designated zero-shot holdout benchmarks.
5. **Golden Checkpoint Vault Locking:** Before retraining or overwriting a promoted model artifact along an investigative track, create an immutable SHA-256 lock (`locked_checkpoints.json` + read-only vault copy via `core/ledger_core.py`) so known-good artifacts can always be verified and restored cleanly.
