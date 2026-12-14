"""
benchmarks.calendar_benchmark
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Reproducible performance benchmarks for ParsiKit 3.3.3 Calendar Engine & Extraction.
Run directly via: python3 benchmarks/calendar_benchmark.py
"""

from __future__ import annotations

import datetime
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from parsikit.calendar import CalendarEngine
from parsikit.extraction import extract_iranian_data


def _time_ns(fn, iterations: int) -> tuple[float, float]:
    t0 = time.perf_counter_ns()
    for _ in range(iterations):
        fn()
    elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
    per_op_us = (elapsed_ms * 1000.0) / iterations
    return elapsed_ms, per_op_us


def main() -> None:
    ir = CalendarEngine("IR")
    af = CalendarEngine("AF")
    tj = CalendarEngine("TJ")

    # Warm up lazy datasets
    ir.get_holidays(1404)
    af.get_holidays(1404)
    tj.get_holidays(2025)

    g_sample = datetime.date(2025, 3, 21)

    conv_ms, conv_us = _time_ns(lambda: ir.from_gregorian(g_sample), 10_000)
    to_g_ms, to_g_us = _time_ns(lambda: ir.to_gregorian(1404, 1, 1), 10_000)
    leap_ms, leap_us = _time_ns(lambda: ir.is_leap_year(1403), 10_000)
    valid_ms, valid_us = _time_ns(lambda: ir.is_valid_date(1404, 6, 31), 10_000)

    # Cached O(1) day event lookup & workday transfer queries
    day_ms, day_us = _time_ns(lambda: ir.get_events(1404, 1, 1), 10_000)
    hol_ms, hol_us = _time_ns(lambda: ir.is_holiday(1404, 1, 1), 10_000)
    hol_est_ms, hol_est_us = _time_ns(
        lambda: ir.is_holiday(1405, 12, 19, include_estimated=True), 10_000
    )
    nwd_ms, nwd_us = _time_ns(lambda: tj.is_non_working_day(2026, 1, 10), 10_000)
    today_ms, today_us = _time_ns(lambda: ir.today(), 5_000)
    wd_cnt_ms, wd_cnt_us = _time_ns(
        lambda: tj.count_workdays((2026, 1, 1), (2026, 1, 31)), 500
    )
    month_ms, month_us = _time_ns(lambda: ir.get_events(1404, 1), 10_000)
    year_ms, year_us = _time_ns(lambda: ir.get_year_events(1404), 5_000)
    multi_ms, multi_us = _time_ns(
        lambda: (ir.get_holidays(1404), af.get_holidays(1404), tj.get_holidays(2025)),
        2_000,
    )

    # Cold uncached year index build (clear cache each time)
    cold_t0 = time.perf_counter_ns()
    cold_iters = 50
    for idx in range(cold_iters):
        CalendarEngine.clear_cache()
        ir.get_year_events(1400 + (idx % 10))
    cold_ms = (time.perf_counter_ns() - cold_t0) / 1_000_000.0
    cold_per_build_ms = cold_ms / cold_iters

    # Extraction benchmark
    sample_text = (
        "موبایل: ۰۹۱۲۳۴۵۶۷۸۹ | ثابت: 021-88888888 | کد ملی: ۷۷۳۰۱۲۳۴۵۲ | "
        "کد پستی: ۱۱۳۶۵-۱۳۳۷۵ | کارت: ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵ | "
        "شبا: IR062960000000100324200001 | پلاک: ۱۲ ب ۳۴۵ ایران ۱۱"
    )
    ext_ms, ext_us = _time_ns(lambda: extract_iranian_data(sample_text), 1_000)

    print("ParsiKit 3.3.3 Performance Benchmark")
    print("=" * 56)
    print(f"from_gregorian (10k):      {conv_ms:7.2f} ms ({conv_us:6.2f} us/op)")
    print(f"to_gregorian (10k):        {to_g_ms:7.2f} ms ({to_g_us:6.2f} us/op)")
    print(f"is_leap_year (10k):        {leap_ms:7.2f} ms ({leap_us:6.2f} us/op)")
    print(f"is_valid_date (10k):       {valid_ms:7.2f} ms ({valid_us:6.2f} us/op)")
    print(f"today() tz-aware (5k):     {today_ms:7.2f} ms ({today_us:6.2f} us/op)")
    print(f"get_events day O(1) (10k): {day_ms:7.2f} ms ({day_us:6.2f} us/op)")
    print(f"is_holiday O(1) (10k):     {hol_ms:7.2f} ms ({hol_us:6.2f} us/op)")
    print(f"is_holiday est O(1) (10k): {hol_est_ms:7.2f} ms ({hol_est_us:6.2f} us/op)")
    print(f"is_non_working_day (10k):  {nwd_ms:7.2f} ms ({nwd_us:6.2f} us/op)")
    print(f"count_workdays 31d (500):  {wd_cnt_ms:7.2f} ms ({wd_cnt_us:6.2f} us/op)")
    print(f"get_events month (10k):    {month_ms:7.2f} ms ({month_us:6.2f} us/op)")
    print(f"get_year_events (5k):      {year_ms:7.2f} ms ({year_us:6.2f} us/op)")
    print(f"multi-country (2k):        {multi_ms:7.2f} ms ({multi_us:6.2f} us/op)")
    print(f"cold year index build:     {cold_per_build_ms:7.3f} ms/build (50 builds)")
    print(f"extract_iranian_data (1k): {ext_ms:7.2f} ms ({ext_us:6.2f} us/op)")


if __name__ == "__main__":
    main()
