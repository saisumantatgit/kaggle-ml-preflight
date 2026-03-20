---
name: launch
description: "Push a notebook to Kaggle with phantom dataset prevention"
skill: launch
---

Invoke the **launch** skill to push a notebook to Kaggle.

This command enforces:
- Dataset existence verification — no phantom references (S8.1)
- Username canonicalization via `kaggle config view` (S8.2)
- kernel-metadata.json validation: all sources, GPU/internet flags (S8.3)
- API fallback contract — CLI fallback if SDK fails (S3.1)
- Dry-run validation cell injection for quota preservation (S16.3)

Usage: `/launch` when ready to `kaggle kernels push` a validated notebook.
