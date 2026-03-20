#!/usr/bin/env python3
"""
kaggle-ml-preflight: Error Classification and Known-Fix Lookup

Classifies Kaggle kernel failures into a 6-category taxonomy and looks up
known fixes from case studies and post-incident reviews. Kaggle-specific
patterns (P100 VRAM, Kaggle Secrets, phantom datasets) are prioritized.

Usage:
    python triage.py --error-log <file> [--known-fixes known_fixes.yaml] [--json-output]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Error taxonomy — Kaggle-specific patterns first
# ---------------------------------------------------------------------------

ERROR_PATTERNS = [
    # KAGGLE-PROMINENT: P100/T4 specific issues
    {
        "pattern": r"GPUTooOldForTriton|CUDA capability.*too low|compute capability",
        "category": "RESOURCE.GPU_OLD",
        "case_study": "cs06_gpu_triton",
        "governance": "S13",
        "cause": "Kaggle assigned a P100 (CUDA 6.0) — Triton needs >= 7.0",
        "fix": "Disable torch.compile: set TORCH_COMPILE_DISABLE=1, use torch_compile=False in TrainingArguments",
        "confidence": "HIGH",
    },
    {
        "pattern": r"OutOfMemoryError|CUDA out of memory|torch\.cuda\.OutOfMemoryError",
        "category": "RESOURCE.OOM",
        "case_study": None,
        "governance": "S11",
        "cause": "Model + batch size exceeds Kaggle GPU VRAM (P100: 16GB, T4: 16GB per device)",
        "fix": "Reduce batch_size, enable gradient_checkpointing, use mixed precision or quantization",
        "confidence": "HIGH",
    },
    {
        "pattern": r"dataset.*not found|kernel.*not found|Conflict.*slug|404.*dataset",
        "category": "DATA.PHANTOM",
        "case_study": "cs03_phantom_datasets",
        "governance": "S8.1, S8.3",
        "cause": "Dataset/kernel reference in kernel-metadata.json does not exist on Kaggle",
        "fix": "Run 'kaggle datasets list --mine' to verify. Check all slugs in kernel-metadata.json.",
        "confidence": "HIGH",
    },

    # ENV — Environment errors
    {
        "pattern": r"ModuleNotFoundError.*triton\.ops",
        "category": "ENV.TRITON",
        "case_study": "cs06_gpu_triton",
        "governance": "S13, S16.1.1",
        "cause": "bitsandbytes imports triton.ops which does not exist on Kaggle Python 3.11",
        "fix": "Remove bitsandbytes for <=7B inference-only models. Use float16 directly.",
        "confidence": "HIGH",
    },
    {
        "pattern": r"ModuleNotFoundError.*bitsandbytes|bitsandbytes.*error",
        "category": "ENV.BNB",
        "case_study": "cs09_five_failure_gauntlet",
        "governance": "S5, S16.1.1",
        "cause": "bitsandbytes version conflict or missing CUDA runtime on Kaggle",
        "fix": "Upgrade importlib-metadata first, then install bitsandbytes>=0.45.0",
        "confidence": "HIGH",
    },
    {
        "pattern": r"xformers.*error|xformers.*fail|cannot.*xformers",
        "category": "ENV.XFORMERS",
        "case_study": None,
        "governance": "S5",
        "cause": "xformers build failure due to PyTorch version mismatch on Kaggle",
        "fix": "Use pre-built xformers wheel matching Kaggle's PyTorch version, or disable flash attention",
        "confidence": "MEDIUM",
    },
    {
        "pattern": r"use_fast.*TypeError|TypeError.*bool.*callable.*tokenizer",
        "category": "ENV.TOKENIZER",
        "case_study": "cs09_five_failure_gauntlet",
        "governance": "S5, S16.1.5",
        "cause": "use_fast=False causes TypeError with certain tokenizer+version combos on Kaggle",
        "fix": "Remove use_fast=False or test tokenizer loading locally first",
        "confidence": "HIGH",
    },
    {
        "pattern": r"ImportError.*install|ModuleNotFoundError",
        "category": "ENV.CELL_CACHE",
        "case_study": "cs07_import_trap",
        "governance": "S14, S12",
        "cause": "Package imported in same cell as pip install, or missing install (check enable_internet in metadata)",
        "fix": "Ensure pip install and import are in separate cells. Verify enable_internet: true in kernel-metadata.json.",
        "confidence": "MEDIUM",
    },
    {
        "pattern": r"importlib.*metadata|PackageNotFoundError",
        "category": "ENV.METADATA",
        "case_study": None,
        "governance": "S2.A",
        "cause": "Corrupted package metadata in Kaggle's Python 3.11 environment",
        "fix": "Run cleanse pattern: pip install -U importlib-metadata first",
        "confidence": "MEDIUM",
    },

    # API — API surface errors
    {
        "pattern": r"AttributeError.*total_mem[^o]",
        "category": "API.ATTR",
        "case_study": "cs09_five_failure_gauntlet",
        "governance": "S16.1.2",
        "cause": "Correct attribute in Kaggle's PyTorch ~2.6.x is .total_memory, not .total_mem",
        "fix": "Change .total_mem to .total_memory",
        "confidence": "HIGH",
    },
    {
        "pattern": r"AttributeError.*has no attribute|DeprecationWarning",
        "category": "API.DEPRECATED",
        "case_study": None,
        "governance": "S16.1.2",
        "cause": "API attribute renamed or removed in Kaggle's library version",
        "fix": "Check library changelog for the correct attribute name",
        "confidence": "MEDIUM",
    },

    # AUTH — Authentication errors
    {
        "pattern": r"401.*Unauthorized.*[Hh]ugging[Ff]ace|gated.*repo|Access.*restricted",
        "category": "AUTH.GATED",
        "case_study": "cs09_five_failure_gauntlet",
        "governance": "S16.1.3",
        "cause": "Model requires HuggingFace authentication — Kaggle lacks token by default",
        "fix": "Use ungated mirrors or configure HF token via Kaggle Secrets (Add-ons > Secrets)",
        "confidence": "HIGH",
    },
    {
        "pattern": r"token.*expired|Invalid.*token|401.*Unauthorized",
        "category": "AUTH.TOKEN",
        "case_study": None,
        "governance": "S3.1",
        "cause": "API token expired or invalid",
        "fix": "Regenerate token and update Kaggle Secrets. Fall back to kaggle CLI if SDK fails.",
        "confidence": "MEDIUM",
    },
    {
        "pattern": r"kaggle.*auth|KAGGLE_KEY|kaggle\.json.*not found",
        "category": "AUTH.KAGGLE",
        "case_study": None,
        "governance": "S3.1",
        "cause": "Kaggle API credentials missing or invalid",
        "fix": "Upload kaggle.json or set KAGGLE_USERNAME + KAGGLE_KEY environment variables",
        "confidence": "MEDIUM",
    },

    # DATA — Data errors
    {
        "pattern": r"JSONDecodeError|Expecting value|Invalid.*JSON|Extra data",
        "category": "DATA.JSON",
        "case_study": "cs09_five_failure_gauntlet",
        "governance": "S16.1.4",
        "cause": "JSON artifact is corrupted, malformed, or contains non-JSON content",
        "fix": "Validate JSON files before upload: python -c \"import json; json.load(open('file.json'))\"",
        "confidence": "HIGH",
    },
    {
        "pattern": r"username.*mismatch|wrong.*username|slug.*conflict",
        "category": "DATA.USERNAME",
        "case_study": "cs03_phantom_datasets",
        "governance": "S8.2",
        "cause": "Username in kernel-metadata.json does not match actual Kaggle username",
        "fix": "Extract username from 'kaggle config view', never assume from paths",
        "confidence": "MEDIUM",
    },

    # RESOURCE — Resource errors
    {
        "pattern": r"exceeded.*time.*limit|timeout|Notebook.*Timeout",
        "category": "RESOURCE.TIMEOUT",
        "case_study": "cs08_training_hang",
        "governance": "S15",
        "cause": "Execution exceeded Kaggle's 12-hour kernel timeout",
        "fix": "Reduce epochs, use checkpointing to resume, optimize data loading",
        "confidence": "MEDIUM",
    },
    {
        "pattern": r"quota.*exceeded|quota.*exhausted|ResourceExhausted",
        "category": "RESOURCE.QUOTA",
        "case_study": None,
        "governance": "",
        "cause": "Kaggle 30hr/week GPU quota exhausted",
        "fix": "Wait for weekly quota reset. Consider using CPU for non-GPU tasks.",
        "confidence": "MEDIUM",
    },
    {
        "pattern": r"No space left|Errno 28|disk.*full",
        "category": "RESOURCE.DISK",
        "case_study": None,
        "governance": "",
        "cause": "Exceeded Kaggle's 20GB output disk space",
        "fix": "Clean outputs, reduce checkpoint frequency, save only best model",
        "confidence": "HIGH",
    },

    # LOGIC — Logic errors
    {
        "pattern": r"SameFileError|shutil\.SameFileError",
        "category": "LOGIC.SAMEFILE",
        "case_study": "cs10_red_team_baseline",
        "governance": "S5, S17.1",
        "cause": "Copying a file to /kaggle/working/ — it is already there (Kaggle auto-saves from working dir)",
        "fix": "Check os.path.abspath(src) != os.path.abspath(dst) before copying, or skip the copy",
        "confidence": "HIGH",
    },
    {
        "pattern": r"SyntaxError.*f-string|SyntaxError.*unterminated|SyntaxError.*invalid",
        "category": "LOGIC.ESCAPING",
        "case_study": "cs04_string_escaping",
        "governance": "S9",
        "cause": "String escaping collision when constructing logic inside JSON notebook cells",
        "fix": "Use sovereign script pattern: %%writefile script.py + !python script.py",
        "confidence": "MEDIUM",
    },
]


def classify_error(log_text: str) -> list[dict]:
    """Classify error from log text against known Kaggle patterns."""
    matches = []
    for entry in ERROR_PATTERNS:
        if re.search(entry["pattern"], log_text, re.IGNORECASE | re.MULTILINE):
            matches.append({
                "category": entry["category"],
                "confidence": entry["confidence"],
                "cause": entry["cause"],
                "fix": entry["fix"],
                "governance": entry["governance"],
                "case_study": entry["case_study"],
                "matched_pattern": entry["pattern"],
            })

    if not matches:
        matches.append({
            "category": "UNKNOWN",
            "confidence": "LOW",
            "cause": "Error does not match any known Kaggle pattern",
            "fix": "Check full traceback. Note: Kaggle runs Python 3.11, PyTorch ~2.6.x, CUDA 12.5. Consider adding to known_fixes.yaml.",
            "governance": "",
            "case_study": None,
            "matched_pattern": None,
        })

    confidence_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    matches.sort(key=lambda x: confidence_order.get(x["confidence"], 3))
    return matches


def load_custom_fixes(path: str) -> list[dict]:
    """Load additional known fixes from a YAML file."""
    try:
        import yaml
    except ImportError:
        return []

    if not os.path.exists(path):
        return []

    with open(path, "r") as f:
        data = yaml.safe_load(f)

    return data.get("fixes", [])


def print_triage_report(log_text: str, matches: list[dict]) -> None:
    """Print human-readable Kaggle triage report."""
    error_lines = [
        line for line in log_text.splitlines()
        if any(kw in line.lower() for kw in ["error", "traceback", "exception", "failed"])
    ]
    error_summary = error_lines[0][:120] if error_lines else "No recognizable error line"

    print("\nKAGGLE TRIAGE REPORT")
    print("=" * 50)
    print(f"Error: {error_summary}")

    primary = matches[0]
    print(f"\nClassification: {primary['category']} ({primary['confidence']} confidence)")

    if primary["case_study"]:
        print(f"Case Study: {primary['case_study']}")
    if primary["governance"]:
        print(f"Governance: {primary['governance']}")

    print(f"\nRoot Cause: {primary['cause']}")
    print(f"\nFix:\n  {primary['fix']}")

    if len(matches) > 1:
        print(f"\nAlternative classifications ({len(matches) - 1}):")
        for m in matches[1:]:
            print(f"  - {m['category']} ({m['confidence']}): {m['cause'][:80]}")

    print()


def main():
    parser = argparse.ArgumentParser(
        description="kaggle-ml-preflight: Error classification and known-fix lookup for Kaggle"
    )
    parser.add_argument("--error-log", required=True,
                        help="Path to error log file, or '-' for stdin")
    parser.add_argument("--known-fixes",
                        help="Path to additional known-fixes YAML file")
    parser.add_argument("--json-output", action="store_true",
                        help="Output as JSON")
    parser.add_argument("--verbose", action="store_true",
                        help="Show full match details")

    args = parser.parse_args()

    if args.error_log == "-":
        log_text = sys.stdin.read()
    elif os.path.exists(args.error_log):
        with open(args.error_log, "r", encoding="utf-8", errors="replace") as f:
            log_text = f.read()
    else:
        print(f"Error: File not found: {args.error_log}", file=sys.stderr)
        sys.exit(2)

    if not log_text.strip():
        print("Error: No log content to triage", file=sys.stderr)
        sys.exit(2)

    if args.known_fixes:
        custom = load_custom_fixes(args.known_fixes)
        if custom:
            ERROR_PATTERNS.extend(custom)

    matches = classify_error(log_text)

    if args.json_output:
        print(json.dumps({
            "platform": "kaggle",
            "classifications": matches,
            "primary": matches[0],
            "total_matches": len(matches),
        }, indent=2))
    else:
        print_triage_report(log_text, matches)

    sys.exit(0)


if __name__ == "__main__":
    main()
