"""
Runnable demonstration of ParsiKit 3.3.4:
  1. Multi-country Modular Calendar Engine (IR, AF, TJ)
  2. Universal Iranian Data Extractor
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from parsikit import CalendarEngine, extract_iranian_data


def main() -> None:
    print("=== ParsiKit 3.3.4 Multi-Country Calendar Engine ===")
    for code in CalendarEngine.supported_countries():
        engine = CalendarEngine(code)
        year = 1404 if code in ("IR", "AF") else 2025
        holidays = engine.get_holidays(year)
        print(
            f"[{code}] calendar={engine.calendar_system.name}, locale={engine.locale}, "
            f"week_start={engine.profile.week_start_weekday}, holidays({year})={len(holidays)}"
        )

    ir = CalendarEngine("IR")
    print("Nowruz 1404 (IR):", ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))
    print("Workdays in Farvardin 1404 (IR):", ir.count_workdays((1404, 1, 1), (1404, 1, 31)))

    print("\n=== ParsiKit 3.3.4 Universal Iranian Data Extractor ===")
    sample = "شماره تماس: ۰۹۱۲۳۴۵۶۷۸۹ | شبا: IR062960000000100324200001 | کد پستی: ۱۱۳۶۵-۱۳۳۷۵"
    for match in extract_iranian_data(sample, mask=True):
        print(
            f"- {match.type}: normalized={match.normalized_value}, "
            f"masked={match.masked_value}, span=({match.start}, {match.end})"
        )


if __name__ == "__main__":
    main()
