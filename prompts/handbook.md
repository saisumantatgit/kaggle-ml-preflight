# kaggle-ml-preflight: Handbook (Reference) Prompt

Look up Kaggle-specific rules, case studies, or term definitions.

## Available Resources
- **Cheatsheet**: Top 20 Kaggle rules — `references/cheatsheet.md`
- **Glossary**: Kaggle terms (kernel-metadata.json, Kaggle Secrets, etc.) — `references/glossary.md`
- **GPU Matrix**: P100 and T4 capabilities — `references/gpu_matrix.md`
- **Error Taxonomy**: 6 categories, Kaggle-specific patterns marked — `references/error_taxonomy.md`
- **Triage Tree**: Kaggle-first decision tree — `references/triage_tree.md`
- **Case Studies**: 10 analyses (CS-03, CS-06, CS-09 are Kaggle-featured) — `case_studies/`
- **Known Fixes**: Error to fix mapping — `templates/known_fixes.yaml`

## Key Kaggle Facts
- Python 3.11, PyTorch ~2.6.x, CUDA 12.5
- GPU: P100 (16GB, CUDA 6.0) or T4x2 (32GB, CUDA 7.5) — auto-assigned
- 30hr/week GPU quota, 12hr session max, 20GB output limit
- Working dir: /kaggle/working/ (auto-saved)
- Input data: /kaggle/input/{slug}/
- HF token: Kaggle Secrets only
- Push: kaggle kernels push -p /path/
