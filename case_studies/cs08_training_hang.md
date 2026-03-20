# CS-08: The Silent Training Hang Pattern

## Source
- Governance section: S15
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** A notebook reached the training step on a cloud GPU but showed no progress logs for 500+ seconds. The UI showed RUNNING but no training metrics appeared.

**Error message:** None — appeared to be hanging.

**Platform:** Cloud notebook platform (P100 GPU)

## Root Cause
1. **First-step compilation**: Triton/torch.compile compiles GPU kernels on first use, causing a one-time delay of 2-10 minutes with no output
2. **Log buffering**: The cloud platform buffers stdout aggressively; `logging_steps=10` output may not appear until step 20+
3. **No heartbeat**: No progress indicator was emitted during the compilation phase, making it indistinguishable from a genuine hang

## The Fix
1. Emit an explicit log before `trainer.train()`: `print("Starting training (first step may take 2-5min for JIT)...", flush=True)`
2. Set `logging_steps=5` for initial debugging runs to get earlier signal
3. Calibrate timeout expectations: expect 5-10 minutes of silence on first training run with torch.compile enabled

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Compilation Heartbeat | S15.1 | Emit explicit log before training starts |
| Reduced Logging Interval | S15.2 | Set logging_steps=5 for debugging |
| Timeout Calibration | S15.3 | Expect 5-10 min silence with torch.compile |

## Triage Signature
**Error taxonomy category:** LOGIC.HANG
**Detection regex:** (none — detected by absence of output over time)
**Time to detect:** 5-30 minutes (depends on patience threshold)
**False positive risk:** HIGH — JIT compilation is a legitimate cause of silence. Only a genuine hang if silence exceeds 10+ minutes.

## Prevention
The monitor skill's silence detection distinguishes between expected JIT compilation silence (5-10 min) and genuine hangs (10+ min). The build skill's heartbeat requirement (S15.1) ensures a message is emitted before training.
