---
name: blackbox
description: "Triage a failed Kaggle kernel using the error taxonomy and decision tree"
skill: blackbox
---

Invoke the **blackbox** skill to diagnose a Kaggle kernel failure.

This command provides:
- Structured triage decision tree with Kaggle-specific branches (P100 VRAM, Kaggle Secrets, phantom datasets)
- Error classification into 6 categories, 22 subcategories
- Known-fix lookup from 10 case studies (3 are Kaggle-specific)
- Structured escalation template with Kaggle context

Usage: `/blackbox` after a kernel fails (status=ERROR or unexpected behavior).

Script: `scripts/triage.py`
