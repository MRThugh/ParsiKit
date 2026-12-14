"""
parsikit.calendar.systems.base
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Base calendar system implementation providing range checking, date validation,
Gregorian interconversion, and arithmetic operations.
"""

from __future__ import annotations

import datetime
from abc import ABC, abstractmethod

from parsikit.calendar.core import gregorian_to_jdn, jdn_to_gregorian, jdn_to_weekday
from parsikit.calendar.exceptions import InvalidCalendarDateError, UnsupportedDateRangeError
from parsikit.calendar.models import CalendarDate


class BaseCalendarSystem(ABC):
    """Abstract base class for deterministic and estimated calendar systems."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Canonical calendar system identifier."""

    @property
    @abstractmethod
    def min_year(self) -> int:
        """Minimum supported year."""

    @property
    @abstractmethod
    def max_year(self) -> int:
        """Maximum supported year."""

    def validate_year_range(self, year: int) -> None:
        """Ensure year is an integer within [min_year, max_year]."""
        if not isinstance(year, int) or isinstance(year, bool):
            raise InvalidCalendarDateError(f"Year must be an integer, got {type(year).__name__}.")
        if year < self.min_year or year > self.max_year:
            raise UnsupportedDateRangeError(
                f"Year {year} is outside supported range [{self.min_year}, {self.max_year}] "
                f"for calendar system '{self.name}'."
            )

    def accuracy_note(self, year: int) -> str:
        """Return an explicit statement describing calculation accuracy for `year`."""
        self.validate_year_range(year)
        return "Exact within supported calendar range."

    @abstractmethod
    def is_leap_year(self, year: int) -> bool:
        """Return True if `year` is a leap year."""

    @abstractmethod
    def days_in_month(self, year: int, month: int) -> int:
        """Return the number of days in `month` (1..12) of `year`."""

    def days_in_year(self, year: int) -> int:
        """Return total number of days in `year`."""
        self.validate_year_range(year)
        return sum(self.days_in_month(year, m) for m in range(1, 13))

    def validate_date(self, year: int, month: int, day: int) -> None:
        """Validate (year, month, day), raising structured calendar exceptions."""
        self.validate_year_range(year)
        if not isinstance(month, int) or isinstance(month, bool) or not (1 <= month <= 12):
            raise InvalidCalendarDateError(
                f"Invalid month {month!r} for calendar '{self.name}'. Must be 1..12."
            )
        max_day = self.days_in_month(year, month)
        if not isinstance(day, int) or isinstance(day, bool) or not (1 <= day <= max_day):
            raise InvalidCalendarDateError(
                f"Invalid day {day!r} for {year:04d}-{month:02d} in '{self.name}' (valid 1..{max_day})."
            )

    def is_valid_date(self, year: int, month: int, day: int) -> bool:
        """Return True if (year, month, day) is valid and within supported range."""
        try:
            self.validate_date(year, month, day)
            return True
        except (InvalidCalendarDateError, UnsupportedDateRangeError):
            return False

    @abstractmethod
    def to_jdn(self, year: int, month: int, day: int) -> int:
        """Convert (year, month, day) to Julian Day Number."""

    @abstractmethod
    def from_jdn(self, jdn: int) -> CalendarDate:
        """Convert Julian Day Number to CalendarDate."""

    def to_gregorian(self, year: int, month: int, day: int) -> datetime.date:
        """Convert (year, month, day) in this calendar to datetime.date."""
        jdn = self.to_jdn(year, month, day)
        gy, gm, gd = jdn_to_gregorian(jdn)
        return datetime.date(gy, gm, gd)

    def from_gregorian(self, greg_date: datetime.date) -> CalendarDate:
        """Convert a Gregorian datetime.date to CalendarDate."""
        if not isinstance(greg_date, datetime.date):
            raise InvalidCalendarDateError(
                f"Expected datetime.date, got {type(greg_date).__name__}."
            )
        jdn = gregorian_to_jdn(greg_date.year, greg_date.month, greg_date.day)
        return self.from_jdn(jdn)

    def weekday(self, year: int, month: int, day: int) -> int:
        """Return Python weekday (0=Monday .. 6=Sunday)."""
        return jdn_to_weekday(self.to_jdn(year, month, day))

    def add_days(self, year: int, month: int, day: int, delta_days: int) -> CalendarDate:
        """Return CalendarDate shifted by `delta_days`."""
        jdn = self.to_jdn(year, month, day)
        return self.from_jdn(jdn + delta_days)

    def month_boundaries(self, year: int, month: int) -> tuple[CalendarDate, CalendarDate]:
        """Return the first and last CalendarDate of (year, month)."""
        last_day = self.days_in_month(year, month)
        start = CalendarDate(year, month, 1, self.name, self.to_gregorian(year, month, 1))
        end = CalendarDate(year, month, last_day, self.name, self.to_gregorian(year, month, last_day))
        return start, end

    def year_boundaries(self, year: int) -> tuple[CalendarDate, CalendarDate]:
        """Return the first and last CalendarDate of `year`."""
        self.validate_year_range(year)
        last_day = self.days_in_month(year, 12)
        start = CalendarDate(year, 1, 1, self.name, self.to_gregorian(year, 1, 1))
        end = CalendarDate(year, 12, last_day, self.name, self.to_gregorian(year, 12, last_day))
        return start, end
