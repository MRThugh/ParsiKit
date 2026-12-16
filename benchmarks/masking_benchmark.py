"""
benchmarks.masking_benchmark
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Reproducible performance benchmarks for ParsiKit Masking Functions.
Run directly via: python3 benchmarks/masking_benchmark.py [--json [OUTPUT_PATH]]
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import parsikit
from parsikit.text import mask_card, mask_email, mask_mobile, mask_national_code


def _measure(fn: Callable[[], Any], *, warmup: int = 300, rounds: int = 7, iterations: int = 5_000) -> dict[str, float]:
    for _ in range(warmup):
        fn()

    per_op_us_samples: list[float] = []
    for _ in range(rounds):
        t0 = time.perf_counter_ns()
        for _ in range(iterations):
            fn()
        elapsed_ns = time.perf_counter_ns() - t0
        per_op_us_samples.append((elapsed_ns / iterations) / 1_000.0)

    median_us = statistics.median(per_op_us_samples)
    return {
        "median_us": round(median_us, 3),
        "min_us": round(min(per_op_us_samples), 3),
        "max_us": round(max(per_op_us_samples), 3),
        "stdev_us": round(statistics.stdev(per_op_us_samples), 3) if len(per_op_us_samples) > 1 else 0.0,
        "ops_per_sec": round(1_000_000.0 / median_us, 1) if median_us > 0 else 0.0,
    }


def run_benchmarks() -> dict[str, Any]:
    config = {"warmup": 300, "rounds": 7, "iterations": 5_000}

    cases: dict[str, Callable[[], Any]] = {
        "mask_mobile_valid": lambda: mask_mobile("09123456789"),
        "mask_mobile_persian_intl": lambda: mask_mobile("+۹۸۹۱۲۳۴۵۶۷۸۹"),
        "mask_mobile_invalid_10_digit": lambda: mask_mobile("0912345678"),
        "mask_mobile_malformed": lambda: mask_mobile("0912345"),
        "mask_card_valid": lambda: mask_card("6037-9911-2233-4455"),
        "mask_card_malformed": lambda: mask_card("6037991122334455xyz"),
        "mask_national_code_valid": lambda: mask_national_code("7730123452"),
        "mask_national_code_8_digits": lambda: mask_national_code("10123458"),
        "mask_national_code_short": lambda: mask_national_code("123456"),
        "mask_email_standard": lambda: mask_email("kamrani.exe@gmail.com"),
        "mask_email_idn": lambda: mask_email("علی@مثال.ایران"),
        "mask_email_invalid_domain": lambda: mask_email("alice@bad!domain.com"),
        "mask_email_malformed": lambda: mask_email("user@"),
    }

    results = {name: _measure(fn, **config) for name, fn in cases.items()}
    return {
        "suite": "masking_benchmark",
        "parsikit_version": parsikit.__version__,
        "metadata": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
        },
        "baseline_comparison": {
            "baseline_3_3_3_available": False,
            "note": (
                "Comparable before-and-after performance data is unavailable. "
                "No standalone 3.3.3 git commit exists in this repository snapshot; "
                "results report reproducible absolute post-remediation measurements."
            ),
        },
        "config": config,
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ParsiKit Masking Benchmark Suite")
    parser.add_argument("--json", nargs="?", const="-", default=None, help="Output machine-readable JSON (stdout or file path)")
    args = parser.parse_args()

    report = run_benchmarks()
    if args.json is not None:
        payload = json.dumps(report, indent=2, ensure_ascii=False)
        if args.json == "-":
            print(payload)
        else:
            Path(args.json).write_text(payload + "\n", encoding="utf-8")
        return

    print("ParsiKit Masking Benchmark (per-operation latency in microseconds)")
    print("=" * 78)
    meta = report["metadata"]
    print(f"Python {meta['python_version']} | {meta['platform']} | CPUs: {meta['cpu_count']}")
    print("-" * 78)
    print(f"{'Benchmark':32s} {'Median':>9s} {'Min':>9s} {'Max':>9s} {'Stdev':>8s}")
    for name, stats in report["results"].items():
        print(
            f"{name:32s} {stats['median_us']:7.2f}us {stats['min_us']:7.2f}us "
            f"{stats['max_us']:7.2f}us {stats['stdev_us']:6.2f}us"
        )


if __name__ == "__main__":
    main()
