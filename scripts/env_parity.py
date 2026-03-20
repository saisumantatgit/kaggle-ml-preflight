#!/usr/bin/env python3
"""
kaggle-ml-preflight: Environment Parity Checker

Compares notebook environment assumptions against Kaggle's known constraints.
Detects version mismatches, package conflicts, and Kaggle-specific pitfalls
before pushing.

Usage:
    python env_parity.py notebook.ipynb [--snapshot-file platforms/kaggle.json]

No --platform flag needed — Kaggle is the default and only target.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

PLATFORM = "kaggle"

# ---------------------------------------------------------------------------
# Kaggle environment snapshot (built-in)
# ---------------------------------------------------------------------------

KAGGLE_SNAPSHOT = {
    "python_version": "3.11",
    "torch_version": "2.6",
    "cuda_version": "12.5",
    "working_directory": "/kaggle/working/",
    "input_directory": "/kaggle/input/",
    "pre_installed_packages": [
        "torch", "torchvision", "torchaudio", "transformers", "tokenizers",
        "numpy", "pandas", "scikit-learn", "scipy", "matplotlib", "seaborn",
        "plotly", "pillow", "opencv-python", "nltk", "spacy",
        "xgboost", "lightgbm", "catboost", "kaggle",
        "tensorflow", "keras",
    ],
    "known_conflicts": [
        {
            "pattern": "bitsandbytes",
            "condition": "python>=3.11",
            "description": "bitsandbytes may import triton.ops which fails on Kaggle Python 3.11",
            "fix": "Remove bitsandbytes for <=7B inference-only models",
            "governance": "S16.1.1",
        },
    ],
    "gpu_options": [
        {"name": "Tesla P100", "vram_gb": 16, "cuda_capability": "6.0"},
        {"name": "Tesla T4 x2", "vram_gb": 16, "cuda_capability": "7.5"},
    ],
    "auth": {
        "hf_token": False,
        "note": "HF token must be set via Kaggle Secrets (Add-ons > Secrets)",
    },
}


def load_snapshot(snapshot_file: str | None = None) -> dict:
    """Load Kaggle platform snapshot from file or use built-in default."""
    if snapshot_file and os.path.exists(snapshot_file):
        with open(snapshot_file, "r") as f:
            return json.load(f)

    # Try bundled snapshot
    script_dir = Path(__file__).parent.parent
    bundled = script_dir / "platforms" / "kaggle.json"
    if bundled.exists():
        with open(bundled, "r") as f:
            return json.load(f)

    return KAGGLE_SNAPSHOT


def extract_notebook_assumptions(path: str) -> dict:
    """Extract environment assumptions from a notebook or script."""
    if path.endswith(".ipynb"):
        with open(path, "r", encoding="utf-8") as f:
            nb = json.load(f)
        sources = [
            "".join(cell.get("source", []))
            for cell in nb.get("cells", [])
            if cell.get("cell_type") == "code"
        ]
    else:
        with open(path, "r", encoding="utf-8") as f:
            sources = [f.read()]

    all_source = "\n".join(sources)

    # Extract pip install packages
    pip_packages = []
    for match in re.finditer(r"[!%]pip\s+install\s+([^\n]+)", all_source):
        line = match.group(1)
        for pkg in line.split():
            pkg = pkg.strip('"').strip("'")
            if not pkg.startswith("-"):
                pip_packages.append(pkg)

    # Extract imports
    imports = set()
    for match in re.finditer(r"^\s*(?:import|from)\s+(\w+)", all_source, re.MULTILINE):
        imports.add(match.group(1))

    # Extract hardcoded paths
    paths_found = []
    path_patterns = [
        (r'["\'](/kaggle/[^"\']+)["\']', "kaggle"),
        (r'["\'](/content/[^"\']+)["\']', "colab"),
        (r'["\'](/home/ec2-user/[^"\']+)["\']', "sagemaker"),
        (r'["\'](/Users/[^"\']+)["\']', "local_mac"),
        (r'["\']([A-Z]:\\[^"\']+)["\']', "local_win"),
        (r'["\'](/home/[a-z][^"\']+)["\']', "local_linux"),
    ]
    for pattern, ptype in path_patterns:
        for match in re.finditer(pattern, all_source):
            paths_found.append({"path": match.group(1), "type": ptype})

    # Check for gated model references
    gated_patterns = [
        r"meta-llama/",
        r"google/gemma",
        r"mistralai/",
    ]
    gated_models = []
    for pattern in gated_patterns:
        for match in re.finditer(pattern, all_source):
            gated_models.append(match.group())

    return {
        "pip_packages": pip_packages,
        "imports": list(imports),
        "paths": paths_found,
        "gated_models": gated_models,
        "uses_bitsandbytes": "bitsandbytes" in all_source,
        "uses_total_mem": ".total_mem" in all_source and ".total_memory" not in all_source,
        "uses_use_fast_false": "use_fast=False" in all_source or "use_fast = False" in all_source,
        "uses_bfloat16": "bfloat16" in all_source or "bf16" in all_source,
    }


def check_parity(assumptions: dict, snapshot: dict) -> list[dict]:
    """Compare assumptions against Kaggle platform snapshot."""
    findings = []

    # Check hardcoded paths for wrong platform
    for p in assumptions["paths"]:
        if p["type"].startswith("local_"):
            findings.append({
                "severity": "MISMATCH",
                "message": f"Hardcoded local path will fail on Kaggle: {p['path'][:60]}",
                "fix": "Use /kaggle/working/ or /kaggle/input/{dataset-slug}/",
                "governance": "S17.1",
            })
        elif p["type"] not in ("kaggle",):
            findings.append({
                "severity": "MISMATCH",
                "message": f"Path is for {p['type']}, not Kaggle: {p['path'][:60]}",
                "fix": "Use /kaggle/working/ or /kaggle/input/{dataset-slug}/",
                "governance": "S17.1",
            })

    # Check known conflicts
    for conflict in snapshot.get("known_conflicts", []):
        pattern = conflict.get("pattern", "")
        if pattern and pattern in "\n".join(assumptions.get("pip_packages", [])):
            findings.append({
                "severity": "MISMATCH",
                "message": conflict["description"],
                "fix": conflict["fix"],
                "governance": conflict.get("governance", ""),
            })

    # Check gated models on Kaggle (no HF token by default)
    if assumptions["gated_models"]:
        findings.append({
            "severity": "MISMATCH",
            "message": f"Gated model references found but Kaggle lacks HF token by default: {', '.join(assumptions['gated_models'])}",
            "fix": "Use ungated mirrors or configure HF token via Kaggle Secrets (Add-ons > Secrets)",
            "governance": "S16.1.3",
        })

    # Check total_mem
    if assumptions["uses_total_mem"]:
        findings.append({
            "severity": "MISMATCH",
            "message": ".total_mem is not a valid attribute on Kaggle's PyTorch ~2.6.x — use .total_memory",
            "fix": "Change .total_mem to .total_memory",
            "governance": "S16.1.2",
        })

    # Check BFloat16 usage (Kaggle GPUs don't support native BF16)
    if assumptions["uses_bfloat16"]:
        findings.append({
            "severity": "MISMATCH",
            "message": "bfloat16/bf16 not natively supported on Kaggle GPUs (P100 CUDA 6.0, T4 CUDA 7.5)",
            "fix": "Use float16 instead — both Kaggle GPUs support native FP16",
            "governance": "S2.B",
        })

    # Check pre-installed packages (unnecessary installs)
    pre_installed = set(snapshot.get("pre_installed", snapshot.get("pre_installed_packages", [])))
    for pkg in assumptions["pip_packages"]:
        pkg_name = re.split(r"[><=!]", pkg)[0].lower().replace("-", "_")
        if pkg_name in {p.lower().replace("-", "_") for p in pre_installed}:
            findings.append({
                "severity": "INFO",
                "message": f"{pkg} is already pre-installed on Kaggle — install may cause version conflict",
                "fix": "Remove from pip install unless you need a specific version",
                "governance": "S16.2",
            })

    return findings


def print_parity_report(path: str, findings: list[dict]) -> None:
    """Print human-readable parity report."""
    print(f"\nKAGGLE ENVIRONMENT PARITY: {path}")
    print("=" * 50)

    mismatches = [f for f in findings if f["severity"] == "MISMATCH"]
    infos = [f for f in findings if f["severity"] == "INFO"]

    if mismatches:
        print(f"\nMISMATCHES ({len(mismatches)}):")
        for i, f in enumerate(mismatches, 1):
            print(f"  [M{i}] {f['message']} ({f['governance']})")
            print(f"       FIX: {f['fix']}")
    else:
        print("\nNo mismatches found. Notebook is Kaggle-compatible.")

    if infos:
        print(f"\nINFO ({len(infos)}):")
        for i, f in enumerate(infos, 1):
            print(f"  [I{i}] {f['message']}")

    count = len(mismatches)
    print(f"\nVERDICT: {count} mismatch(es) found\n")


def main():
    parser = argparse.ArgumentParser(
        description="kaggle-ml-preflight: Check environment parity between notebook and Kaggle"
    )
    parser.add_argument("notebook", help="Path to .ipynb or .py file")
    parser.add_argument(
        "--platform",
        default="kaggle",
        help="Target platform (default: kaggle). Ignored in kaggle-native variant.",
    )
    parser.add_argument(
        "--snapshot-file",
        help="Path to Kaggle platform snapshot JSON (default: bundled)",
    )
    parser.add_argument(
        "--json-output",
        action="store_true",
        help="Output as JSON",
    )

    args = parser.parse_args()

    if not os.path.exists(args.notebook):
        print(f"Error: File not found: {args.notebook}", file=sys.stderr)
        sys.exit(2)

    snapshot = load_snapshot(args.snapshot_file)
    assumptions = extract_notebook_assumptions(args.notebook)
    findings = check_parity(assumptions, snapshot)

    if args.json_output:
        print(json.dumps({
            "file": args.notebook,
            "platform": "kaggle",
            "findings": findings,
        }, indent=2))
    else:
        print_parity_report(args.notebook, findings)

    mismatches = [f for f in findings if f["severity"] == "MISMATCH"]
    sys.exit(1 if mismatches else 0)


if __name__ == "__main__":
    main()
