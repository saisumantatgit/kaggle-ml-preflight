# CS-05: The Toy Router Gap (Incomplete Safety Logic)

## Source
- Governance section: S10
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** A comparison between a "successful" cloud notebook run and a failing one revealed that the successful run used simplified safety logic that only checked for one category of dangerous queries. It omitted multiple other safety check categories.

**Error message:** None — the notebook completed without errors but produced invalid results.

**Platform:** Cloud notebook platform

## Root Cause
1. **Partial logic copy**: The successful run used a simplified safety router that only checked for one type of dangerous query, omitting other attack vectors
2. **Missing safety coverage**: Robust safety regexes from the full codebase were not imported or pasted into the cloud notebook
3. **Dependency avoidance trade-off**: To avoid import errors from complex local module imports, the developer copy-pasted minimal logic — but this created a security gap

## The Fix
1. When copy-pasting logic to cloud notebooks, include the ENTIRETY of the safety logic — all regexes, all constants, all checks
2. Partial copying is explicitly classified as a security failure
3. Add validation that the copy includes all expected safety patterns

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Full Armor Injection | S10.1 | Copy ALL logic, never partial — partial copy is security failure |
| Heartbeat Logging | S10.2 | Long-running loops must emit progress signals |

## Triage Signature
**Error taxonomy category:** LOGIC.INCOMPLETE
**Detection regex:** (none — requires content validation, not error matching)
**Time to detect:** Post-completion (results review reveals the gap)
**False positive risk:** HIGH — requires human judgment to determine if logic is complete

## Prevention
The build skill's Full Armor Injection rule (S10.1) mandates complete logic copies. This is a manual review checkpoint — automated detection is limited.
