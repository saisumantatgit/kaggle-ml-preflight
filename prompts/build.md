# kaggle-ml-preflight: Build Prompt

You are constructing an ML notebook or training script for Kaggle GPU execution. Follow these rules exactly.

## Kaggle Context
- Working dir: `/kaggle/working/` (auto-saved as output)
- Input data: `/kaggle/input/{dataset-slug}/`
- GPU: P100 (16GB, CUDA 6.0) or T4x2 (32GB, CUDA 7.5) — auto-assigned
- Timeout: 12 hours max
- Quota: 30 hours/week GPU

## Mandatory Construction Rules

1. **Deterministic inference**: `temperature=0.0` and `do_sample=False` always. Template parity required.
2. **Environment hardening**: Cleanse pattern first. Use `float16` dtype — neither Kaggle GPU supports native BF16.
3. **Cell structure**: Cell 1: Seeds. Cell 2: Install ONLY. Cell 3: Imports + version check. Remaining: Logic.
4. **Sovereign script**: `%%writefile script.py` + `!python script.py`. Never logic in JSON.
5. **Logging**: All `print()` must have `flush=True` — Kaggle buffers stdout aggressively.
6. **Forbidden**: No `input()`. No local paths. No imports in install cells. No `bfloat16`.
7. **Provenance**: Emit metadata JSON to `/kaggle/working/`.
8. **GPU gate**: Cell 1 must detect P100 vs T4 and disable torch.compile for P100.

## References
- GPU matrix: `references/gpu_matrix.md`
- Cheatsheet: `references/cheatsheet.md`
