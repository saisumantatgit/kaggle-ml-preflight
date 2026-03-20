# CS-07: The Import-After-Install Trap

## Source
- Governance section: S14
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** An agent restructured a notebook to separate installation from imports. However, the import was placed immediately after `pip install` in the same cell, causing ImportError.

**Error message:** `ImportError: No module named 'transformers'` (despite successful pip install in the same cell)

**Platform:** Cloud notebook platform (headless execution)

## Root Cause
1. **Jupyter module cache**: Python's `sys.modules` cache is populated at cell start. Packages installed mid-cell via pip are invisible to the import system until the next cell executes
2. **No kernel restart**: Unlike some interactive environments that prompt "Restart Runtime," headless execution has no automatic restart
3. **Misleading success**: The `pip install` command completed successfully, but the subsequent import in the same cell failed

## The Fix
1. Install and import MUST be separated by a Jupyter cell boundary
2. For complex installations, use `subprocess.run()` to isolate from the notebook's Python process
3. Add a dedicated version verification cell after imports

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Cell Boundary Contract | S14.1 | Install and import separated by cell boundary |
| Subprocess Isolation | S14.2 | Use subprocess.run for complex installations |

## Triage Signature
**Error taxonomy category:** ENV.CELL_CACHE
**Detection regex:** `ImportError.*install|ModuleNotFoundError` (in context of same-cell install)
**Time to detect:** Seconds (fails immediately at the import line)
**False positive risk:** MEDIUM — generic ImportError could be a genuine missing package, not a cache issue

## Prevention
The `preflight_check.py` script's cell separation check (S12.1) detects `pip install` and `import` in the same cell and flags it as a BLOCKER.
