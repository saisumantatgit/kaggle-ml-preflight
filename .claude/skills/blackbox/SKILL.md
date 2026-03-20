---
name: blackbox
trigger: "After a Kaggle kernel failure (status=ERROR, traceback in logs, or unexpected behavior)"
lifecycle_stage: postmortem
description: "Structured triage using error taxonomy, Kaggle-specific patterns, and known-fix lookup from 10 case studies"
platform: kaggle
---

# Blackbox Skill — Kaggle Failure Triage

When a Kaggle kernel fails, follow this structured triage protocol. Do NOT ad-hoc debug — use the decision tree first. Every minute spent debugging without structure is quota you could save on the next push.

## Step 1: Retrieve Kaggle Logs

```bash
kaggle kernels output {username}/{kernel-slug} -p ./logs/

# Or run automated triage
python scripts/triage.py --error-log ./logs/output.log
```

## Step 2: Kaggle Triage Decision Tree

```
START: Your Kaggle kernel has failed.

1. Did the kernel reach RUNNING status?
   NO  --> Check kernel-metadata.json validity
       --> Are all dataset_sources valid Kaggle slugs? --> If no: DATA.PHANTOM (S8.1)
       --> Does username match `kaggle config view`? --> If no: DATA.USERNAME (S8.2)
       --> Is kernel-metadata.json valid JSON? --> If no: DATA.JSON (S16.1.4)
       --> Does code_file exist? --> If no: configuration error
       --> Is enable_internet true? (needed for pip install) --> If no: fix metadata
       --> See: CS-03 (Phantom Datasets — Kaggle)
   YES --> Go to 2

2. Is there ANY output in the logs?
   NO  --> How long did it run?
       --> <2 min:  Likely import failure on first cell
           --> ENV.CELL_CACHE (S14), ENV.BNB (S5), ENV.TRITON (S13)
           --> See: CS-01 (Zero Circle), CS-07 (Import Trap)
       --> 2-10 min: Possible JIT compilation (S15) or model download
           --> If P100 + torch.compile: will CRASH with GPUTooOldForTriton
           --> If T4: wait — may be legitimate compilation
       --> >10 min:  Likely hang (LOGIC.HANG or RESOURCE.TIMEOUT)
           --> See: CS-08 (Training Hang on P100)
   YES --> Go to 3

3. What is the last line of output?
   --> Contains "Error" or "Traceback": Go to 4
   --> Contains heartbeat but incomplete: LOGIC.INCOMPLETE
       --> See: CS-05 (Incomplete Safety Logic)
   --> Contains "SameFileError": LOGIC.SAMEFILE (S17.1)
       --> KAGGLE-SPECIFIC: Files in /kaggle/working/ are already there. Skip the copy.
       --> See: CS-10 (Red Team Baseline)

4. Parse the error message:
   --> ModuleNotFoundError:
       --> "triton.ops": ENV.TRITON
           KAGGLE FIX: Remove bitsandbytes. P100 CUDA 6.0 cannot run Triton. (S13, S16.1.1)
       --> Other module: ENV.CELL_CACHE or missing pip install
           FIX: Add pip install in earlier cell, ensure cell separation. (S14, S6)
           Check: Is enable_internet: true in kernel-metadata.json?

   --> AttributeError:
       --> "total_mem": Use .total_memory instead. (S16.1.2)
       --> Other: API.ATTR — check library version on Kaggle (Python 3.11, PyTorch ~2.6.x)

   --> 401 Unauthorized / 403 Forbidden:
       --> AUTH.GATED — model requires HF token. (S16.1.3)
           KAGGLE FIX: Configure token via Kaggle Secrets (Add-ons > Secrets), or use ungated mirror.

   --> JSONDecodeError:
       --> DATA.JSON — corrupt or invalid JSON artifact. (S16.1.4)
           FIX: Validate JSON before upload.

   --> TypeError + tokenizer:
       --> ENV.TOKENIZER — use_fast=False incompatibility. (S16.1.5)
           FIX: Remove use_fast=False or test locally first.

   --> SyntaxError:
       --> LOGIC.ESCAPING — string escaping in notebook generation. (S9)
           FIX: Use sovereign script pattern (%%writefile).

   --> OutOfMemoryError / CUDA out of memory:
       --> RESOURCE.OOM (S11)
           KAGGLE CONTEXT: P100 has 16GB, T4 has 16GB per device.
           7B model in FP16 = ~14GB. Add optimizer states and it OOMs.
           FIX: Reduce batch size, gradient checkpointing, quantization.

   --> GPUTooOldForTriton:
       --> RESOURCE.GPU_OLD (S13)
           KAGGLE CONTEXT: You got a P100 (CUDA 6.0). Triton needs >= 7.0.
           FIX: Set TORCH_COMPILE_DISABLE=1, torch_compile=False.
           See: CS-06 (GPU Triton — Kaggle P100)

   --> No space left on device:
       --> RESOURCE.DISK
           KAGGLE CONTEXT: 20GB output limit.
           FIX: Reduce checkpoints, save only best model.

   --> Other: UNKNOWN --> Proceed to Step 3
```

## Step 3: Structured Escalation (if error is NOVEL)

If the error does not match any known pattern, escalate with Kaggle-specific context:

```
ERROR CLASSIFICATION: UNKNOWN
Platform: kaggle
GPU: {P100 or T4x2 — check logs}
Python: 3.11
PyTorch: ~2.6.x
CUDA: 12.5
Error message: {exact error text}
Last successful output line: {line}
Time elapsed before failure: {time}
Full traceback: {traceback}
kernel-metadata.json: {contents}
```

## Kaggle Error Frequency

| Category | Subcategories | Frequency | Kaggle-Specific? |
|----------|--------------|-----------|-------------------|
| **ENV** | TRITON, BNB, TOKENIZER, CELL_CACHE, METADATA | 60% | TRITON is Kaggle P100 specific |
| **API** | ATTR, DEPRECATED | 5% | |
| **AUTH** | GATED, TOKEN, KAGGLE | 10% | Kaggle Secrets required |
| **DATA** | JSON, PHANTOM, USERNAME | 10% | Phantom datasets are Kaggle-common |
| **RESOURCE** | OOM, GPU_OLD, TIMEOUT, QUOTA, DISK | 10% | P100 VRAM + 30hr quota |
| **LOGIC** | SAMEFILE, ESCAPING, HANG, INCOMPLETE | 5% | SameFileError on /kaggle/working/ |

## Step 4: Post-Fix Protocol

After identifying and applying a fix:
1. Re-run the preflight check: `python scripts/preflight_check.py notebook.ipynb --strict`
2. Document the new error pattern in `templates/known_fixes.yaml` if novel
3. Re-push using the launch skill
4. Track quota: how many hours did this debugging cycle cost?

## References

- Script: `scripts/triage.py`
- Full taxonomy: `references/error_taxonomy.md`
- Full decision tree: `references/triage_tree.md`
- Known fixes: `templates/known_fixes.yaml`
- Case studies: CS-03 (Phantom Datasets), CS-06 (GPU Triton on P100), CS-09 (Five-Failure Gauntlet)
