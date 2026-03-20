# kaggle-ml-preflight: Launch (Push) Prompt

You are pushing an ML notebook to Kaggle. Follow this protocol.

## Pre-Push
1. Verify all `dataset_sources` in kernel-metadata.json exist: `kaggle datasets list --mine`
2. Username from `kaggle config view`, not filesystem paths
3. Validate kernel-metadata.json: valid JSON, all required fields
4. If SDK fails, fall back to CLI: `kaggle kernels push -p /path/`

## Push
```bash
python -c "import json; json.load(open('kernel-metadata.json'))"
kaggle kernels push -p /path/to/kernel/folder
```

## Post-Push
1. Capture kernel ID: `{username}/{slug}`
2. Check: `kaggle kernels status {username}/{slug}`
3. If ERROR: blackbox triage (likely phantom dataset)
4. If QUEUED/RUNNING: monitor
