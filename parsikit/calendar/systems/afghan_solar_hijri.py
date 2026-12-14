"""
parsikit.calendar.systems.afghan_solar_hijri
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Official Afghan Solar Hijri (Shamsi / Taqwim) calendar system.

Design & Mode Documentation:
- Afghanistan adopted the Solar Hijri calendar in 1301 SH (1922 CE)
  and standardized month lengths (6x31 + 5x30 + 29/30) in 1336 SH (1957 CE).
- Three explicit calculation modes are supported (standard remains default for
  backward compatibility and technical convention alignment):
  1. `mode="standard"` (default): Evaluates direct Meeus Ch. 27 vernal equinox
     against Tehran 52.5 deg E across 1250..1550 SH and falls back to Borkowski
     (1996) outside that window. Matches common CLDR/ICU Solar Hijri tables
     (e.g., 1403 SH = 2024-03-20, 1404 SH = 2025-03-21, 1408 SH = 2029-03-20);
     presented as a widely used technical convention rather than an exclusive
     government decree.
  2. `mode="kabul_astronomical"`: Evaluates the direct Meeus Ch. 27 vernal
     equinox against apparent solar noon at the Kabul meridian (69.1833 deg E,
     UTC+4:30) across 1250..1550 SH, falling back to Borkowski (1996) outside
     that window. Because Kabul is ~16.68 deg east of Tehran, equinoxes around
     07:45-08:45 UT (e.g., 1375, 1379, 1408 SH / 2029-03-20 ~08:01 UT) fall before
     noon in Tehran but after noon in Kabul, shifting 1 Hamal by 1 day
     (2029-03-21 in Kabul vs 2029-03-20 in Tehran).
  3. `mode="arithmetic_33"`: Pure 33-year arithmetic cycle anchored at 979 SH
     (algorithmic approximation; matches `standard` across 1178..1633 SH except
     1503 SH / 2124 CE, and differs from `kabul_astronomical` on 1375, 1379,
     and 1408 SH).
"""

from __future__ import annotations

import datetime
from typing import Literal

from parsikit.cache import memoize
from parsikit.calendar.core import (
    astronomical_equinox_nowruz_jdn,
    borkowski_jalali_year_start_jdn,
    gregorian_to_jdn,
    jdn_to_gregorian,
    solar_hijri_day_of_year,
    solar_hijri_month_day_from_offset,
    solar_hijri_month_length,
)
from parsikit.calendar.exceptions import InvalidCalendarDateError, UnsupportedDateRangeError
from parsikit.calendar.models import CalendarDate
from parsikit.calendar.systems.base import BaseCalendarSystem

KABUL_LONGITUDE_DEG = 69.1833
AfghanLeapMode = Literal["standard", "kabul_astronomical", "arithmetic_33"]
_OFFICIAL_STANDARDIZATION_YEAR = 1336
_DIRECT_ASTRO_MIN_YEAR = 1250
_DIRECT_ASTRO_MAX_YEAR = 1550


