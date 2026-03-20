#!/usr/bin/env python3
"""
kaggle-ml-preflight: Poll-Then-Fetch Kaggle Execution Monitor

Polls a running Kaggle kernel's status and fetches output only after
confirmed completion. Tracks 30hr/week GPU quota consumption.

Usage:
    python poll_monitor.py --kernel-id {user}/{slug} [--interval 60] [--timeout 43200]

No --platform flag needed — this monitors Kaggle kernels exclusively.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime


# ---------------------------------------------------------------------------
# Kaggle CLI adapters
# ---------------------------------------------------------------------------

def poll_kaggle(kernel_id: str) -> dict:
    """Poll Kaggle kernel status via CLI."""
    result = subprocess.run(
        ["kaggle", "kernels", "status", kernel_id],
        capture_output=True, text=True, timeout=30,
    )
    output = result.stdout.strip()
    status = "unknown"
    for s in ["complete", "running", "queued", "error", "cancelAcknowledged"]:
        if s in output.lower():
            status = s
            break
    return {"status": status, "raw": output, "returncode": result.returncode}


def fetch_kaggle(kernel_id: str, output_dir: str) -> dict:
    """Fetch Kaggle kernel output."""
    os.makedirs(output_dir, exist_ok=True)
    result = subprocess.run(
        ["kaggle", "kernels", "output", kernel_id, "-p", output_dir],
        capture_output=True, text=True, timeout=120,
    )
    files = os.listdir(output_dir) if os.path.isdir(output_dir) else []
    return {
        "files": files,
        "file_count": len(files),
        "raw": result.stdout.strip(),
        "returncode": result.returncode,
    }


TERMINAL_STATES = {"complete", "error", "cancelacknowledged", "cancelled"}


# ---------------------------------------------------------------------------
# Monitor loop
# ---------------------------------------------------------------------------

def monitor(
    kernel_id: str,
    interval: int = 60,
    timeout: int = 43200,
    expect_silence: int = 300,
    output_dir: str = "./results",
    json_output: bool = False,
) -> dict:
    """Main Kaggle monitoring loop with exponential backoff and hang detection."""

    start_time = time.time()
    current_interval = interval
    max_interval = interval * 5
    backoff_factor = 1.5
    polls = 0
    silence_warned = False
    last_output_time = start_time
    status_log = []

    def log(msg: str):
        elapsed = time.time() - start_time
        mins = int(elapsed // 60)
        secs = int(elapsed % 60)
        timestamp = f"[{mins:02d}:{secs:02d}]"
        if json_output:
            entry = {"time": elapsed, "message": msg}
            print(json.dumps(entry), flush=True)
        else:
            print(f"{timestamp} {msg}", flush=True)

    log(f"Monitoring Kaggle kernel: {kernel_id}")
    log(f"Settings: interval={interval}s, timeout={timeout}s (12hr Kaggle max)")
    log(f"Reminder: 30hr/week GPU quota — track consumption")

    while True:
        elapsed = time.time() - start_time

        if elapsed > timeout:
            log(f"TIMEOUT after {elapsed:.0f}s ({elapsed/3600:.1f} GPU hours consumed)")
            return {
                "final_status": "timeout",
                "duration": elapsed,
                "gpu_hours": elapsed / 3600,
                "polls": polls,
                "status_log": status_log,
            }

        # Poll
        polls += 1
        try:
            result = poll_kaggle(kernel_id)
            status = result["status"].lower()
        except subprocess.TimeoutExpired:
            log("Poll timed out — retrying")
            status = "poll_timeout"
            result = {"status": status, "raw": "timeout"}
        except FileNotFoundError:
            log("Kaggle CLI not found — install with: pip install kaggle")
            return {
                "final_status": "error",
                "duration": elapsed,
                "error": "kaggle CLI not found",
                "polls": polls,
            }
        except Exception as e:
            log(f"Poll error: {e}")
            status = "poll_error"
            result = {"status": status, "raw": str(e)}

        status_log.append({
            "time": elapsed,
            "status": status,
            "poll_number": polls,
        })

        # Handle terminal states
        if status in TERMINAL_STATES:
            gpu_hours = elapsed / 3600
            log(f"Status: {status.upper()} (elapsed: {elapsed:.0f}s, ~{gpu_hours:.2f} GPU hours)")

            if status == "complete":
                log(f"Fetching outputs to {output_dir}/")
                try:
                    fetch_result = fetch_kaggle(kernel_id, output_dir)
                    for f in fetch_result.get("files", []):
                        fpath = os.path.join(output_dir, f)
                        size = os.path.getsize(fpath) if os.path.isfile(fpath) else 0
                        log(f"  Downloaded: {f} ({size/1024:.0f}KB)")
                except Exception as e:
                    log(f"Fetch error: {e}")

            log(f"DONE. Exit status: {status.upper()} | GPU hours: ~{gpu_hours:.2f}")
            return {
                "final_status": status,
                "duration": elapsed,
                "gpu_hours": gpu_hours,
                "polls": polls,
                "status_log": status_log,
            }

        # Handle running state
        if status == "running":
            silence_duration = time.time() - last_output_time
            gpu_hours = elapsed / 3600
            if silence_duration > expect_silence and not silence_warned:
                log(f"Status: RUNNING ({elapsed:.0f}s, ~{gpu_hours:.2f}hr) "
                    f"no output for {silence_duration:.0f}s — "
                    f"may be JIT compilation or Kaggle stdout buffering")
                silence_warned = True
            else:
                log(f"Status: RUNNING ({elapsed:.0f}s, ~{gpu_hours:.2f}hr)")
        elif status == "queued":
            log(f"Status: QUEUED ({elapsed:.0f}s) — waiting for Kaggle GPU assignment")
        else:
            log(f"Status: {status} ({elapsed:.0f}s)")

        # Sleep with exponential backoff and jitter (S7)
        jitter = random.uniform(0.8, 1.2)
        sleep_time = min(current_interval * jitter, max_interval)
        time.sleep(sleep_time)
        current_interval = min(current_interval * backoff_factor, max_interval)


def main():
    parser = argparse.ArgumentParser(
        description="kaggle-ml-preflight: Poll-then-fetch Kaggle execution monitor"
    )
    parser.add_argument("--platform", default="kaggle",
                        help="Platform (default: kaggle — this is a Kaggle-native tool)")
    parser.add_argument("--kernel-id", required=True,
                        help="Kaggle kernel identifier: {username}/{slug}")
    parser.add_argument("--interval", type=int, default=60,
                        help="Base poll interval in seconds (default: 60)")
    parser.add_argument("--timeout", type=int, default=43200,
                        help="Max wait time in seconds (default: 43200 = 12h Kaggle max)")
    parser.add_argument("--expect-silence", type=int, default=300,
                        help="Expected silence for JIT compilation in seconds (default: 300)")
    parser.add_argument("--output-dir", default="./results",
                        help="Directory to save fetched outputs (default: ./results)")
    parser.add_argument("--json-output", action="store_true",
                        help="JSON status updates")

    args = parser.parse_args()

    result = monitor(
        kernel_id=args.kernel_id,
        interval=args.interval,
        timeout=args.timeout,
        expect_silence=args.expect_silence,
        output_dir=args.output_dir,
        json_output=args.json_output,
    )

    status = result["final_status"]
    exit_codes = {"complete": 0, "error": 1, "timeout": 2, "cancelled": 3}
    sys.exit(exit_codes.get(status, 1))


if __name__ == "__main__":
    main()
