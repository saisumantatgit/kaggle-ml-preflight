---
name: build
description: "Construct a Kaggle notebook with deterministic, cloud-safe patterns"
skill: build
---

Invoke the **build** skill to construct a notebook for Kaggle execution.

This command enforces:
- Deterministic inference settings (S1)
- Environment hardening with Kaggle cleanse pattern (S2)
- Full construction checklist with Kaggle defaults (S4)
- Sovereign script pattern — never logic in JSON (S9)
- Cell separation mandate — install and import in separate cells (S12)
- Kaggle-specific: GPU capability gate for P100/T4, /kaggle/working/ awareness, Kaggle Secrets

Usage: `/build` when creating any ML notebook for Kaggle execution.
