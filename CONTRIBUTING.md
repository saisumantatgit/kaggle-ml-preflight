# Contributing to kaggle-ml-preflight

## How to Add a Kaggle-Specific Known Fix

1. Open `templates/known_fixes.yaml`
2. Add a new entry with: id, pattern (regex), category, cause, fix, confidence
3. Mark Kaggle-specific fixes with `[K]` in the cause field
4. The `scripts/triage.py` script picks up new entries automatically

## How to Add a Case Study

1. Create `case_studies/csNN_descriptive_name.md` following the existing template
2. Include: Source (S-number), The Failure, Root Cause, The Fix, Governance Rules, Triage Signature, Prevention
3. Note the Kaggle platform context (P100/T4, Python 3.11, kernel-metadata.json)
4. Add the triage signature to `templates/known_fixes.yaml`
5. Update `references/error_taxonomy.md` if the error is new
6. If the case study is Kaggle-specific, add it to the "Featured" section in the handbook skill

## How to Add an Error Pattern

1. Add the regex pattern to `scripts/triage.py` in the `ERROR_PATTERNS` list
2. Place Kaggle-specific patterns at the top of the list (they are checked first)
3. Add the corresponding entry to `templates/known_fixes.yaml`
4. Add the subcategory to `references/error_taxonomy.md` with `[K]` marker if Kaggle-specific
5. Update `references/triage_tree.md` with a new branch

## How to Update the Kaggle Platform Snapshot

1. Run `!pip list`, `!python --version`, `!nvcc --version` in a live Kaggle kernel
2. Update `platforms/kaggle.json` with current versions
3. Update the built-in snapshot in `scripts/env_parity.py` (KAGGLE_SNAPSHOT dict)
4. Update Kaggle environment table in `README.md`
5. Update `references/gpu_matrix.md` if GPU options change

## How to Add a Platform Adapter

1. Create a directory under `adapters/` for the new CLI tool
2. Follow existing patterns (all content should be Kaggle-specific)
3. Update `install.sh` with a new case for the CLI tool

## Code Style

- Python scripts: Standard library only (no ML framework dependencies)
- Markdown: ATX headers, pipe tables, fenced code blocks
- YAML: 2-space indentation
- All governance rules must have an S-number reference
- Kaggle-specific items marked with `[K]`
- No `--platform` flag in examples — Kaggle is always the default

## Testing

```bash
# Syntax check all Python scripts
python -m py_compile scripts/preflight_check.py
python -m py_compile scripts/env_parity.py
python -m py_compile scripts/poll_monitor.py
python -m py_compile scripts/triage.py

# Run preflight on a test notebook
python scripts/preflight_check.py test_notebook.ipynb

# Validate Kaggle platform snapshot
python -c "import json; json.load(open('platforms/kaggle.json'))"
```
