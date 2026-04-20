"""Cost report script – compares token/cost metrics before and after optimisation.

Bonus item: +3 points for cost optimisation with before/after evidence.

Usage:
    python scripts/cost_report.py               # snapshot current metrics
    python scripts/cost_report.py --baseline    # save current state as baseline
    python scripts/cost_report.py --compare     # compare vs saved baseline
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import httpx

BASE_URL = "http://127.0.0.1:8000"
BASELINE_FILE = Path("data/cost_baseline.json")


def fetch_metrics() -> dict:
    r = httpx.get(f"{BASE_URL}/metrics", timeout=10.0)
    r.raise_for_status()
    return r.json()


def print_report(metrics: dict, label: str = "Current") -> None:
    print(f"\n{'='*50}")
    print(f"  {label} Metrics Snapshot")
    print(f"  Captured at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}")
    print(f"  Total requests   : {metrics.get('traffic', 0)}")
    print(f"  Latency P50      : {metrics.get('latency_p50', 0):.1f} ms")
    print(f"  Latency P95      : {metrics.get('latency_p95', 0):.1f} ms  (SLO ≤ 3000 ms)")
    print(f"  Latency P99      : {metrics.get('latency_p99', 0):.1f} ms")
    print(f"  Tokens in        : {metrics.get('tokens_in_total', 0):,}")
    print(f"  Tokens out       : {metrics.get('tokens_out_total', 0):,}")
    print(f"  Avg cost/req     : ${metrics.get('avg_cost_usd', 0):.6f}")
    print(f"  Total cost       : ${metrics.get('total_cost_usd', 0):.6f}  (SLO ≤ $2.50/day)")
    print(f"  Avg quality      : {metrics.get('quality_avg', 0):.3f}  (SLO ≥ 0.75)")
    errs = metrics.get("error_breakdown", {})
    if errs:
        print(f"  Errors           : {errs}")
    print()


def compare(baseline: dict, current: dict) -> None:
    print_report(baseline, "BASELINE")
    print_report(current, "CURRENT")

    print(f"{'='*50}")
    print("  Delta (current − baseline)")
    print(f"{'='*50}")

    def delta(key: str, fmt: str = ".2f", unit: str = "") -> None:
        b = baseline.get(key, 0)
        c = current.get(key, 0)
        diff = c - b
        pct = (diff / b * 100) if b else 0.0
        sign = "+" if diff >= 0 else ""
        arrow = "▲" if diff > 0 else ("▼" if diff < 0 else "–")
        print(f"  {key:<22}: {sign}{diff:{fmt}}{unit}  ({sign}{pct:.1f}%)  {arrow}")

    delta("latency_p95", ".1f", " ms")
    delta("total_cost_usd", ".6f", " USD")
    delta("tokens_in_total", ".0f", " tok")
    delta("tokens_out_total", ".0f", " tok")
    delta("quality_avg", ".3f", "")
    print()

    cost_saved = baseline.get("total_cost_usd", 0) - current.get("total_cost_usd", 0)
    if cost_saved > 0:
        print(f"  💰 Cost saved: ${cost_saved:.6f}  — optimisation SUCCESS")
    elif cost_saved < 0:
        print(f"  ⚠  Cost increased: ${-cost_saved:.6f}")
    else:
        print("  No cost change detected.")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Cost & performance report for Day 13 Lab")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--baseline", action="store_true", help="Save current metrics as baseline")
    group.add_argument("--compare", action="store_true", help="Compare current vs baseline")
    args = parser.parse_args()

    current = fetch_metrics()

    if args.baseline:
        BASELINE_FILE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE_FILE.write_text(json.dumps(current, indent=2), encoding="utf-8")
        print(f"✅ Baseline saved to {BASELINE_FILE}")
        print_report(current, "Baseline")
    elif args.compare:
        if not BASELINE_FILE.exists():
            print(f"Error: no baseline found at {BASELINE_FILE}. Run --baseline first.")
            raise SystemExit(1)
        baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
        compare(baseline, current)
    else:
        print_report(current)


if __name__ == "__main__":
    main()
