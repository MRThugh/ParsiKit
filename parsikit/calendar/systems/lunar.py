"""
parsikit.calendar.systems.lunar
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Islamic Lunar Hijri (Hijri Qamari) estimation calendar system.

IMPORTANT:
Islamic lunar months depend on actual crescent moon sighting and official
government announcements in each country. Tabular / mathematical Islamic
calculations MUST NEVER be represented as officially confirmed holidays.
Every event occurrence derived purely from this module carries an
'estimated' or 'calculated' status unless superseded by a verified yearly
override in overrides.json.
"""

from __future__ import annotations

import datetime
from typing import Literal

from parsikit.calendar.core import jdn_to_gregorian
from parsikit.calendar.exceptions import InvalidCalendarDateError, UnsupportedDateRangeError
from parsikit.calendar.models import CalendarDate
from parsikit.calendar.systems.base import BaseCalendarSystem

LunarMethod = Literal["tabular_civil", "tabular_kuwaiti"]

# Epoch JDNs (1 Muharram 1 AH):
# - Thursday epoch (Civil / Astronomical standard): July 16, 622 CE (Julian) = JDN 1948440
# - Friday epoch (Civil tabular variant): July 16, 622 CE (JDN 1948440) vs July 15 (1948439)
# Using standard Islamic epoch JDN 1948439 (1948439 + 1 = 1948440 for day 1 of year 1)
_ISLAMIC_EPOCH_CIVIL = 1948439
_ISLAMIC_EPOCH_KUWAITI = 1948438

# 30-year leap cycle sets (1-based year within 30-year cycle)
_CIVIL_LEAP_YEARS = frozenset({2, 5, 7, 10, 13, 16, 18, 21, 24, 26, 29})
_KUWAITI_LEAP_YEARS = frozenset({2, 5, 7, 10, 13, 15, 18, 21, 24, 26, 29})


class IslamicLunarCalendar(BaseCalendarSystem):
    """Tabular Islamic Lunar Hijri calendar for estimating lunar religious dates."""

    def __init__(self, method: LunarMethod = "tabular_civil") -> None:
        if method not in ("tabular_civil", "tabular_kuwaiti"):
            raise InvalidCalendarDateError(
                f"Unsupported lunar calculation method '{method}'. "
                "Choose 'tabular_civil' or 'tabular_kuwaiti'."
            )
        self._method: LunarMethod = method

    @property
    def method(self) -> LunarMethod:
        return self._method

    @property
    def name(self) -> str:
        return "islamic_lunar"

    @property
    def min_year(self) -> int:
        return 1

    @property
    def max_year(self) -> int:
        return 3000

    def accuracy_note(self, year: int) -> str:
        self.validate_year_range(year)
        return (
            f"Mathematical tabular Islamic lunar estimate ({self._method}) for {year} AH. "
            "Actual religious observance depends on crescent sighting and official announcements (+/- 1-2 days)."
        )

    def is_leap_year(self, year: int) -> bool:
        self.validate_year_range(year)
        pos = ((year - 1) % 30) + 1
        leap_set = _KUWAITI_LEAP_YEARS if self._method == "tabular_kuwaiti" else _CIVIL_LEAP_YEARS
        return pos in leap_set

    def days_in_month(self, year: int, month: int) -> int:
        self.validate_year_range(year)
        if not (1 <= month <= 12):
            raise InvalidCalendarDateError(f"Invalid Islamic lunar month: {month}")
        if month == 12:
            return 30 if self.is_leap_year(year) else 29
        return 30 if month % 2 == 1 else 29

    def _year_start_jdn(self, year: int) -> int:
        epoch = _ISLAMIC_EPOCH_KUWAITI if self._method == "tabular_kuwaiti" else _ISLAMIC_EPOCH_CIVIL
        if self._method == "tabular_kuwaiti":
            # Count leap years strictly prior to `year` in 30-year cycle
            full_cycles, rem = divmod(year - 1, 30)
            leap_count = full_cycles * 11 + sum(1 for y in range(1, rem + 1) if y in _KUWAITI_LEAP_YEARS)
            return epoch + (year - 1) * 354 + leap_count + 1
        return epoch + 354 * (year - 1) + (3 + 11 * year) // 30 + 1

    def to_jdn(self, year: int, month: int, day: int) -> int:
        self.validate_date(year, month, day)
        # Odd months 30, even months 29 -> ceil(29.5 * (month - 1))
        month_offset = (month - 1) * 29 + (month // 2)
        return self._year_start_jdn(year) + month_offset + (day - 1)

    def from_jdn(self, jdn: int) -> CalendarDate:
        epoch = _ISLAMIC_EPOCH_KUWAITI if self._method == "tabular_kuwaiti" else _ISLAMIC_EPOCH_CIVIL
        days = jdn - epoch
        if days < 1:
            raise UnsupportedDateRangeError(
                f"Julian Day Number {jdn} is before Islamic Lunar epoch."
            )
        year = (30 * days + 10646) // 10631
        year = max(self.min_year, min(self.max_year, year))
        while year > self.min_year and jdn < self._year_start_jdn(year):
            year -= 1
        while year < self.max_year and jdn >= self._year_start_jdn(year + 1):
            year += 1

        day_of_year = jdn - self._year_start_jdn(year)
        if day_of_year < 0 or day_of_year >= self.days_in_year(year):
            raise UnsupportedDateRangeError(
                f"Julian Day Number {jdn} falls outside Islamic Lunar range [1, {self.max_year}]."
            )

        month = 1
        rem = day_of_year
        for m in range(1, 13):
            mlen = self.days_in_month(year, m)
            if rem < mlen:
                month = m
                break
            rem -= mlen
        day = rem + 1
        gy, gm, gd = jdn_to_gregorian(jdn)
        return CalendarDate(
            year=year,
            month=month,
            day=day,
            calendar_system=self.name,
            gregorian_date=datetime.date(gy, gm, gd),
        )
