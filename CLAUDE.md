# kaggle-ml-preflight — Internal Architecture

## What This Is

kaggle-ml-preflight is a Kaggle-native ML engineering plugin that converts 10 case studies, 3 post-incident reviews, and 6 months of Kaggle GPU failures into 6 executable skills that fire at the right moment in the Kaggle kernel lifecycle.

This is a Kaggle-native derivative of ml-preflight — NOT a generic tool with Kaggle bolted on. Every default, every example, every check is pre-configured for Kaggle.

## Kaggle Context (Always Active)

- Platform: Kaggle (always)
- Python: 3.11
- PyTorch: ~2.6.x
- CUDA: 12.5
- GPU: P100 (16GB, CUDA 6.0) or T4x2 (32GB, CUDA 7.5) — auto-assigned
- Quota: 30hr/week GPU
- Timeout: 12hr max
- Working dir: /kaggle/working/ (auto-saved)
- Input: /kaggle/input/{slug}/
- Output limit: 20GB

## Lifecycle

```
build --> check --> launch --> monitor --> (fail?) --> blackbox
  1         2         3          4                       5

                   + handbook (reference, on-demand)
                         6
```

## 6 Skills

| Skill | Trigger | Key Kaggle Governance |
|-------|---------|----------------------|
| **build** | Constructing a notebook | P100/T4 dtype selection, /kaggle/working/ awareness, Kaggle Secrets |
| **check** | Before kaggle kernels push | 6-item Kaggle checklist, kernel-metadata.json validation |
| **launch** | Pushing to Kaggle | Phantom dataset detection, username canonicalization |
| **monitor** | After push | 30hr quota tracking, P100 crash vs T4 JIT |
| **blackbox** | After failure | Kaggle-specific triage tree (Conflict, SameFileError, P100 Triton) |
| **handbook** | On-demand | Kaggle glossary, featured case studies |

## 4 Scripts (No --platform Flag)

| Script | Purpose | CLI |
|--------|---------|-----|
| `preflight_check.py` | Validate notebook | `python scripts/preflight_check.py nb.ipynb` |
| `env_parity.py` | Compare vs Kaggle env | `python scripts/env_parity.py nb.ipynb` |
| `poll_monitor.py` | Monitor Kaggle kernel | `python scripts/poll_monitor.py --kernel-id user/slug` |
| `triage.py` | Classify Kaggle errors | `python scripts/triage.py --error-log output.log` |

## Platform Support

Kaggle only. Platform snapshot in `platforms/kaggle.json` (updatable).

## File Structure

- `.claude/skills/` — 6 Kaggle-native skill definitions
- `.claude/commands/` — 6 command triggers
- `.claude-plugin/` — Plugin manifest + hooks (auto-triggers on kaggle kernels push)
- `scripts/` — 4 Python scripts (Kaggle defaults, no --platform needed)
- `references/` — 5 Kaggle-focused reference documents
- `case_studies/` — 10 case studies (CS-03, CS-06, CS-09 Kaggle-featured)
- `platforms/` — 1 platform snapshot (kaggle.json only)
- `templates/` — known_fixes.yaml + Kaggle protocol config
- `prompts/` — 6 LLM-agnostic Kaggle prompts
- `adapters/` — Claude Code, Codex, Cursor, Aider, Generic

## Key Design Decisions

1. Platform is always Kaggle — no --platform flag needed (but accepted for compatibility)
2. Scripts default to Kaggle environment checks (P100/T4, Python 3.11, CUDA 12.5)
3. kernel-metadata.json validation is a first-class preflight check
4. 30hr/week GPU quota tracking is built into the monitor
5. P100 detection and graceful degradation are mandatory, not optional
6. All case studies are included but CS-03, CS-06, CS-09 are featured as Kaggle-specific
7. Derived from ml-preflight but every file has Kaggle-native content

## Relationship to ml-preflight

This is a derivative, not a fork. The universal ml-preflight supports Kaggle, Colab, SageMaker, and HF Jobs. This version strips the multi-platform abstraction and goes deep on Kaggle-specific workflows, checks, and documentation.
