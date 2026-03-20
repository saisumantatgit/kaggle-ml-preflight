# kaggle-ml-preflight: Generic LLM Integration

This guide explains how to use kaggle-ml-preflight with any LLM-powered coding tool.

## Architecture

kaggle-ml-preflight has three layers:

1. **Universal prompts** (`prompts/`): Pure markdown, works with any LLM
2. **Scripts** (`scripts/`): Plain Python, no ML framework dependencies
3. **References** (`references/`, `case_studies/`): Kaggle-specific knowledge base

## Integration Steps

### For any LLM chat/agent tool:

1. **Copy the prompt** for the lifecycle stage from `prompts/`
2. **Paste as system context** in your LLM tool
3. **Run scripts** — no --platform flag needed:
   ```bash
   python scripts/preflight_check.py notebook.ipynb --strict
   python scripts/env_parity.py notebook.ipynb
   ```
4. **Reference docs** are in `references/` — all Kaggle-specific

### For CI/CD pipelines:

```bash
# Pre-push hook for Kaggle kernels
python scripts/preflight_check.py $NOTEBOOK --strict
if [ $? -ne 0 ]; then
    echo "Kaggle preflight failed. Fix blockers before kaggle kernels push."
    exit 1
fi
```
