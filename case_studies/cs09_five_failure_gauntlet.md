# CS-09: The Five-Failure Gauntlet

## Source
- Governance section: S16
- Original incident date: March 2026
- Related PIR/AAR: PIR-003

## The Failure
**What happened:** During a model evaluation audit, five consecutive cloud kernel submissions failed before the sixth succeeded. Each failure revealed a distinct environment mismatch between the local development environment (macOS, no GPU) and the cloud execution environment (Linux, Python 3.11+, CUDA GPU). Total wall-clock time: ~1 hour. Total GPU quota burned: ~30 minutes.

## The Five Sub-Failures

### v1: ModuleNotFoundError: triton.ops
**Category:** ENV.TRITON
**Root cause:** `bitsandbytes>=0.45.0` imports `triton.ops` which does not exist on the platform's Python version
**Fix:** Remove bitsandbytes for <=7B inference-only models
**Detection regex:** `ModuleNotFoundError.*triton\.ops`

### v2: AttributeError: total_mem
**Category:** API.ATTR
**Root cause:** Correct attribute in the platform's PyTorch version is `total_memory`, not `total_mem`
**Fix:** Change `.total_mem` to `.total_memory`
**Detection regex:** `AttributeError.*total_mem`

### v3: 401 Unauthorized on HuggingFace
**Category:** AUTH.GATED
**Root cause:** The model was gated (requires license acceptance); the cloud platform had no HF token configured
**Fix:** Use ungated community mirrors or configure secrets
**Detection regex:** `401.*Unauthorized.*HuggingFace|gated.*repo`

### v4: JSONDecodeError: Extra data
**Category:** DATA.JSON
**Root cause:** A JSON configuration file on HuggingFace Hub was corrupted (contained tree-view dump, not valid JSON)
**Fix:** Validate JSON files before upload: `python -c "import json; json.load(open('file.json'))"`
**Detection regex:** `JSONDecodeError.*Extra data`

### v5: TypeError: 'bool' object is not callable
**Category:** ENV.TOKENIZER
**Root cause:** `use_fast=False` caused `AutoTokenizer` to return an unexpected type on this specific model+version combination
**Fix:** Remove `use_fast=False` or test tokenizer loading locally first
**Detection regex:** `TypeError.*bool.*callable`

## Ultimate Root Cause
**No environment parity testing** between development (macOS, no GPU) and execution (Linux, Python 3.11+, CUDA). Each assumption was a failure waiting to happen. A single dry-run validation cell could have surfaced all five issues in one kernel run.

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| 6-Item Pre-Flight Checklist | S16.1 | Check all 6 patterns before any push |
| Boundary Validation Principle | S16.2 | Validate at boundary, not destination |
| Proactive Validation | S16.3 | Dry-run cell surfaces all issues in one run |

## Cost
| Metric | Value |
|--------|-------|
| Kernel submissions | 6 (5 failures + 1 success) |
| Wall-clock time | ~1 hour |
| GPU quota consumed | ~30 minutes |
| Failures that were preventable | 5/5 (100%) |

## Prevention
The check skill's 6-item checklist (S16.1) was created directly from this incident. Every one of the five failures is now caught by `preflight_check.py` or `env_parity.py` before push.
