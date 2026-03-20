---
name: launch
trigger: "Pushing a notebook to Kaggle via kaggle kernels push"
lifecycle_stage: launch
description: "Safe Kaggle push with phantom dataset prevention, metadata validation, and API fallback"
platform: kaggle
---

# Launch Skill — Kaggle Push

Execute this protocol when pushing a notebook to Kaggle. Every check prevents a known failure mode from the 10 case studies.

## 1. Pre-Push Validation (S8, S16.3)

Before executing `kaggle kernels push`:

### Dataset Existence Verification (S8.1)
```bash
# Verify all referenced datasets exist in your account
kaggle datasets list --mine
# Confirm every slug in kernel-metadata.json dataset_sources exists
```

Agents MUST verify that every `dataset_sources`, `kernel_sources`, and `model_sources` entry in kernel-metadata.json resolves to an actual Kaggle entity.

### Username Canonicalization (S8.2)
```bash
# Extract username from API, NEVER assume from filesystem paths
kaggle config view
```

A username mismatch (e.g., full name vs short handle) causes silent push failures that return only a generic "Conflict" error. See CS-03 (Phantom Datasets).

### kernel-metadata.json Validation (S8.3)

Validate before push:
```bash
python -c "import json; json.load(open('kernel-metadata.json'))"
```

Required fields check:
- `id`: `{username}/{kernel-slug}` — username must match API
- `code_file`: must point to an existing `.py` or `.ipynb` file
- `enable_gpu`: `true` if GPU needed
- `enable_internet`: `true` if pip install or model download needed
- `dataset_sources`: every `{username}/{dataset-slug}` must resolve
- `kernel_sources`: every `{username}/{kernel-slug}` must resolve
- `model_sources`: every `{username}/{model-slug}` must resolve

### Phantom Dataset Detection
A phantom dataset is a reference in kernel-metadata.json that does not exist on Kaggle. This causes immediate ERROR with a useless "Conflict" message. The only fix is prevention.

```python
# Validate all dataset references
import json
with open("kernel-metadata.json") as f:
    meta = json.load(f)
for ds in meta.get("dataset_sources", []):
    # Verify: kaggle datasets status {ds}
    print(f"Checking dataset: {ds}", flush=True)
```

## 2. Agent Execution Protocol (S3)

### Kaggle Push Pattern
1. **Validate**: Run all pre-push checks above
2. **Push**: `kaggle kernels push -p /path/to/kernel/folder`
3. **Confirm**: Verify push was accepted (no error response)
4. **Handoff**: Pass kernel identifier (`{username}/{slug}`) to monitor skill

### API Fallback Contract (S3.1)
If MCP/SDK authentication fails (token expired, server unreachable):
- Fall back to Kaggle CLI: `kaggle kernels push -p /path/`
- Do NOT spend cycles debugging auth when a working alternative exists
- Always maintain two paths to the same operation

## 3. Dry-Run Validation Cell (S16.3)

Inject a validation cell that checks imports, model access, and API surface WITHOUT running inference. On Kaggle, this saves quota by catching all issues in one short run:

```python
# Dry-run validation cell — runs in <30 seconds
import importlib
import json

# 1. Verify all imports
for mod in ["torch", "transformers", "peft"]:
    importlib.import_module(mod)
    print(f"OK: {mod}", flush=True)

# 2. Verify GPU access (P100 or T4)
import torch
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}", flush=True)
    print(f"VRAM: {torch.cuda.get_device_properties(0).total_memory/1e9:.1f}GB", flush=True)

# 3. Verify model access (download only, no inference)
from transformers import AutoConfig
config = AutoConfig.from_pretrained("{model_repo}")
print(f"Model config loaded: {config.model_type}", flush=True)

# 4. Verify JSON artifacts
for f in ["adapter_config.json", "metadata.json"]:
    try:
        json.load(open(f))
        print(f"JSON OK: {f}", flush=True)
    except FileNotFoundError:
        print(f"SKIP: {f} not found", flush=True)
    except json.JSONDecodeError as e:
        print(f"FAIL: {f} — {e}", flush=True)

print("DRY-RUN COMPLETE", flush=True)
```

This single cell would have surfaced all five failures from the Five-Failure Gauntlet (CS-09) in one Kaggle kernel run, saving ~30 minutes of GPU quota.

## 4. Push Command

```bash
# Validate JSON first
python -c "import json; json.load(open('kernel-metadata.json'))"

# Push to Kaggle
kaggle kernels push -p /path/to/kernel/folder
```

### Initialize metadata (if needed):
```bash
kaggle kernels init -p /path/to/kernel/folder
```

## 5. Post-Push Confirmation

After push:
1. Capture the kernel identifier: `{username}/{kernel-slug}`
2. Check initial status: `kaggle kernels status {username}/{slug}`
3. Verify status is QUEUED or RUNNING (not immediate ERROR)
4. If immediate ERROR: run blackbox skill for triage — likely phantom dataset or metadata issue
5. If QUEUED/RUNNING: hand off to monitor skill

## References

- Case studies: CS-03 (Phantom Datasets — Kaggle), CS-09 (Five-Failure Gauntlet — Kaggle)
- Monitor skill: `.claude/skills/monitor/SKILL.md`
- Preflight check: `scripts/preflight_check.py`
