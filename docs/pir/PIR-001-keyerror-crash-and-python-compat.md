# PIR-001: KeyError Crash on Invalid Input and Python 3.10+ Syntax Bug

## Metadata

| Field | Value |
|-------|-------|
| **PIR ID** | PIR-001 |
| **Date** | 2026-03-20 |
| **Severity** | P2 |
| **Status** | Final |
| **Incident date** | 2026-03-20 |
| **Detection date** | 2026-03-20 |
| **Resolution date** | 2026-03-20 |

## Zone Check

| Dimension | Status | Notes |
|-----------|--------|-------|
| **Severity** | P2 | Edge-case crash, not on valid notebooks |
| **Containment** | Contained | Fix merged in `8d3d341` |
| **Blast Radius** | preflight_check.py error paths, all 4 scripts (Python compat) |

## 1. Summary

`run_preflight()` in `preflight_check.py` crashed with `KeyError: 'passed'` when given invalid input (e.g., `/dev/null`) because error-path return dicts were missing keys that `print_report()` and `main()` depend on. Separately, all four scripts inherited `list[dict]` type-hint syntax from the ml-preflight parent, which requires Python 3.10+ without `from __future__ import annotations`. Both bugs were fixed in commit `8d3d341`.

## 2. Timeline

| Time | Event | Actor |
|------|-------|-------|
| 2026-03-20 17:07 | v1.0.0 shipped with bugs inherited from ml-preflight fork | CI/Developer |
| 2026-03-20 ~21:00 | v2 test plan added `/dev/null` edge-case test; KeyError crash discovered | Developer |
| 2026-03-20 21:29 | Fix committed: missing keys added, `from __future__ import annotations` added to all scripts | Developer |

## 3. Five Whys

1. **Why?** -- `print_report()` and `main()` access `results["passed"]`, but error-path dicts in `run_preflight()` did not include a `"passed"` key.
2. **Why?** -- Error-path return dicts had a different shape (only `file`, `valid`, `error`, `findings`) than the happy-path dict (which includes `passed`, `blockers`, `warnings`, `infos`, `platform`).
3. **Why?** -- No error-path tests existed. The v1 test plan validated structure only (file existence, imports), not runtime behavior on edge cases.
4. **Why?** -- The v2 test plan added a `/dev/null` test case, which exercised the unsupported-file-type code path for the first time.
5. **Why?** --> **ROOT CAUSE:** No contract or interface definition for the `run_preflight()` return shape. Error paths were written ad hoc without referencing the happy-path dict structure.

## 4. Blast Radius

| Radius | Affected | How |
|--------|----------|-----|
| Direct | `preflight_check.py` -- `main()` and `print_report()` crash on invalid input | `KeyError: 'passed'` traceback instead of clean error message |
| Adjacent | All 4 scripts (`env_parity.py`, `poll_monitor.py`, `preflight_check.py`, `triage.py`) | `list[dict]` syntax fails on Python 3.9 without future annotations |
| Downstream | Any CI pipeline calling `preflight_check.py` on non-notebook files | Would get exit code 1 with traceback instead of structured error |
| Potential (if undetected) | User trust in governance tooling | A preflight validator that crashes on edge cases undermines confidence in its verdicts |

## 5. Prompt Forensics

### Triggering input
```
python preflight_check.py /dev/null
```

### Expected vs actual
- Expected: Clean error report with `FAIL (1 blockers)` verdict and "Unsupported file type" message
- Actual: `KeyError: 'passed'` traceback at `sys.exit(0 if results["passed"] else 1)` in `main()`

## 6. What Went Well

- The v2 test plan caught the bug before any user reported it.
- The fix was straightforward -- adding missing keys to two return dicts.
- Python compat issue was identified and fixed across all scripts in the same pass.

## 7. What Went Wrong

- Error-path return dicts were incomplete -- they had 4 keys where the happy path had 8.
- No type definition (dataclass, TypedDict, or Pydantic model) enforced the return contract.
- The bug was inherited from the ml-preflight parent and forked without review.
- v1 test plan was structural-only (file existence, syntax checks) with zero runtime edge-case tests.

## 8. Where We Got Lucky

- Kaggle runs Python 3.11+, so the `list[dict]` syntax bug would not have crashed in production. But downstream forks targeting other platforms would have hit it.
- The KeyError only triggers on invalid input, not valid `.ipynb` or `.py` files. No user running the tool on real notebooks would have encountered it.

## 9. Remediation

### Immediate fix
- Added `passed`, `blockers`, `warnings`, `infos`, `platform` keys to both error-path return dicts in `run_preflight()`.
- Added `from __future__ import annotations` to all four scripts.

### Permanent fix
- All `run_preflight()` return paths now produce dicts with identical key sets.
- Future work: define a `PreflightResult` dataclass or TypedDict to enforce the return contract at the type level.

### Detection improvement
- The v2 test plan includes `/dev/null` and non-notebook file inputs as standard edge cases.
- Apply the same edge-case tests to colab-ml-preflight and ml-preflight parent.

## 10. Action Items

| # | Action | Priority | Owner | Due | Status |
|---|--------|----------|-------|-----|--------|
| 1 | Define `PreflightResult` TypedDict/dataclass for `run_preflight()` return type | P2 | Developer | Next release | Open |
| 2 | Add `/dev/null` and bad-extension edge cases to colab-ml-preflight test plan | P2 | Developer | Next release | Open |
| 3 | Backport `from __future__ import annotations` fix to ml-preflight parent | P2 | Developer | Next release | Open |
| 4 | Add automated test suite (pytest) that exercises all error paths | P3 | Developer | v1.1.0 | Open |

## 11. Lessons Learned

1. **Return shape contracts matter.** When a function has multiple return paths, every path must produce the same key set. A dataclass or TypedDict catches this at lint time; a loose dict does not.
2. **Edge-case inputs are non-negotiable for governance tools.** A tool that validates other code must handle invalid input gracefully -- its credibility depends on it.
3. **Forking inherits bugs.** When forking from a parent project, audit the code for latent issues (like Python version syntax) rather than assuming the parent is clean.
