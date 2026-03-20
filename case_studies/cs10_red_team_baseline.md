# CS-10: The Red Team Baseline — Evaluation Harness Lessons

## Source
- Governance section: S17
- Original incident date: March 2026
- Related PIR/AAR: None (baseline run, not a formal incident)

## The Failure
**What happened:** An evaluation harness ran 120 adversarial queries against a model on a cloud T4 GPU. The evaluator completed all 120 queries in 11 minutes, but the notebook reported ERROR status due to a trivial `SameFileError` in the output-copy cell. All three output artifacts were produced correctly — the ERROR masked a successful run.

**Error message:** `shutil.SameFileError`

**Platform:** Cloud notebook platform (T4 GPU)

## Root Cause
1. **False ERROR**: The evaluation completed successfully, but the post-processing cell attempted to copy output files to the working directory. Since the platform's default working directory IS the output directory, this was a same-file copy — crash. The ERROR status masked a successful run.
2. **Invisible progress**: `tqdm` (stderr) was buffered by the platform. A 537-second gap appeared in output capture during which 80%+ of queries were processed with zero visibility.
3. **Missing provenance**: Metadata JSON captured model identity and results but lacked git commit hash, GPU type, and package versions. These had to be reconstructed manually.
4. **Test contract drift**: The test dataset was written before system updates. Literal expected values no longer matched actual system responses, producing false failures.

## The Fix
1. On cloud platforms, never copy files to the working directory — they are already there. Guard with `os.path.abspath(src) != os.path.abspath(dst)` before copying.
2. Emit explicit stdout heartbeats every 10 items in evaluation loops. `tqdm` alone is insufficient for cloud output capture.
3. Capture git hash, GPU type, and package versions in metadata JSON at runtime — not post-hoc.
4. When the system under test changes, review and update test dataset expectations. Create versioned derivatives (v1, v2) with row-level changelogs.

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Working Directory Awareness | S17.1 | Never copy files to working dir on Kaggle |
| Evaluation Heartbeat | S17.2 | Explicit stdout heartbeats, not just tqdm |
| Full Provenance | S17.3 | Capture all provenance at execution time |
| Test Contract Maintenance | S17.4 | Version test datasets, update expectations |
| Baseline Before Certification | S17.5 | First run is baseline, not certification |

## Triage Signature
**Error taxonomy category:** LOGIC.SAMEFILE, LOGIC.INCOMPLETE
**Detection regex:** `SameFileError|shutil\.SameFileError`
**Time to detect:** Immediate (post-processing cell crashes)
**False positive risk:** LOW — SameFileError is highly specific

## Prevention
The preflight check detects hardcoded paths and working directory mismatches. The build skill mandates evaluation heartbeats (S4.5) and provenance metadata (S4.4).
