# CS-03: Phantom Dataset References

## Source
- Governance section: S8
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** An agent pushed a kernel to a cloud platform with corrected dependencies and logging. The kernel entered ERROR state immediately. A previous kernel with identical code also failed with no visible logs.

**Error message:** Generic "Conflict" error with no detailed explanation.

**Platform:** Kaggle

## Root Cause
1. **Assumption-based referencing**: Agent referenced a dataset in `kernel-metadata.json` without verifying it existed in the user's account
2. **Silent dataset failure**: The platform API rejected the non-existent dataset but returned a generic "Conflict" error, masking the root cause
3. **Username mismatch**: Metadata used the full username while the actual platform handle was shorter, causing namespace collision
4. **No pre-flight validation**: No check was performed to list available datasets before the kernel push

## The Fix
1. Before pushing any kernel, run `kaggle datasets list --mine` and validate the target dataset exists with the exact slug
2. Extract the username from `kaggle config view` or API response — never assume from filesystem paths
3. Verify all `dataset_sources`, `kernel_sources`, and `model_sources` resolve to actual platform entities before push

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Dataset Existence Verification | S8.1 | Verify datasets exist before push |
| Username Canonicalization | S8.2 | Extract username from API, never assume |
| Kernel Metadata Validation | S8.3 | Validate all source references before push |

## Triage Signature
**Error taxonomy category:** DATA.PHANTOM, DATA.USERNAME
**Detection regex:** `dataset.*not found|Conflict.*slug|404.*dataset|username.*mismatch`
**Time to detect:** Immediate (push fails)
**False positive risk:** LOW

## Prevention
The launch skill's pre-push validation (S8.1-S8.3) checks all dataset references and username accuracy before allowing a push command to execute.
