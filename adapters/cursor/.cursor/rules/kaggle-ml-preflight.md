# kaggle-ml-preflight Rules for Cursor

## Kaggle Notebook Construction
1. temperature=0.0, do_sample=False always
2. %%writefile pattern for scripts — never logic in JSON
3. pip install and import in SEPARATE cells (no auto-restart on Kaggle)
4. All print() must have flush=True (Kaggle buffers stdout)
5. No input() — hangs Kaggle headless kernels
6. Seeds in Cell 1, GPU capability check in Cell 1
7. float16 only — P100 and T4 do not support native BFloat16
8. Output to /kaggle/working/ (auto-saved). Never copy files there.

## Before kaggle kernels push
9. ast.parse() all code, json.load() kernel-metadata.json
10. kaggle datasets list --mine — verify all dataset_sources
11. Username from kaggle config view, not paths
12. GPU capability gate: detect P100, disable torch.compile
13. No bitsandbytes for <=7B on Kaggle Python 3.11
14. .total_memory not .total_mem
15. HF token via Kaggle Secrets, or ungated mirrors
16. Quote pip versions: "pkg==1.0.0"

## Monitoring
17. kaggle kernels status, fetch ONLY after COMPLETE
18. Expect JIT silence on T4, crash on P100 with torch.compile
19. Heartbeat every 10 items (tqdm useless on Kaggle)
20. Track 30hr/week GPU quota

## Scripts (no --platform flag needed)
- preflight_check.py: Validate before push
- env_parity.py: Check Kaggle compatibility
- poll_monitor.py: Monitor running kernel
- triage.py: Classify and fix errors
