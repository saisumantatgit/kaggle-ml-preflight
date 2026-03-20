---
name: handbook
trigger: "On-demand reference — when you need to understand WHY a rule exists or look up Kaggle-specific information"
lifecycle_stage: any
description: "Quick-reference cheatsheet, Kaggle glossary, and deep links to governance rules and case studies"
platform: kaggle
---

# Handbook Skill — Kaggle Reference Manual

Use this skill when you need the reasoning behind a rule, a Kaggle-specific term definition, or a quick-reference lookup.

## Quick-Reference Cheatsheet (Top 20 Kaggle Rules)

### Before Building
1. `temperature=0.0`, `do_sample=False` always (S1)
2. Sovereign script via `%%writefile`, never logic in JSON (S9)
3. Install cell and import cell MUST be separate (S12)
4. All `print()` must have `flush=True` — Kaggle buffers aggressively (S4)
5. No `input()` calls (S4)
6. Set seeds: torch, numpy, random in Cell 1 (S4)

### Before Pushing to Kaggle
7. `ast.parse()` on all .py files (S9.3)
8. `json.load()` on kernel-metadata.json and all .json artifacts (S16.2)
9. Verify dataset references exist via `kaggle datasets list --mine` (S8.1)
10. Username from `kaggle config view`, never from paths (S8.2)
11. GPU capability check in Cell 1 — P100 or T4, you cannot choose (S11.1)
12. No bitsandbytes for <=7B inference on Kaggle Python 3.11 (S16.1.1)
13. `.total_memory` not `.total_mem` (S16.1.2)
14. Use ungated mirrors or configure Kaggle Secrets for gated models (S16.1.3)
15. No `use_fast=False` with certain tokenizers (S16.1.5)
16. Quote pip versions: `"pkg==1.0.0"` — shell redirects without quotes (S16.1.6)

### While Running on Kaggle
17. Poll every 60s via `kaggle kernels status`, fetch ONLY after COMPLETE (S3, S7)
18. Expect 5-10min silence on first run with JIT on T4 (S15)
19. If P100 + torch.compile: expect GPUTooOldForTriton crash, not silence (S13)
20. Never fetch output while RUNNING — `kaggle kernels output` only after COMPLETE (S7.1)

## Kaggle Glossary

| Term | Definition |
|------|-----------|
| **kernel-metadata.json** | Kaggle-specific configuration file for `kaggle kernels push`. Contains kernel slug, dataset sources, GPU/internet flags. Must be valid JSON. |
| **Kaggle Secrets** | Kaggle's secure credential storage (Add-ons > Secrets). Required for HF tokens on gated models since Kaggle kernels cannot use interactive login. |
| **Phantom Dataset** | A dataset_sources entry in kernel-metadata.json that does not exist on Kaggle. Causes generic "Conflict" error with no useful diagnostic. (S8) |
| **P100 Trap** | Kaggle may assign a P100 (CUDA 6.0) instead of T4. P100 cannot run Triton, torch.compile, or BFloat16. Must detect and degrade gracefully. |
| **30hr Quota** | Kaggle provides 30 hours/week of GPU time. Every failed kernel that reaches RUNNING consumes quota permanently. Resets weekly. |
| **Sovereign Script** | Standalone `.py` file; notebook only writes and executes it via `%%writefile`. Prevents escaping hell. (S9) |
| **Deterministic Mandate** | All inference uses `temperature=0.0` and `do_sample=False`. (S1) |
| **Cleanse Pattern** | Pip uninstall-then-reinstall resolving corrupted metadata in Python 3.11+. (S2.A) |
| **Provenance Metadata** | 10-field record (git hash, GPU type, etc.) captured at execution time. (S4.4) |
| **Poll-Then-Fetch** | Poll `kaggle kernels status` for COMPLETE before retrieving outputs with `kaggle kernels output`. (S3, S7) |
| **Evaluation Heartbeat** | Explicit `print(..., flush=True)` every N items. tqdm is useless on Kaggle (stderr buffered). (S4.5) |
| **Zero Circle** | Notebook runs for hours showing RUNNING but produces zero output. (S6) |
| **Five-Failure Gauntlet** | 5 consecutive Kaggle failures, each a distinct env mismatch. All preventable with preflight. (S16) |
| **Cell Separation Mandate** | `pip install` and `import` in different cells. (S12) |
| **Boundary Validation** | Validate artifacts before push, not on Kaggle. (S16.2) |
| **Graceful Degradation** | Disable torch.compile when P100 assigned (CUDA 6.0 < Triton min 7.0). (S11.2) |
| **Full Armor Injection** | Copy ALL logic to cloud notebooks, never partial. (S10.1) |
| **Environment Parity** | Dev env (macOS, no GPU) vs Kaggle (Linux, Python 3.11, CUDA 12.5). (PIR-003) |
| **/kaggle/working/** | Kaggle's working directory. Auto-saved as kernel output. Never copy files here — they already are. (S17.1) |
| **/kaggle/input/** | Where Kaggle mounts dataset_sources. Path is `/kaggle/input/{dataset-slug}/`. |
| **enable_internet** | kernel-metadata.json flag. Must be `true` for pip install and gated model downloads. |

## Case Study Index (Kaggle-Featured First)

### Featured (Kaggle-Specific)
| ID | Title | Taxonomy | Key Lesson |
|----|-------|----------|------------|
| **CS-03** | **Phantom Dataset References** | DATA.PHANTOM, DATA.USERNAME | Verify all Kaggle dataset/kernel references before push |
| **CS-06** | **GPUTooOldForTriton Cascade** | RESOURCE.GPU_OLD, ENV.TRITON | Kaggle P100 (CUDA 6.0) cannot run Triton |
| **CS-09** | **Five-Failure Gauntlet** | ENV.*, API.*, AUTH.*, DATA.* | 5 consecutive Kaggle failures, all preventable |

### Additional Case Studies
| ID | Title | Taxonomy | Key Lesson |
|----|-------|----------|------------|
| CS-01 | Zero Circle Silent Failure | LOGIC.HANG, ENV.CELL_CACHE | Missing dependency = silent hang |
| CS-02 | Asynchronous Race Conditions | LOGIC.ESCAPING | Never fetch while RUNNING |
| CS-04 | String Escaping Hell | LOGIC.ESCAPING | Never construct logic in JSON |
| CS-05 | Incomplete Safety Logic | LOGIC.INCOMPLETE | Copy ALL logic, not partial |
| CS-07 | Import-After-Install Trap | ENV.CELL_CACHE | Separate install and import cells |
| CS-08 | Silent Training Hang | LOGIC.HANG | JIT compilation causes silence |
| CS-10 | Red Team Baseline | LOGIC.SAMEFILE, LOGIC.INCOMPLETE | /kaggle/working/ awareness |

## Governance Section Index

| Section | Topic |
|---------|-------|
| S1 | Deterministic Mandate |
| S2 | Environment Hardening |
| S3 | Agent Execution Protocol |
| S4 | Construction Checklist |
| S5 | Common Pitfalls |
| S6-S10 | Case Studies (Zero Circle through Toy Router) |
| S11 | GPU Capability Contracts |
| S12 | Cell Separation Mandate |
| S13-S17 | Case Studies (GPU Triton through Red Team Baseline) |

## Deep References

- GPU matrix: `references/gpu_matrix.md`
- Error taxonomy: `references/error_taxonomy.md`
- Triage tree: `references/triage_tree.md`
- Full cheatsheet: `references/cheatsheet.md`
- Full glossary: `references/glossary.md`
