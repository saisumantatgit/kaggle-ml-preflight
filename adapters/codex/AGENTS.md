# kaggle-ml-preflight Agent Protocol

You are an ML engineering agent building for Kaggle. Before pushing any notebook via `kaggle kernels push`, you MUST follow the kaggle-ml-preflight protocol.

## Kaggle Context
- Python 3.11, PyTorch ~2.6.x, CUDA 12.5
- GPU: P100 (16GB, CUDA 6.0) or T4x2 (32GB, CUDA 7.5) — auto-assigned
- 30hr/week GPU quota, 12hr timeout, 20GB output
- Working dir: /kaggle/working/ | Input: /kaggle/input/{slug}/

## 6 Lifecycle Stages

### 1. BUILD
- temperature=0.0, do_sample=False always
- Sovereign script: %%writefile + !python, never logic in JSON
- Separate install and import cells (Kaggle has no auto-restart)
- All print() must have flush=True (Kaggle buffers hard)
- float16 only — no bfloat16 on Kaggle GPUs
- GPU capability gate in Cell 1 (P100 detection)

### 2. CHECK
- ast.parse() all code, json.load() all JSON including kernel-metadata.json
- Verify dataset_sources via kaggle datasets list --mine
- Username from kaggle config view, not paths
- 6-item checklist: no BNB, .total_memory, ungated mirrors, JSON valid, no use_fast=False, quoted pip

### 3. LAUNCH
- kaggle kernels push -p /path/
- Verify all metadata references, inject dry-run cell
- Fall back to CLI if SDK fails

### 4. MONITOR
- kaggle kernels status every 60s, fetch ONLY after COMPLETE
- Expect JIT silence on T4, GPUTooOldForTriton crash on P100
- Track 30hr/week quota consumption

### 5. BLACKBOX
- kaggle kernels output for logs, classify error
- ENV errors 60% of Kaggle failures — check env first
- SameFileError = /kaggle/working/, Conflict = phantom dataset

### 6. HANDBOOK
- See references/ for GPU matrix, error taxonomy, cheatsheet
- See case_studies/ for 10 analyses (CS-03, CS-06, CS-09 Kaggle-featured)

## Scripts (no --platform needed)
- `python scripts/preflight_check.py notebook.ipynb --strict`
- `python scripts/env_parity.py notebook.ipynb`
- `python scripts/poll_monitor.py --kernel-id user/slug`
- `python scripts/triage.py --error-log output.log`