@memoize(maxsize=2048)
def _arithmetic_33_year_start_jdn(year: int) -> int:
    """Compute 1 Hamal JDN under the classical 33-year arithmetic cycle anchored at 979 SH."""
    jy2 = year - 979
    j_day_no = 365 * jy2 + (jy2 // 33) * 8 + (jy2 % 33 + 3) // 4
    g_day_no = j_day_no + 79
    gy = 1600 + 400 * (g_day_no // 146097)
    g_day_no %= 146097
    leap = 1
    if g_day_no >= 36525:
        g_day_no -= 1
        gy += 100 * (g_day_no // 36524)
        g_day_no %= 36524
        if g_day_no >= 365:
            g_day_no += 1
        else:
            leap = 0
    gy += 4 * (g_day_no // 1461)
    g_day_no %= 1461
    if g_day_no >= 366:
        leap = 0
        g_day_no -= 1
        gy += g_day_no // 365
        g_day_no %= 365
    g_d_m = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    for i in range(12):
        if g_day_no < g_d_m[i + 1]:
            gm = i + 1
            gd = g_day_no + 1
            return gregorian_to_jdn(gy, gm, gd)
        g_day_no -= g_d_m[i + 1]
    return gregorian_to_jdn(gy, 12, 31)


@memoize(maxsize=4096)
def _afghan_year_start_jdn(year: int, mode: AfghanLeapMode) -> int:
    if mode == "standard":
        if _DIRECT_ASTRO_MIN_YEAR <= year <= _DIRECT_ASTRO_MAX_YEAR:
            return astronomical_equinox_nowruz_jdn(year + 621, 52.5)
        return borkowski_jalali_year_start_jdn(year)
    if mode == "kabul_astronomical":
        if _DIRECT_ASTRO_MIN_YEAR <= year <= _DIRECT_ASTRO_MAX_YEAR:
            return astronomical_equinox_nowruz_jdn(year + 621, KABUL_LONGITUDE_DEG)
        return borkowski_jalali_year_start_jdn(year)
    if mode == "arithmetic_33":
        return _arithmetic_33_year_start_jdn(year)
    raise InvalidCalendarDateError(f"Unsupported Afghan Solar Hijri mode: {mode!r}")


class AfghanSolarHijriCalendar(BaseCalendarSystem):
    """Afghan Solar Hijri (Shamsi / Taqwim) calendar system."""

    def __init__(self, mode: AfghanLeapMode = "standard") -> None:
        if mode not in ("standard", "kabul_astronomical", "arithmetic_33"):
            raise InvalidCalendarDateError(
                f"Invalid Afghan Solar Hijri mode '{mode}'. "
                "Choose 'standard', 'kabul_astronomical', or 'arithmetic_33'."
            )
        self._mode: AfghanLeapMode = mode

    @property
    def mode(self) -> AfghanLeapMode:
        """Configured year-boundary / leap calculation mode."""
        return self._mode

    @property
    def name(self) -> str:
        return "afghan_solar_hijri"

    @property
    def min_year(self) -> int:
        return 1

    @property
    def max_year(self) -> int:
        return 3000

    def accuracy_note(self, year: int) -> str:
        self.validate_year_range(year)
        if year < 1301:
            return (
                f"Proleptic date prior to Afghanistan's adoption of Solar Hijri in 1301 SH (1922 CE) "
                f"[mode={self._mode}]."
            )
        if year < _OFFICIAL_STANDARDIZATION_YEAR:
            return (
                f"Historical date prior to the 1336 SH (1957 CE) Afghan month-length standardization "
                f"[mode={self._mode}]."
            )
        if self._mode == "kabul_astronomical":
            if _DIRECT_ASTRO_MIN_YEAR <= year <= _DIRECT_ASTRO_MAX_YEAR:
                return (
                    f"Direct Meeus Ch. 27 vernal equinox at Kabul meridian (69.1833 deg E, UTC+4:30) for year {year} "
                    "(computed across 1250-1550 SH; diverges by 1 day from standard 52.5 deg E on boundary years "
                    "1375, 1379, and 1408 SH / 2029 CE)."
                )
            return (
                f"Long-range approximation for year {year} under Kabul mode "
                "(falls back to Borkowski 1996 outside 1250-1550 SH; subject to secular Delta-T uncertainty)."
            )
        if self._mode == "arithmetic_33":
            return (
                f"33-year arithmetic cycle approximation anchored at 979 SH for year {year} "
                "(not an astronomical calculation; matches 'standard' across 1178-1633 SH except 1503 SH / 2124 CE, "
                "and differs from 'kabul_astronomical' on boundary years 1375, 1379, and 1408 SH)."
            )
        if _DIRECT_ASTRO_MIN_YEAR <= year <= _DIRECT_ASTRO_MAX_YEAR:
            return (
                f"Post-1957 technical convention (standard mode: direct Meeus Ch. 27 equinox at 52.5 deg E across "
                f"1250-1550 SH, aligned with CLDR/ICU) for year {year}; not asserted as an exclusive statutory decree. "
                "Use mode='kabul_astronomical' for Kabul 69.1833 deg E solar-noon transitions (diverges in 1375, 1379, and 1408 SH)."
            )
        return (
            f"Long-range standard Afghan Solar Hijri approximation for year {year} "
            "(Borkowski 1996 outside 1250-1550 SH; subject to secular Delta-T uncertainty)."
        )

    def year_start_jdn(self, year: int) -> int:
        """Return the JDN of 1 Hamal of `year` under the configured mode."""
        self.validate_year_range(year)
        return _afghan_year_start_jdn(year, self._mode)

    def is_leap_year(self, year: int) -> bool:
        self.validate_year_range(year)
        next_start = _afghan_year_start_jdn(year + 1, self._mode) if year < self.max_year else (
            borkowski_jalali_year_start_jdn(year + 1)
            if self._mode != "arithmetic_33"
            else _arithmetic_33_year_start_jdn(year + 1)
        )
        return (next_start - _afghan_year_start_jdn(year, self._mode)) == 366

    def days_in_year(self, year: int) -> int:
        return 366 if self.is_leap_year(year) else 365

    def days_in_month(self, year: int, month: int) -> int:
        self.validate_year_range(year)
        return solar_hijri_month_length(month, self.is_leap_year(year))

    def to_jdn(self, year: int, month: int, day: int) -> int:
        self.validate_date(year, month, day)
        start_jdn = _afghan_year_start_jdn(year, self._mode)
        offset = solar_hijri_day_of_year(month, day, self.is_leap_year(year))
        return start_jdn + offset

    def from_jdn(self, jdn: int) -> CalendarDate:
        gy, gm, gd = jdn_to_gregorian(jdn)
        approx_year = gy - 621
        if gm <= 3:
            approx_year -= 1
        year = max(self.min_year, min(self.max_year, approx_year))
        while year > self.min_year and jdn < _afghan_year_start_jdn(year, self._mode):
            year -= 1
        while year < self.max_year and jdn >= _afghan_year_start_jdn(year + 1, self._mode):
            year += 1

        start_jdn = _afghan_year_start_jdn(year, self._mode)
        day_offset = jdn - start_jdn
        max_offset = self.days_in_year(year) - 1
        if day_offset < 0 or day_offset > max_offset:
            raise UnsupportedDateRangeError(
                f"Julian Day Number {jdn} falls outside Afghan Solar Hijri supported range "
                f"[{self.min_year}, {self.max_year}]."
            )
        month, day = solar_hijri_month_day_from_offset(day_offset)
        return CalendarDate(
            year=year,
            month=month,
            day=day,
            calendar_system=self.name,
            gregorian_date=datetime.date(gy, gm, gd),
        )
