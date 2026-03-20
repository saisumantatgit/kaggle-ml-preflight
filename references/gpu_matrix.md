# Kaggle GPU Capability Matrix

Reference for the two GPU options available on Kaggle, their capabilities, and framework compatibility.

## Kaggle GPU Options

| GPU | CUDA Cap | VRAM | Assignment | Safe Frameworks | Unsafe Frameworks | Common Models That Fit |
|-----|----------|------|------------|-----------------|-------------------|----------------------|
| **P100** | 6.0 | 16 GB | Auto | Base PyTorch, FP16 | Triton, torch.compile, xformers, BF16 | <=7B FP16 (tight) |
| **T4 x2** | 7.5 | 16 GB each | Auto | Triton, torch.compile, FP16 | xformers (flash), BF16 | <=7B FP16, <=13B INT4 |

**You cannot choose your GPU.** Kaggle auto-assigns P100 or T4x2. Your code MUST handle both.

## Framework Minimum Requirements

| Framework | Min CUDA Cap | P100 (6.0)? | T4 (7.5)? | Failure Mode | Governance Ref |
|-----------|-------------|-------------|-----------|--------------|----------------|
| Triton | 7.0 | FAILS | OK | `GPUTooOldForTriton` crash | S11, S13 |
| torch.compile | 7.0 | FAILS | OK | Silent fallback or crash | S11 |
| xformers (flash attention) | 7.5+ | FAILS | Marginal | Build failure / ImportError | S5 |
| BFloat16 native | 8.0+ | FAILS | FAILS | Silent precision loss or error | S2.B |

## VRAM Estimation for Kaggle

| Model Size | FP16 | INT8 | INT4 | Fits P100? (16GB) | Fits T4? (16GB) | Fits T4x2? (32GB) |
|------------|------|------|------|-------------------|-----------------|---------------------|
| 1B | 2 GB | 1 GB | 0.5 GB | YES | YES | YES |
| 3B | 6 GB | 3 GB | 1.5 GB | YES | YES | YES |
| 7B | 14 GB | 7 GB | 3.5 GB | TIGHT (inference only) | TIGHT | YES |
| 13B | 26 GB | 13 GB | 6.5 GB | NO | NO (INT8 tight) | YES (INT4 or INT8) |
| 70B | 140 GB | 70 GB | 35 GB | NO | NO | NO |

**Critical**: Training requires 2-4x inference VRAM. A 7B model that barely fits for inference will OOM during training.

## Preflight GPU Validation Code (S11.1)

```python
import torch, os

if torch.cuda.is_available():
    cap = torch.cuda.get_device_capability(0)
    props = torch.cuda.get_device_properties(0)
    print(f"GPU: {props.name}", flush=True)
    print(f"CUDA Capability: {cap[0]}.{cap[1]}", flush=True)
    print(f"VRAM: {props.total_memory / 1e9:.1f} GB", flush=True)

    if cap[0] < 7:
        print("P100 DETECTED — disabling Triton and torch.compile", flush=True)
        os.environ["TORCH_COMPILE_DISABLE"] = "1"
    if cap[0] < 8:
        print("No native BFloat16 — using float16", flush=True)
```

## Graceful Degradation Code (S11.2)

```python
import os
import torch

cap = torch.cuda.get_device_capability(0) if torch.cuda.is_available() else (0, 0)

if cap[0] < 7:
    # P100 path
    os.environ["TORCH_COMPILE_DISABLE"] = "1"
    os.environ["UNSLOTH_DISABLE_TORCH_COMPILE"] = "1"
    compute_dtype = torch.float16
elif cap[0] < 8:
    # T4 path
    compute_dtype = torch.float16
else:
    # Not reachable on Kaggle, but safe fallback
    compute_dtype = torch.bfloat16
```
