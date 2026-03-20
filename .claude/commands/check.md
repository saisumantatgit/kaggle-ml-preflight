---
name: check
description: "Run Kaggle preflight validation before kaggle kernels push"
skill: check
---

Invoke the **check** skill to validate a notebook before pushing to Kaggle.

This command runs:
- Syntax validation on all code cells (S9.3)
- kernel-metadata.json validation (S8.3)
- Import-install alignment check (S4)
- GPU capability gate for Kaggle P100/T4 (S11)
- The 6-item Kaggle checklist from PIR-003 (S16.1)
- Provenance metadata contract verification (S4.4)
- Environment parity check against Kaggle's Python 3.11 / PyTorch ~2.6.x / CUDA 12.5

Usage: `/check` before any `kaggle kernels push`.

Scripts: `scripts/preflight_check.py`, `scripts/env_parity.py`
