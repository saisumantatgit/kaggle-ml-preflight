# Kaggle Error Taxonomy

6 categories, 22 subcategories for classifying Kaggle kernel failures. Kaggle-specific patterns are marked with [K].

## Category Overview

| Category | Description | Frequency | Kaggle-Specific Notes |
|----------|-------------|-----------|----------------------|
| **ENV** | Environment mismatch | 60% | [K] Triton fails on P100, BNB conflicts on Python 3.11 |
| **API** | API surface error | 5% | .total_mem vs .total_memory on PyTorch ~2.6.x |
| **AUTH** | Authentication failure | 10% | [K] Kaggle Secrets required for HF tokens |
| **DATA** | Data artifact error | 10% | [K] Phantom datasets in kernel-metadata.json |
| **RESOURCE** | Hardware/quota exhaustion | 10% | [K] P100 16GB VRAM, 30hr/week quota, 20GB disk |
| **LOGIC** | Script logic bug | 5% | [K] SameFileError on /kaggle/working/ |

## Full Taxonomy

### ENV — Environment Errors

| Subcategory | Pattern | Kaggle-Specific? | Case Study | Detection |
|-------------|---------|-------------------|------------|-----------|
| ENV.TRITON | `ModuleNotFoundError: triton.ops` | [K] P100 CUDA 6.0 | CS-06 | EASY |
| ENV.BNB | `bitsandbytes` version conflict | [K] Python 3.11 | CS-09 | EASY |
| ENV.XFORMERS | `xformers` build/import failure | | — | EASY |
| ENV.TOKENIZER | `use_fast=False` + TypeError | | CS-09 | MEDIUM |
| ENV.CELL_CACHE | `ImportError` after pip install in same cell | [K] No auto-restart | CS-07 | MEDIUM |
| ENV.METADATA | `importlib-metadata` corruption | [K] Python 3.11 | — | MEDIUM |

### API — API Surface Errors

| Subcategory | Pattern | Case Study | Detection |
|-------------|---------|------------|-----------|
| API.ATTR | `AttributeError` on torch/transformers API | CS-09 | EASY |
| API.DEPRECATED | `DeprecationWarning` + subsequent error | — | MEDIUM |

### AUTH — Authentication Errors

| Subcategory | Pattern | Kaggle-Specific? | Case Study | Detection |
|-------------|---------|-------------------|------------|-----------|
| AUTH.GATED | `401 Unauthorized` on HuggingFace | [K] No default HF token | CS-09 | EASY |
| AUTH.TOKEN | Token expired or missing | | — | EASY |
| AUTH.KAGGLE | Kaggle API auth failure | [K] kaggle.json | — | EASY |

### DATA — Data Artifact Errors

| Subcategory | Pattern | Kaggle-Specific? | Case Study | Detection |
|-------------|---------|-------------------|------------|-----------|
| DATA.JSON | `JSONDecodeError` | | CS-09 | EASY |
| DATA.PHANTOM | Dataset/kernel reference not found | [K] kernel-metadata.json | CS-03 | MEDIUM |
| DATA.USERNAME | Username mismatch in slug | [K] kaggle config view | CS-03 | HARD |
| DATA.CORRUPT | File exists but content invalid | | CS-09 | MEDIUM |

### RESOURCE — Resource Errors

| Subcategory | Pattern | Kaggle-Specific? | Case Study | Detection |
|-------------|---------|-------------------|------------|-----------|
| RESOURCE.OOM | `OutOfMemoryError` / `CUDA out of memory` | [K] P100/T4 16GB | — | EASY |
| RESOURCE.GPU_OLD | `GPUTooOldForTriton` | [K] P100 CUDA 6.0 | CS-06 | EASY |
| RESOURCE.TIMEOUT | Exceeded 12-hour limit | [K] 12hr max | CS-08 | EASY |
| RESOURCE.QUOTA | 30hr/week GPU quota exhausted | [K] Weekly reset | — | EASY |
| RESOURCE.DISK | `No space left on device` | [K] 20GB output limit | — | EASY |

### LOGIC — Script Logic Errors

| Subcategory | Pattern | Kaggle-Specific? | Case Study | Detection |
|-------------|---------|-------------------|------------|-----------|
| LOGIC.SAMEFILE | `SameFileError` from shutil | [K] /kaggle/working/ | CS-10 | EASY |
| LOGIC.ESCAPING | `SyntaxError` from notebook generation | | CS-04 | MEDIUM |
| LOGIC.HANG | No output for extended period | | CS-01, CS-08 | HARD |
| LOGIC.INCOMPLETE | Partial output / missing expected artifacts | | CS-05 | MEDIUM |

## Severity Definitions

| Severity | Meaning | Action |
|----------|---------|--------|
| **BLOCKER** | Prevents execution or produces invalid results | Must fix before kaggle kernels push |
| **WARNING** | May cause issues depending on GPU assignment | Review and fix if applicable |
| **INFO** | Informational finding | No action required |
