# CS-04: String Escaping Hell / The Sovereign Script Solution

## Source
- Governance section: S9
- Original incident date: January 2026
- Related PIR/AAR: None

## The Failure
**What happened:** An agent attempted to generate a complex Python notebook programmatically by injecting Python code strings into a JSON structure (.ipynb). This resulted in repeated SyntaxError failures during execution.

**Error message:** `SyntaxError: unterminated string literal` and similar escaping errors.

**Platform:** Any (affects notebook generation, not a specific cloud platform)

## Root Cause
1. **Escaping collision**: Python f-strings (e.g., `f"{datetime.now()}"`) collided with JSON string escaping rules and the notebook cell parser
2. **Meta-programming fragility**: Writing code that writes code is inherently brittle. The generator script introduced syntax errors invisible until runtime
3. **Invisible failure**: The generator script ran successfully, but the generated notebook contained invalid Python syntax

## The Fix
1. **Never construct complex logic inside JSON strings** — logic must reside in a standalone, lintable `.py` file
2. Use the `%%writefile` pattern: notebook Cell 1 writes the script, Cell 2 executes it
3. Verify the sovereign script is syntactically valid locally (ast.parse or py_compile) before injection

## Governance Rules Created
| Rule | ID | Summary |
|------|----|---------|
| Sovereign File Mandate | S9.1 | Logic in standalone .py files, not JSON strings |
| Magic Writefile Pattern | S9.2 | Notebook writes script via %%writefile, then runs it |
| Local Verification | S9.3 | Sovereign script must be parseable locally before push |

## Triage Signature
**Error taxonomy category:** LOGIC.ESCAPING
**Detection regex:** `SyntaxError.*f-string|SyntaxError.*unterminated|SyntaxError.*invalid`
**Time to detect:** Immediate (first cell execution)
**False positive risk:** MEDIUM — genuine syntax errors also match, but context (notebook generation) disambiguates

## Prevention
The build skill enforces the sovereign script pattern. The preflight check script validates syntax with `ast.parse()` before push.
