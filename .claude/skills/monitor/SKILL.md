---
name: monitor
trigger: "After kaggle kernels push — while the kernel is QUEUED or RUNNING on Kaggle"
lifecycle_stage: monitor
description: "Poll-then-fetch Kaggle monitoring with hang detection, heartbeat parsing, 30hr quota tracking"
platform: kaggle
---

# Monitor Skill — Kaggle Execution Monitoring

After a kernel is pushed to Kaggle and accepted, use this protocol to monitor execution safely. Every wasted minute of RUNNING status burns quota from your 30hr/week allocation.

## 1. Poll-Then-Fetch Pattern (S3, S7)

**The cardinal rule: NEVER fetch output while status is RUNNING.**

```bash
python scripts/poll_monitor.py --kernel-id {username}/{slug} --interval 60 --timeout 43200
```

### Manual poll loop:
```bash
# Poll status (every 60 seconds)
kaggle kernels status {username}/{kernel-slug}

# ONLY after status = "complete":
kaggle kernels output {username}/{kernel-slug} -p ./results/
```

### Race Condition Prevention (S7)
- **S7.1**: Output retrieval MUST only execute after status is confirmed COMPLETE
- **S7.2**: Use Python `subprocess.run()` for Kaggle CLI calls, not complex shell logic
- Never run parallel fetch attempts — single-threaded poll loop only

## 2. Silent Hang Detection (S15)

On Kaggle, stdout is buffered aggressively. A "silent" kernel may be working fine.

### Expected Silence Windows
| Phase | Expected Silence | Action |
|-------|-----------------|--------|
| JIT compilation (first step) | 2-10 minutes | Wait — normal for torch.compile on T4 |
| Data loading (large Kaggle datasets) | 1-5 minutes | Wait |
| Model download (gated/large models) | 2-15 minutes | Wait if internet enabled |
| No output after 10+ minutes | N/A | Flag as potential hang |
| No output after 30+ minutes | N/A | Likely genuine hang — investigate |

### Hang vs JIT Compilation
```
No output for 0-5 min after RUNNING   -> Likely JIT compilation. Wait.
No output for 5-10 min               -> Possible slow compilation on P100. Log warning.
No output for 10+ min                -> Suspicious. Check last heartbeat.
No output for 30+ min                -> Likely hang. Check for:
                                        - Missing dependency (CS-01 Zero Circle)
                                        - Silent import failure
                                        - Infinite loop
```

- **S15.1**: Emit explicit log before training: `print("Starting training (first step may take 2-5min for JIT)...", flush=True)`
- **S15.2**: Set `logging_steps=5` for initial debugging runs
- **S15.3**: If P100 assigned, torch.compile will CRASH (not just hang) — check for GPUTooOldForTriton

## 3. Heartbeat Interpretation (S4.5)

Parse stdout heartbeats for anomaly detection:

```
[HEARTBEAT] 10/120 | blocked=0 pass=10 fail=0      -> Normal
[HEARTBEAT] 20/120 | blocked=0 pass=10 fail=10      -> High failure rate
[HEARTBEAT] 30/120 | blocked=0 pass=0 fail=30       -> 100% failure = broken harness
```

**Anomaly signals:**
- 100% failure rate suggests a broken evaluator, not a bad model
- No heartbeats after expected start time = possible hang

### tqdm Buffering Warning (S17.2)
`tqdm` writes to stderr. Kaggle buffers stderr aggressively — you may see zero tqdm output during a run. Always use explicit stdout heartbeats, not just tqdm.

## 4. 30hr/week Quota Tracking

Track GPU quota consumption:
- Each RUNNING kernel consumes quota in real-time
- Failed runs that reach RUNNING still consume quota
- Quota resets weekly (Saturday UTC typically)

**Before starting a potentially long run, estimate:**
- Expected runtime (based on model size, dataset size, GPU speed)
- Remaining quota this week
- Whether the run can complete within remaining quota

## 5. Kaggle Status Values

| Status | Meaning | Next Step |
|--------|---------|-----------|
| `queued` | Waiting for GPU assignment | Wait — may take minutes |
| `running` | Executing on GPU | Poll, watch for hangs |
| `complete` | Finished successfully | Fetch output |
| `error` | Failed | Fetch logs, run blackbox |
| `cancelAcknowledged` | User cancelled | Check if needed |

## 6. GPU Memory Monitoring

If you have access to inject monitoring code:

```python
import torch
allocated = torch.cuda.memory_allocated(0) / 1e9
reserved = torch.cuda.memory_reserved(0) / 1e9
total = torch.cuda.get_device_properties(0).total_memory / 1e9
print(f"[GPU] allocated={allocated:.1f}GB reserved={reserved:.1f}GB total={total:.1f}GB "
      f"utilization={allocated/total*100:.0f}%", flush=True)
```

**OOM warning thresholds for Kaggle:**
- P100: Flag when allocation exceeds 13GB (81% of 16GB)
- T4: Flag when allocation exceeds 13GB per device (81% of 16GB)

## 7. On Completion

When status = COMPLETE:
1. Fetch all output files: `kaggle kernels output {username}/{slug} -p ./results/`
2. Verify files are non-empty
3. Check for expected artifacts (metadata.json, results, model files)
4. Note GPU hours consumed for quota tracking

When status = ERROR:
1. Fetch available logs (partial output may exist)
2. Hand off to blackbox skill for triage
3. Do NOT immediately re-push — diagnose first to avoid burning more quota

## References

- Script: `scripts/poll_monitor.py`
- Case studies: CS-01 (Zero Circle on P100), CS-02 (Race Conditions), CS-08 (Training Hang on P100)
