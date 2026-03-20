# Kaggle Triage Decision Tree

Structured error diagnosis for failed Kaggle kernels. Start from the top and follow branches.

## The Tree

```
START: Your Kaggle kernel has failed.
|
1. Did the kernel reach RUNNING status?
|
+-- NO
|   |
|   +-- Was there an immediate ERROR from kaggle kernels push?
|   |   |
|   |   +-- YES: Check kernel-metadata.json
|   |   |   +-- Are all dataset_sources valid Kaggle slugs? --> If no: DATA.PHANTOM (S8.1)
|   |   |   +-- Does username match kaggle config view? --> If no: DATA.USERNAME (S8.2)
|   |   |   +-- Is kernel-metadata.json valid JSON? --> If no: DATA.JSON (S16.1.4)
|   |   |   +-- Does code_file exist? --> If no: configuration error
|   |   |   +-- Is enable_internet true? --> If no: pip install will fail
|   |   |
|   |   +-- NO (QUEUED indefinitely):
|   |       +-- Kaggle queue backlog (wait 5-10 minutes)
|   |       +-- GPU quota exhausted: RESOURCE.QUOTA (check kaggle.com quota page)
|   |
+-- YES
    |
    2. Is there ANY output in the logs?
    |
    +-- NO (zero output)
    |   |
    |   +-- How long did it run before failing/stopping?
    |       |
    |       +-- < 2 minutes:
    |       |   +-- Likely immediate crash on first cell
    |       |   +-- Check: ENV.CELL_CACHE (import failure, S14)
    |       |   +-- Check: ENV.BNB (bitsandbytes conflict, S5)
    |       |   +-- Check: ENV.TRITON (triton.ops missing, S13)
    |       |   +-- Check: Is enable_internet: true? (needed for pip install)
    |       |   +-- See: CS-01 (Zero Circle), CS-07 (Import Trap)
    |       |
    |       +-- 2-10 minutes:
    |       |   +-- IF P100 + torch.compile: GPUTooOldForTriton CRASH (not hang)
    |       |   +-- IF T4: Possible JIT compilation (S15) — this is normal
    |       |   +-- Possible large model download (if enable_internet: true)
    |       |   +-- ACTION: Wait. Check again after 10 minutes.
    |       |
    |       +-- > 10 minutes:
    |       |   +-- Likely genuine hang: LOGIC.HANG
    |       |   +-- Check: Missing dependency causing silent failure
    |       |   +-- See: CS-08 (Silent Training Hang)
    |       |
    |       +-- > 30 minutes with no output:
    |           +-- Almost certainly a hang or infinite loop
    |           +-- ACTION: Cancel kernel and investigate
    |
    +-- YES (some output exists)
        |
        3. Did the notebook complete all expected work?
        |
        +-- YES but status is ERROR:
        |   +-- Check last cell for post-processing errors
        |   +-- Common on Kaggle: LOGIC.SAMEFILE on /kaggle/working/ (S17.1)
        |   +-- The actual work may have completed successfully
        |   +-- See: CS-10 (Red Team Baseline)
        |
        +-- NO (incomplete / crashed mid-execution):
            |
            4. What does the error message say?
            |
            +-- ModuleNotFoundError:
            |   +-- "triton.ops" --> ENV.TRITON (S13, S16.1.1)
            |   |   FIX: Remove bitsandbytes, use float16 directly
            |   +-- Other module --> ENV.CELL_CACHE (S14) or missing install
            |       FIX: Add pip install in earlier cell, check enable_internet
            |
            +-- AttributeError:
            |   +-- "total_mem" --> API.ATTR (S16.1.2)
            |   |   FIX: Use .total_memory
            |   +-- Other --> Check Kaggle's PyTorch ~2.6.x API
            |
            +-- 401 / 403 / Unauthorized:
            |   +-- HuggingFace model --> AUTH.GATED (S16.1.3)
            |   |   FIX: Configure HF token via Kaggle Secrets or use ungated mirror
            |   +-- Kaggle API --> AUTH.KAGGLE
            |       FIX: Check kaggle.json credentials
            |
            +-- JSONDecodeError:
            |   +-- DATA.JSON (S16.1.4)
            |       FIX: Validate JSON files before upload
            |
            +-- TypeError + tokenizer:
            |   +-- ENV.TOKENIZER (S16.1.5)
            |       FIX: Remove use_fast=False
            |
            +-- SyntaxError:
            |   +-- LOGIC.ESCAPING (S9)
            |       FIX: Use sovereign script (%%writefile)
            |
            +-- OutOfMemoryError / CUDA out of memory:
            |   +-- RESOURCE.OOM (S11)
            |       Kaggle: P100=16GB, T4=16GB per device
            |       FIX: Reduce batch size, gradient checkpointing, quantization
            |
            +-- GPUTooOldForTriton:
            |   +-- RESOURCE.GPU_OLD (S13)
            |       Kaggle: You got a P100 (CUDA 6.0)
            |       FIX: TORCH_COMPILE_DISABLE=1, torch_compile=False
            |
            +-- SameFileError:
            |   +-- LOGIC.SAMEFILE (S17.1)
            |       Kaggle: /kaggle/working/ IS the output dir. Skip copy.
            |
            +-- No space left on device:
            |   +-- RESOURCE.DISK
            |       Kaggle: 20GB output limit
            |       FIX: Reduce checkpoints, save only best model
            |
            +-- Other / Unrecognized:
                +-- UNKNOWN
                +-- Collect: GPU type, Python 3.11, PyTorch ~2.6.x, CUDA 12.5,
                    kernel-metadata.json, full traceback
```

## Quick Pattern Lookup (Kaggle)

| If you see... | It is probably... | Kaggle Fix |
|---------------|-------------------|------------|
| `triton.ops` | ENV.TRITON | Remove bitsandbytes (P100 can't run Triton) |
| `total_mem` | API.ATTR | Use `.total_memory` |
| `401 Unauthorized` + HF | AUTH.GATED | Kaggle Secrets or ungated mirror |
| `Conflict` (on push) | DATA.PHANTOM | Verify dataset slugs exist |
| `SameFileError` | LOGIC.SAMEFILE | Skip copy — /kaggle/working/ IS output |
| `GPUTooOldForTriton` | RESOURCE.GPU_OLD | TORCH_COMPILE_DISABLE=1 |
| `CUDA out of memory` | RESOURCE.OOM | Reduce batch size (P100/T4 = 16GB) |
| Zero output for hours | LOGIC.HANG | Check imports and deps |
| `No space left` | RESOURCE.DISK | Kaggle 20GB limit — fewer checkpoints |
