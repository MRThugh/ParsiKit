"""
benchmarks.gui_benchmark
~~~~~~~~~~~~~~~~~~~~~~~~
Reproducible performance benchmarks for ParsiKit GUI pipelines, cursor helpers,
and simulated widget adapter dispatch paths.
Run directly via: python3 benchmarks/gui_benchmark.py [--json [OUTPUT_PATH]]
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
from types import SimpleNamespace
from typing import Any, Callable

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import parsikit
from parsikit.gui import (
    _build_pipeline_formatter,
    _compute_structured_cursor_pos,
    _compute_text_cursor_pos,
    _format_card_number,
    _format_national_code,
    _format_postal_code,
    _format_sheba,
    _py_to_utf16_index,
    _utf16_to_py_index,
    bind_persian_input,
    unbind_persian_input,
)


class _BenchTkEntry:
    """Minimal simulated Tkinter Entry for adapter dispatch overhead timing."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._cursor = len(text)
        self._cb: Callable[[Any], Any] | None = None

    def get(self) -> str:
        return self._text

    def index(self, _mark: str) -> int:
        return self._cursor

    def delete(self, _s: Any, _e: Any) -> None:
        self._text = ""

    def insert(self, _pos: Any, chars: str) -> None:
        self._text = chars

    def icursor(self, pos: int) -> None:
        self._cursor = pos

    def bind(self, _seq: str, func: Callable[..., Any], add: str | None = None) -> str:
        self._cb = func
        return "bench_1"

    def unbind(self, _seq: str, _fid: str) -> None:
        self._cb = None

    def emit(self, ev: Any) -> None:
        if self._cb is not None:
            self._cb(ev)


class _BenchSignal:
    def __init__(self) -> None:
        self.slots: list[Callable[[str], None]] = []

    def connect(self, slot: Callable[[str], None]) -> None:
        if slot not in self.slots:
            self.slots.append(slot)

    def disconnect(self, slot: Callable[[str], None]) -> None:
        if slot in self.slots:
            self.slots.remove(slot)

    def emit(self, text: str) -> None:
        for slot in list(self.slots):
            slot(text)


class _BenchQLineEdit:
    """Minimal simulated QLineEdit for signal/UTF-16 adapter dispatch timing."""

    def __init__(self, text: str, cursor_u16: int) -> None:
        self._text = text
        self._cursor = cursor_u16
        self.textEdited = _BenchSignal()

    def cursorPosition(self) -> int:
        return self._cursor

    def setCursorPosition(self, pos: int) -> None:
        self._cursor = pos

    def setText(self, text: str) -> None:
        self._text = text


def _measure(fn: Callable[[], Any], *, warmup: int = 200, rounds: int = 7, iterations: int = 2_000) -> dict[str, float]:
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
    config = {"warmup": 200, "rounds": 7, "iterations": 2_000}

    p_text_default = _build_pipeline_formatter("text")
    p_text_smart = _build_pipeline_formatter("text", smart_spacing=True, digit_style="persian", snippets={"//salam": "سلام و درود"})
    p_card = _build_pipeline_formatter("card_number")
    p_sheba = _build_pipeline_formatter("sheba")

    pure_cases: dict[str, Callable[[], Any]] = {
        "format_card_number": lambda: _format_card_number("6037991122334455"),
        "format_national_code": lambda: _format_national_code("7730123452"),
        "format_postal_code": lambda: _format_postal_code("1234567890"),
        "format_sheba": lambda: _format_sheba("050170000000123456789012"),
        "cursor_structured": lambda: _compute_structured_cursor_pos("6037-a991", "6037-991", 6),
        "cursor_text_dual_edit": lambda: _compute_text_cursor_pos("ي سلام //salam", "ی سلام سلام و درود", 6),
        "utf16_roundtrip_emoji": lambda: _py_to_utf16_index("😀 سلام ۱۲۳", _utf16_to_py_index("😀 سلام ۱۲۳", 7)),
        "pipeline_text_default": lambda: p_text_default("ي كتاب سلام ", 11),
        "pipeline_text_smart_snippets_digits": lambda: p_text_smart("كتاب ها //salam 123 ", 18),
        "pipeline_card_number": lambda: p_card("6037991122334455", 16),
        "pipeline_sheba_bare_digits": lambda: p_sheba("050170000000123456789012", 24),
    }

    tk_bench = _BenchTkEntry("6037-9911-2233-4455")
    bind_persian_input(tk_bench, input_type="card_number")
    tk_noop_ev = SimpleNamespace(keysym="5", state=0)
    tk_ignored_ev = SimpleNamespace(keysym="Left", state=0)

    qt_bench = _BenchQLineEdit("😀 ۱۲۳", 6)
    bind_persian_input(qt_bench, input_type="text", digit_style="persian")

    def _tk_card_noop() -> None:
        tk_bench._text = "6037991122334455"
        tk_bench._cursor = 16
        tk_bench.emit(tk_noop_ev)

    def _qt_emoji_signal() -> None:
        qt_bench._text = "😀 123"
        qt_bench._cursor = 6
        qt_bench.textEdited.emit("😀 123")

    adapter_cases: dict[str, Callable[[], Any]] = {
        "sim_tk_ignored_nav_event": lambda: tk_bench.emit(tk_ignored_ev),
        "sim_tk_entry_card_roundtrip": _tk_card_noop,
        "sim_qt_line_edit_emoji_signal": _qt_emoji_signal,
    }

    results = {name: _measure(fn, **config) for name, fn in pure_cases.items()}
    adapter_results = {name: _measure(fn, **config) for name, fn in adapter_cases.items()}

    unbind_persian_input(tk_bench)
    unbind_persian_input(qt_bench)

    return {
        "suite": "gui_benchmark",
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
                "pure helper microbenchmarks and simulated widget-adapter dispatch benchmarks "
                "are reported separately as reproducible absolute post-remediation measurements."
            ),
        },
        "config": config,
        "results": results,
        "widget_simulation_results": adapter_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ParsiKit GUI Benchmark Suite")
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

    print("ParsiKit GUI Benchmark (per-operation latency in microseconds)")
    print("=" * 78)
    meta = report["metadata"]
    print(f"Python {meta['python_version']} | {meta['platform']} | CPUs: {meta['cpu_count']}")
    print("-" * 78)
    print(f"{'Pure Helpers & Pipelines':36s} {'Median':>9s} {'Min':>9s} {'Max':>9s} {'Stdev':>8s}")
    for name, stats in report["results"].items():
        print(
            f"{name:36s} {stats['median_us']:7.2f}us {stats['min_us']:7.2f}us "
            f"{stats['max_us']:7.2f}us {stats['stdev_us']:6.2f}us"
        )
    print("-" * 78)
    print(f"{'Simulated Widget Dispatch':36s} {'Median':>9s} {'Min':>9s} {'Max':>9s} {'Stdev':>8s}")
    for name, stats in report["widget_simulation_results"].items():
        print(
            f"{name:36s} {stats['median_us']:7.2f}us {stats['min_us']:7.2f}us "
            f"{stats['max_us']:7.2f}us {stats['stdev_us']:6.2f}us"
        )


if __name__ == "__main__":
    main()
