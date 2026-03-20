# kaggle-ml-preflight: Blackbox (Postmortem) Prompt

A Kaggle kernel has failed. Follow structured triage — do NOT ad-hoc debug.

## Protocol
1. Retrieve logs: `kaggle kernels output {username}/{slug} -p ./logs/`
2. Classify using taxonomy: ENV / API / AUTH / DATA / RESOURCE / LOGIC
3. Check known fixes in `templates/known_fixes.yaml`
4. If novel: collect Kaggle context (P100/T4, Python 3.11, PyTorch ~2.6.x, CUDA 12.5)

## Top Kaggle Fixes
| Error | Kaggle Fix |
|-------|-----------|
| `triton.ops` not found | Remove bitsandbytes (P100 CUDA 6.0) |
| `.total_mem` AttributeError | Use `.total_memory` |
| 401 on HuggingFace | Kaggle Secrets or ungated mirror |
| `Conflict` on push | Phantom dataset — verify slugs |
| `SameFileError` | Skip copy — /kaggle/working/ IS output |
| `GPUTooOldForTriton` | TORCH_COMPILE_DISABLE=1 |
| `CUDA out of memory` | Reduce batch (P100/T4 = 16GB) |

## After fixing: re-run preflight, re-push, track quota cost.
