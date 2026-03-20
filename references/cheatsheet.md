# kaggle-ml-preflight Cheatsheet v1.0

## BEFORE BUILDING (for Kaggle)
```
temperature=0.0, do_sample=False always                    (S1)
Sovereign script via %%writefile, never JSON logic          (S9)
Install cell and import cell MUST be separate               (S12)
All print() must have flush=True (Kaggle buffers hard)      (S4)
No input() calls (hangs Kaggle headless kernels)            (S4)
Set seeds: torch, numpy, random in Cell 1                   (S4)
Use float16 not bfloat16 (Kaggle GPUs lack BF16)            (S2.B)
```

## BEFORE PUSHING TO KAGGLE
```
ast.parse() on all .py files                                (S9.3)
json.load() on kernel-metadata.json + all .json artifacts   (S16.2)
kaggle datasets list --mine (verify all references)         (S8.1)
Username from kaggle config view, never from paths          (S8.2)
GPU capability check in Cell 1 (P100 or T4, can't choose)  (S11.1)
No bitsandbytes for <=7B inference on Kaggle                (S16.1.1)
.total_memory not .total_mem                                (S16.1.2)
HF token via Kaggle Secrets, or use ungated mirrors         (S16.1.3)
No use_fast=False with certain tokenizers                   (S16.1.5)
Quote pip versions: "pkg==1.0.0" (shell redirect!)          (S16.1.6)
enable_internet: true in kernel-metadata.json               (S8.3)
enable_gpu: true in kernel-metadata.json                    (S8.3)
```

## WHILE RUNNING ON KAGGLE
```
Poll via kaggle kernels status, fetch ONLY after COMPLETE   (S3, S7)
Expect 5-10min silence on first run (JIT on T4)             (S15)
P100 + torch.compile = GPUTooOldForTriton crash             (S13)
Heartbeat every 10 items (tqdm useless on Kaggle)           (S4.5)
Never fetch output while RUNNING                            (S7.1)
Track GPU hours — 30hr/week quota is precious               (quota)
```

## AFTER KAGGLE FAILURE
```
kaggle kernels output user/slug -p ./logs/                  (S5)
Classify error: ENV/API/AUTH/DATA/RESOURCE/LOGIC
ENV errors are 60% of failures — check env first
SameFileError = already in /kaggle/working/                 (S17.1)
Conflict error = phantom dataset in metadata                (S8.1)
GPUTooOldForTriton = P100 assigned                          (S13)
```

## PROVENANCE (every Kaggle run)
```
git_commit, model_repo, model_revision, evaluator_file,
input_file, notebook_slug, gpu_type, gpu_vram_gb,
package_versions, generation_config                         (S4.4)
```

## SCRIPTS (no --platform needed)
```
python scripts/preflight_check.py nb.ipynb --strict
python scripts/env_parity.py nb.ipynb
python scripts/poll_monitor.py --kernel-id user/slug
python scripts/triage.py --error-log output.log
```
