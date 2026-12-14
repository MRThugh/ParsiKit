"""
parsikit.calendar.systems.gregorian
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Proleptic Gregorian calendar system (used as primary civil calendar in Tajikistan
and as the universal interchange calendar).
"""

from __future__ import annotations

import datetime

from parsikit.calendar.core import (
    gregorian_days_in_month,
    gregorian_to_jdn,
    is_gregorian_leap,
    jdn_to_gregorian,
)
from parsikit.calendar.exceptions import UnsupportedDateRangeError
from parsikit.calendar.models import CalendarDate
from parsikit.calendar.systems.base import BaseCalendarSystem


class GregorianCalendar(BaseCalendarSystem):
    """Proleptic Gregorian calendar system (validated 1..9999 CE)."""

    @property
    def name(self) -> str:
        return "gregorian"

    @property
    def min_year(self) -> int:
        return 1

    @property
    def max_year(self) -> int:
        return 9999

    def is_leap_year(self, year: int) -> bool:
        self.validate_year_range(year)
        return is_gregorian_leap(year)

    def days_in_month(self, year: int, month: int) -> int:
        self.validate_year_range(year)
        return gregorian_days_in_month(year, month)

    def to_jdn(self, year: int, month: int, day: int) -> int:
        self.validate_date(year, month, day)
        return gregorian_to_jdn(year, month, day)

    def from_jdn(self, jdn: int) -> CalendarDate:
        gy, gm, gd = jdn_to_gregorian(jdn)
        if gy < self.min_year or gy > self.max_year:
            raise UnsupportedDateRangeError(
                f"Gregorian year {gy} is outside supported range [{self.min_year}, {self.max_year}]."
            )
        return CalendarDate(
            year=gy,
            month=gm,
            day=gd,
            calendar_system=self.name,
            gregorian_date=datetime.date(gy, gm, gd),
        )

    def to_gregorian(self, year: int, month: int, day: int) -> datetime.date:
        self.validate_date(year, month, day)
        return datetime.date(year, month, day)

    def from_gregorian(self, greg_date: datetime.date) -> CalendarDate:
        self.validate_year_range(greg_date.year)
        return CalendarDate(
            year=greg_date.year,
            month=greg_date.month,
            day=greg_date.day,
            calendar_system=self.name,
            gregorian_date=greg_date,
        )
