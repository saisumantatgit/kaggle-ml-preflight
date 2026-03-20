---
name: check
trigger: "Before pushing a notebook to Kaggle via kaggle kernels push"
lifecycle_stage: preflight
description: "Pre-push validation gate — catches Kaggle environment mismatches before they burn GPU quota"
platform: kaggle
---

# Check Skill — Kaggle Preflight Validation

Run this COMPLETE checklist before ANY `kaggle kernels push`. Every check traces to a governance section or post-incident review. On Kaggle, every failed push burns quota from your 30hr/week allocation.

## Automated Validation

Run the preflight script against the notebook:

```bash
python scripts/preflight_check.py notebook.ipynb --strict
```

Run environment parity check:

```bash
python scripts/env_parity.py notebook.ipynb
```

No `--platform` flag needed — Kaggle is the default.

## 1. Syntax Validation (S9.3)

- `ast.parse()` every code cell — catches syntax errors before push
- `json.load()` every JSON artifact (adapter configs, metadata, datasets) (S16.1.4)
- Validate `kernel-metadata.json` schema: `id`, `code_file`, `enable_gpu`, `enable_internet`, all `dataset_sources` slugs

## 2. Construction Checklist Gate (S4)

Verify ALL items from the build skill are present:

- [ ] Deterministic seeds set (torch, numpy, random) in Cell 1
- [ ] No `input()` calls anywhere in the notebook
- [ ] Every `import X` has a corresponding `pip install X` in an earlier cell
- [ ] Install and import are in separate cells (S12.1)
- [ ] All `print()` statements include `flush=True`
- [ ] Provenance metadata emission present (S4.4)
- [ ] Evaluation heartbeat pattern present for long-running loops (S4.5)

## 3. GPU Capability Gate (S11)

The notebook MUST validate GPU capability in Cell 1. On Kaggle, you may get a P100 (CUDA 6.0) or T4x2 (CUDA 7.5) — you cannot choose.

```python
import torch, os
if torch.cuda.is_available():
    cap = torch.cuda.get_device_capability(0)
    total_mem = torch.cuda.get_device_properties(0).total_memory
    print(f"GPU: {torch.cuda.get_device_name(0)}, Capability: {cap}, VRAM: {total_mem/1e9:.1f}GB", flush=True)
    if cap[0] < 7:
        os.environ["TORCH_COMPILE_DISABLE"] = "1"
        print("P100 detected — disabling torch.compile (Triton needs CUDA >= 7.0)", flush=True)
```

- **S11.1**: Pre-flight GPU check required
- **S11.2**: Graceful degradation for P100 (CUDA 6.0)
- See GPU matrix: `references/gpu_matrix.md`

## 4. The 6-Item Kaggle Checklist (S16.1)

From PIR-003 (Five-Failure Gauntlet) — these 6 checks would have prevented 5 consecutive Kaggle failures:

| # | Check | Fix | Ref |
|---|-------|-----|-----|
| 1 | `bitsandbytes` + Python 3.11 = `triton.ops` conflict | Skip BNB for <=7B inference-only models | S16.1.1 |
| 2 | `torch.cuda.get_device_properties(0).total_memory` not `.total_mem` | Use correct attribute name | S16.1.2 |
| 3 | Gated models need HF auth — Kaggle lacks token by default | Use ungated mirrors or configure Kaggle Secrets | S16.1.3 |
| 4 | Validate JSON files before upload | `python -c "import json; json.load(open('file.json'))"` | S16.1.4 |
| 5 | `use_fast=False` can cause TypeError with some tokenizers | Test tokenizer loading locally first | S16.1.5 |
| 6 | Quote pip versions: `"pkg==1.0.0"` not `pkg>=1.0.0` | Shell interprets `>` as redirect without quotes | S16.1.6 |

## 5. Kaggle-Specific Checks

### kernel-metadata.json Validation (S8.3)
- `id` matches `{your-kaggle-username}/{kernel-slug}`
- `code_file` points to an existing file
- `enable_gpu: true` if GPU is needed
- `enable_internet: true` if pip install or gated model download is needed
- All `dataset_sources` resolve to real Kaggle datasets
- All `kernel_sources` resolve to real Kaggle kernels
- All `model_sources` resolve to real Kaggle models

### Username Canonicalization (S8.2)
```bash
kaggle config view  # Extract actual Kaggle username
```
Never assume username from filesystem paths — username mismatch causes generic "Conflict" errors.

### Dataset Existence (S8.1)
```bash
kaggle datasets list --mine  # Verify all referenced datasets exist
```

## 6. Provenance Metadata Contract (S4.4)

Every Kaggle run MUST emit metadata with these 10 fields:

| Field | Example | Rationale |
|-------|---------|-----------|
| `git_commit` | `048348d` | Exact code version |
| `model_repo` | `{username}/{model-name}` | Model identity |
| `model_revision` | `abc123...` | Hub revision hash |
| `evaluator_file` | `your_evaluator.py` | Script that produced results |
| `input_file` | `test_suite.jsonl` | Dataset evaluated against |
| `notebook_slug` | `{username}/{kernel-name}` | Kaggle kernel identity |
| `gpu_type` | `Tesla P100` or `Tesla T4` | Hardware assigned by Kaggle |
| `gpu_vram_gb` | `15.8` | Available memory |
| `package_versions` | `{"torch": "2.6.0", ...}` | Key library versions |
| `generation_config` | `{"max_new_tokens": 512, ...}` | Inference parameters |

## 7. Environment Parity Check

Compare notebook assumptions against Kaggle's environment:

- Python version: 3.11 (Kaggle current)
- PyTorch version: ~2.6.x
- CUDA version: 12.5
- Pre-installed packages (avoid unnecessary installs that cause conflicts)
- Working directory: `/kaggle/working/` (no hardcoded local paths)
- GPU VRAM: 16GB (P100 or single T4) — will your model fit?

Use platform snapshot: `platforms/kaggle.json`

## 8. Boundary Validation Principle (S16.2)

Validate artifacts at the boundary, not at the destination:
- Local to Hub: validate JSON, check model integrity
- Hub to Kaggle: validate dataset references, verify access
- A single dry-run validation cell can surface all issues in one kernel run (S16.3)

## Output Format

```
PREFLIGHT REPORT: notebook.ipynb
Platform: kaggle
===================================
BLOCKERS (N):
  [B1] description (S-ref)
WARNINGS (N):
  [W1] description (S-ref)
INFO (N):
  [I1] description
VERDICT: PASS / FAIL (N blockers)
```

## References

- Scripts: `scripts/preflight_check.py`, `scripts/env_parity.py`
- Cheatsheet: `references/cheatsheet.md`
- Case studies: CS-06 (GPU Triton on Kaggle P100), CS-09 (Five-Failure Gauntlet — all Kaggle)
