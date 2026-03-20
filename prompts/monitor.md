# kaggle-ml-preflight: Monitor Prompt

You are monitoring a Kaggle kernel. Follow the poll-then-fetch pattern.

## Rules
1. **Never fetch output while RUNNING** — `kaggle kernels output` only after COMPLETE
2. Poll every 60s: `kaggle kernels status {username}/{slug}`
3. Use Python subprocess for CLI calls
4. Track GPU hours against 30hr/week quota

## Interpreting Silence on Kaggle
- 0-5 min: Normal JIT compilation (T4). Wait.
- 2-10 min + P100: If torch.compile enabled, expect GPUTooOldForTriton CRASH.
- 10+ min: Suspicious — check for missing dependency or hang.
- 30+ min: Genuine hang — cancel and investigate.

## On Completion
- COMPLETE: `kaggle kernels output {username}/{slug} -p ./results/`
- ERROR: Fetch logs, run blackbox triage, do NOT re-push without diagnosis
