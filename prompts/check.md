# kaggle-ml-preflight: Check (Preflight) Prompt

You are validating an ML notebook before pushing to Kaggle. Run every check in this list.

## Kaggle Validation Checklist

### Blockers
1. Syntax: `ast.parse()` all code cells
2. JSON: `json.load()` kernel-metadata.json and all JSON artifacts
3. Cell separation: No pip install + import in same cell
4. No `input()` calls
5. No hardcoded local paths (use /kaggle/ paths)
6. `.total_memory` not `.total_mem`
7. Quoted pip versions: `"pkg==1.0.0"`

### Warnings
8. `flush=True` on all print statements
9. GPU capability check present (for P100 detection)
10. Deterministic settings: temperature=0.0, do_sample=False
11. No bitsandbytes on Kaggle Python 3.11 for small models
12. No bfloat16 (Kaggle GPUs don't support it)
13. kernel-metadata.json: enable_gpu, enable_internet, dataset_sources all valid

### Automated
```bash
python scripts/preflight_check.py notebook.ipynb --strict
python scripts/env_parity.py notebook.ipynb
```

## Output
Report each finding with governance reference. Final: PASS (0 blockers) or FAIL (N blockers).
