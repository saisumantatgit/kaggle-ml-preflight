# Kaggle Glossary

Definitions of key terms used throughout kaggle-ml-preflight. All terms are specific to or contextualized for Kaggle.

| Term | Definition | Origin |
|------|-----------|--------|
| **kernel-metadata.json** | Kaggle-specific configuration file required for `kaggle kernels push`. Contains kernel slug, dataset sources, GPU/internet flags, code file reference. Must be valid JSON with correct username. | Kaggle API |
| **Kaggle Secrets** | Kaggle's secure credential storage accessible via Add-ons > Secrets. Required for HF tokens since Kaggle kernels cannot use interactive `huggingface_hub.login()`. Access via `from kaggle_secrets import UserSecretsClient`. | Kaggle platform |
| **/kaggle/working/** | Kaggle's working directory. Files written here are automatically saved as kernel output. NEVER copy files to this directory — they are already there (causes SameFileError). | Kaggle platform |
| **/kaggle/input/** | Where Kaggle mounts datasets referenced in kernel-metadata.json `dataset_sources`. Path format: `/kaggle/input/{dataset-slug}/`. Read-only. | Kaggle platform |
| **enable_internet** | Boolean flag in kernel-metadata.json. Must be `true` for pip install, gated model downloads, or any network access during kernel execution. | Kaggle API |
| **enable_gpu** | Boolean flag in kernel-metadata.json. Set to `true` to request GPU. Cannot select P100 vs T4 — Kaggle auto-assigns. | Kaggle API |
| **P100 Trap** | Kaggle may assign a P100 (CUDA 6.0) instead of T4 (CUDA 7.5). P100 cannot run Triton, torch.compile, or BFloat16. Code MUST detect and degrade gracefully. | CS-06 |
| **30hr Quota** | Kaggle provides 30 hours/week of GPU time. Every failed kernel that reaches RUNNING consumes quota permanently. Resets weekly (typically Saturday UTC). | Kaggle platform |
| **Phantom Dataset** | A `dataset_sources` entry in kernel-metadata.json that does not exist on Kaggle. Causes generic "Conflict" error with no useful diagnostic. Only detectable by pre-push validation. | S8, CS-03 |
| **Sovereign Script** | A standalone `.py` file containing all execution logic. The notebook only writes it via `%%writefile` and executes it with `!python`. Prevents string escaping collisions. | S9 |
| **Deterministic Mandate** | All model inference uses `temperature=0.0` and `do_sample=False` for reproducible outputs. | S1 |
| **Cleanse Pattern** | Pip uninstall-then-reinstall sequence resolving corrupted package metadata in Kaggle's Python 3.11 environment. | S2.A |
| **Provenance Metadata** | 10-field record captured at execution time: git_commit, model_repo, model_revision, evaluator_file, input_file, notebook_slug, gpu_type, gpu_vram_gb, package_versions, generation_config. | S4.4 |
| **Poll-Then-Fetch** | Poll `kaggle kernels status` for COMPLETE before retrieving outputs with `kaggle kernels output`. Violating this causes race conditions. | S3, S7 |
| **Evaluation Heartbeat** | Explicit `print(..., flush=True)` every N items during evaluation. tqdm writes to stderr which Kaggle buffers aggressively — only stdout heartbeats are reliable. | S4.5 |
| **Zero Circle** | Kernel runs for hours showing RUNNING but produces zero output. Caused by silent import failures or undetected hangs. | S6, CS-01 |
| **Five-Failure Gauntlet** | Pattern where 5 consecutive Kaggle submissions fail, each revealing a distinct environment mismatch. All preventable with preflight checks. | S16, CS-09 |
| **Cell Separation Mandate** | `pip install` and `import` must be in different notebook cells. Kaggle headless kernels have no auto-restart prompt. | S12 |
| **Boundary Validation** | Validate artifacts at the point they cross a boundary (local to Kaggle), not on Kaggle. Catches errors before they consume GPU quota. | S16.2 |
| **Graceful Degradation** | Disable torch.compile and Triton when Kaggle assigns a P100 (CUDA 6.0 < minimum 7.0). | S11.2 |
| **Environment Parity** | Dev environment (macOS, no GPU) vs Kaggle (Linux, Python 3.11, CUDA 12.5, P100/T4). The gap causes the Five-Failure Gauntlet. | PIR-003 |
| **kaggle kernels push** | CLI command to push a notebook to Kaggle for execution. Requires kernel-metadata.json + code file in the specified folder. | Kaggle API |
| **kaggle kernels status** | CLI command to check a running kernel's status. Returns: queued, running, complete, error, cancelAcknowledged. | Kaggle API |
