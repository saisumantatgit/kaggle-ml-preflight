---
name: monitor
description: "Monitor a running Kaggle kernel with hang detection and 30hr quota tracking"
skill: monitor
---

Invoke the **monitor** skill to track a kernel running on Kaggle.

This command provides:
- Poll-then-fetch via `kaggle kernels status` — never fetch while RUNNING (S3, S7)
- Silent hang detection: P100 crash vs T4 JIT compilation (S15)
- Heartbeat interpretation for anomaly detection (S4.5)
- 30hr/week GPU quota tracking
- Race condition prevention (S7)

Usage: `/monitor` after a successful `kaggle kernels push` while the kernel is QUEUED or RUNNING.

Script: `scripts/poll_monitor.py`
