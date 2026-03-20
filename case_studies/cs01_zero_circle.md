# CS-01: The Zero Circle Silent Failure

## Source
- Governance section: S6
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** An autonomous CLI agent executed a 120-item evaluation audit on a cloud P100 GPU. The notebook ran for 3600+ seconds showing RUNNING status but produced zero output, forcing manual termination.

**Error message:** None visible — the kernel reported RUNNING, not FAILED.

**Platform:** Cloud notebook platform (P100 GPU)

## Root Cause
1. **Missing dependency**: The notebook imported a critical library without explicitly installing it in the setup cell
2. **Silent failure**: Python's import system silently failed, but the cloud kernel reported RUNNING (not FAILED)
3. **No observability**: Zero logging between stages meant no way to identify where execution stalled
4. **No error boundaries**: No try-catch blocks meant import errors propagated silently

## The Fix
1. Add explicit `pip install` for ALL imported modules in Stage 1 (the install cell)
2. Add `flush=True` to all stage transition logs to expose hangs immediately
3. Add explicit verification of model template before large-scale inference
4. Wrap critical imports in try-except blocks with explicit error messages

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Import-to-Install Contract | S4 | Every import must have a corresponding pip install |
| Flush-Based Logging | S4 | All print statements must include flush=True |
| Template Parity Check | S1.3 | Verify model template before inference |

## Triage Signature
**Error taxonomy category:** LOGIC.HANG, ENV.CELL_CACHE
**Detection regex:** (none — zero output is the signature)
**Time to detect:** 60+ minutes (only detectable by absence of output)
**False positive risk:** MEDIUM — JIT compilation also causes silence, but for 5-10 minutes, not 60+

## Prevention
A preflight check validating import-install alignment would have caught the missing dependency before push. The `preflight_check.py` script's import-install check (S4) directly prevents this failure.
