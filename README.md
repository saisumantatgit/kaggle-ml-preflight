# kaggle-ml-preflight

**Stop burning your 30hr Kaggle GPU quota on preventable failures.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform: Kaggle](https://img.shields.io/badge/platform-Kaggle-20BEFF.svg)](https://www.kaggle.com/)

---

## The Problem

You push a kernel to Kaggle. 20 minutes later: OOM on P100. You debug, push again. Another failure — `triton.ops` not found. Push again. `401 Unauthorized` on a gated model. Three of your 30 weekly GPU hours gone. The model has not run once.

**This is not a skill issue. This is a tooling gap.**

- Kaggle gives you **30 hours/week** of GPU quota — every failed kernel burns hours you cannot get back
- Kaggle auto-assigns P100 (CUDA 6.0) or T4x2 (CUDA 7.5) — **you cannot choose**, and your code must handle both
- AI-generated notebooks have **1.7x more bugs** than human-written ones ([CodeRabbit 2025 Report](https://www.coderabbit.ai/))
- The gap between your dev environment (macOS, no GPU) and Kaggle (Linux, Python 3.11, CUDA 12.5) causes the [Five-Failure Gauntlet](case_studies/cs09_five_failure_gauntlet.md)

kaggle-ml-preflight closes this gap. It converts 10 real-world Kaggle failure case studies and 17 governance rules into automated checks that fire before you `kaggle kernels push`, not after you fail.

---

## The 6 Lifecycle Stages

```
  build ──> check ──> launch ──> monitor ──> (success)
    |          |         |          |
    |          |         |          +──> (fail?) ──> blackbox
    |          |         |
    +──────────+─────────+──────────────> handbook (on-demand)
```

| Stage | What it does | When it fires |
|-------|-------------|---------------|
| **build** | Enforces deterministic, Kaggle-safe notebook construction | Creating a notebook for Kaggle |
| **check** | Pre-push validation gate — catches Kaggle env mismatches | Before `kaggle kernels push` |
| **launch** | Safe push with phantom dataset prevention | Executing `kaggle kernels push` |
| **monitor** | Poll-then-fetch with hang detection and quota tracking | After push, during execution |
| **blackbox** | Structured triage from Kaggle error taxonomy | After a kernel failure |
| **handbook** | Kaggle-specific cheatsheet + glossary | On-demand |

---

## Without vs With kaggle-ml-preflight

| Without | With |
|---------|------|
| Push and pray — burned 3hr of quota on 5 failed pushes | Deterministic builds with 17 enforced rules |
| P100 assigned, torch.compile crashes with `GPUTooOldForTriton` | GPU capability gate detects P100, disables Triton automatically |
| Phantom dataset in metadata — generic "Conflict" error | All dataset_sources verified before push via `kaggle datasets list --mine` |
| `bitsandbytes` imports `triton.ops` on Python 3.11 | 6-item Kaggle checklist catches the conflict pre-push |
| Debug by re-pushing and waiting 20min each time | Structured triage from 10 case studies resolves in seconds |
| `SameFileError` masks a successful run | Build skill knows `/kaggle/working/` IS the output dir |

---

## Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/build` | Construct Kaggle notebook with governance rules | `/build` when creating a training notebook |
| `/check` | Kaggle preflight validation before push | `/check` before `kaggle kernels push` |
| `/launch` | Push to Kaggle with phantom dataset prevention | `/launch` to deploy |
| `/monitor` | Monitor running kernel with quota tracking | `/monitor` after push |
| `/blackbox` | Triage a failed Kaggle kernel | `/blackbox` when status = ERROR |
| `/handbook` | Kaggle-specific rules, glossary, case studies | `/handbook` for reference |

## Scripts

No `--platform` flag needed — Kaggle is always the target.

| Script | Purpose | CLI |
|--------|---------|-----|
| `preflight_check.py` | Validate notebook before push | `python scripts/preflight_check.py nb.ipynb [--strict]` |
| `env_parity.py` | Check notebook vs Kaggle environment | `python scripts/env_parity.py nb.ipynb` |
| `poll_monitor.py` | Poll-then-fetch execution monitoring | `python scripts/poll_monitor.py --kernel-id user/slug` |
| `triage.py` | Classify Kaggle errors and look up fixes | `python scripts/triage.py --error-log output.log` |

---

## Kaggle Environment (as of March 2026)

| Component | Value |
|-----------|-------|
| Python | 3.11 |
| PyTorch | ~2.6.x |
| CUDA | 12.5 |
| cuDNN | 9.3.0 |
| GPU Options | P100 (16GB, CUDA 6.0) or T4x2 (32GB, CUDA 7.5) |
| Timeout | 12 hours |
| GPU Quota | 30 hours/week |
| Output Disk | 20 GB |
| Working Dir | `/kaggle/working/` (auto-saved) |
| Input Data | `/kaggle/input/{dataset-slug}/` |

---

## Quick Start

### Install

```bash
# Clone the repo
git clone https://github.com/saisumantatgit/kaggle-ml-preflight.git

# Run the installer (auto-detects your CLI tool)
cd your-kaggle-project
bash /path/to/kaggle-ml-preflight/install.sh
```

### Validate a Notebook Before `kaggle kernels push`

```bash
# Preflight check (no --platform needed)
python scripts/preflight_check.py my_kernel.ipynb

# Environment parity against Kaggle
python scripts/env_parity.py my_kernel.ipynb

# Both with strict mode (warnings = blockers)
python scripts/preflight_check.py my_kernel.ipynb --strict
```

### Push Workflow

```bash
# 1. Validate kernel-metadata.json
python -c "import json; json.load(open('kernel-metadata.json'))"

# 2. Run preflight
python scripts/preflight_check.py script.py --strict

# 3. Push
kaggle kernels push -p ./kernel-folder/

# 4. Monitor
python scripts/poll_monitor.py --kernel-id your-username/kernel-slug --interval 60
```

### Triage a Failure

```bash
# Fetch logs
kaggle kernels output your-username/kernel-slug -p ./logs/

# Classify and get fix
python scripts/triage.py --error-log ./logs/output.log
```

---

## The 6-Item Kaggle Checklist

From [CS-09: Five-Failure Gauntlet](case_studies/cs09_five_failure_gauntlet.md) — these 6 checks would have prevented 5 consecutive Kaggle failures:

| # | Check | Why It Matters on Kaggle |
|---|-------|--------------------------|
| 1 | No `bitsandbytes` for <=7B inference | Imports `triton.ops` which fails on Python 3.11 |
| 2 | `.total_memory` not `.total_mem` | Changed in Kaggle's PyTorch ~2.6.x |
| 3 | HF token via Kaggle Secrets | No default HF auth — gated models return 401 |
| 4 | Validate JSON before upload | Corrupt JSON wastes a kernel push + queue time |
| 5 | No `use_fast=False` | TypeError with certain tokenizer+version combos |
| 6 | Quote pip versions: `"pkg==1.0.0"` | Kaggle shell interprets `>` as file redirect |

---

## Featured Case Studies

| ID | Title | Kaggle Lesson |
|----|-------|---------------|
| **CS-03** | [Phantom Dataset References](case_studies/cs03_phantom_datasets.md) | Verify all dataset_sources in kernel-metadata.json before push |
| **CS-06** | [GPUTooOldForTriton Cascade](case_studies/cs06_gpu_triton.md) | Kaggle P100 (CUDA 6.0) cannot run Triton — detect and degrade |
| **CS-09** | [Five-Failure Gauntlet](case_studies/cs09_five_failure_gauntlet.md) | 5 consecutive Kaggle failures, all preventable with preflight |

Plus 7 more case studies covering silent hangs, race conditions, string escaping, and more.

---

## Configuration

Copy the config template to your project root:

```bash
cp templates/kaggle-preflight-protocol.yaml ./kaggle-preflight.yaml
```

Key settings (all pre-configured for Kaggle):

```yaml
platform: kaggle              # Always Kaggle
gpu:
  target: T4                  # Expected (but may get P100)
  min_cuda_capability: 6.0    # P100 minimum
build:
  deterministic: true         # temperature=0, do_sample=False
  dtype: float16              # Both Kaggle GPUs use FP16
monitor:
  poll_interval: 60           # Kaggle kernels status every 60s
  timeout: 43200              # 12 hours = Kaggle max
  track_quota: true           # Track 30hr/week consumption
```

---

## Cross-LLM Compatibility

kaggle-ml-preflight works with any LLM coding tool:

| Tool | Adapter | Installation |
|------|---------|-------------|
| **Claude Code** | Skills + commands + hooks | `install.sh` (auto-detected) |
| **Codex** | Single `AGENTS.md` | Copy `adapters/codex/AGENTS.md` |
| **Cursor** | Rules file | Copy `adapters/cursor/.cursor/rules/kaggle-ml-preflight.md` |
| **Aider** | Config file | Copy `adapters/aider/.aider.conf.yml` |
| **Any other** | Prompts directory | Paste from `prompts/` into your tool |

---

## Project Structure

```
kaggle-ml-preflight/
├── .claude-plugin/          # Plugin manifest + hooks (auto-trigger on kaggle push)
├── .claude/skills/          # 6 Kaggle-specific skill definitions
├── .claude/commands/        # 6 command triggers
├── scripts/                 # 4 Python scripts (Kaggle-native, no --platform needed)
├── references/              # GPU matrix (P100/T4), cheatsheet, taxonomy, glossary
├── case_studies/            # 10 case studies (CS-03, CS-06, CS-09 Kaggle-featured)
├── platforms/               # Kaggle environment snapshot (kaggle.json only)
├── templates/               # Config template + known fixes (Kaggle-prominent)
├── prompts/                 # 6 LLM-agnostic Kaggle prompts
├── adapters/                # Claude Code, Codex, Cursor, Aider, Generic
├── install.sh               # Auto-detect installer
├── CLAUDE.md                # Internal architecture
├── CONTRIBUTING.md          # How to add fixes, case studies
└── README.md                # This file
```

---

## Part of the ml-preflight Family

kaggle-ml-preflight is a Kaggle-native derivative of [ml-preflight](https://github.com/saisumantatgit/ml-preflight), the universal ML notebook preflight system.

| Version | Platform | Repository |
|---------|----------|------------|
| **ml-preflight** | Universal (Kaggle, Colab, SageMaker, HF Jobs) | [github.com/saisumantatgit/ml-preflight](https://github.com/saisumantatgit/ml-preflight) |
| **kaggle-ml-preflight** | Kaggle-native | [github.com/saisumantatgit/kaggle-ml-preflight](https://github.com/saisumantatgit/kaggle-ml-preflight) |

Use the universal version if you deploy to multiple platforms. Use this version if Kaggle is your primary (or only) platform — it has deeper Kaggle-specific defaults, checks, and documentation.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to add Kaggle-specific fixes, case studies, and error patterns.

---

## License

MIT License. Copyright (c) 2026 Sai Sumanth Battepati.

See [LICENSE](LICENSE) for full text.
