# CS-02: Asynchronous Race Conditions

## Source
- Governance section: S7
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** An agent attempted to monitor a cloud kernel using parallel execution: immediate result retrieval alongside background polling. Both paths failed.

**Error message:** Shell parsing errors from complex bash logic with nested parentheses.

**Platform:** Cloud notebook platform

## Root Cause
1. **Race condition**: Result retrieval was attempted while the kernel was still compute-active, returning incomplete or empty data
2. **Shell parsing error**: Complex bash logic with nested parentheses caused execution-level crashes in the monitoring script

## The Fix
1. Implement strict poll-then-fetch: only retrieve output after status is confirmed COMPLETE
2. Use Python `subprocess.run()` for all platform CLI calls instead of complex shell piping
3. Single-threaded poll loop with no parallel fetch attempts

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Poll-Then-Fetch Contract | S7.1 | Output retrieval only after status = COMPLETE |
| Shell Escaping Mandate | S7.2 | Use Python subprocess over complex shell logic |

## Triage Signature
**Error taxonomy category:** LOGIC.ESCAPING
**Detection regex:** `shell.*error|syntax.*bash|unexpected.*token`
**Time to detect:** Immediate (monitoring script crashes)
**False positive risk:** LOW

## Prevention
The `poll_monitor.py` script implements the poll-then-fetch pattern correctly: single-threaded, subprocess-based, with explicit status checks before any output retrieval.
