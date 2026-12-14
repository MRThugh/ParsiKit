"""
parsikit.calendar.protocols
~~~~~~~~~~~~~~~~~~~~~~~~~~~
Structural typing protocols for extensible calendar systems, profiles, and repositories.
"""

from __future__ import annotations

import datetime
from typing import Protocol, runtime_checkable

from parsikit.calendar.models import CalendarDate, CalendarEvent, EventOverride


@runtime_checkable
class CalendarSystemProtocol(Protocol):
    """Contract implemented by every calendar mathematics system."""

    @property
    def name(self) -> str:
        """Canonical identifier of the calendar system."""

    @property
    def min_year(self) -> int:
        """Minimum supported calendar year."""

    @property
    def max_year(self) -> int:
        """Maximum supported calendar year."""

    def is_leap_year(self, year: int) -> bool:
        """Return True if the given year is a leap year."""

    def days_in_month(self, year: int, month: int) -> int:
        """Return the number of days in the specified month of the year."""

    def days_in_year(self, year: int) -> int:
        """Return the total number of days in the specified year."""

    def is_valid_date(self, year: int, month: int, day: int) -> bool:
        """Return True if (year, month, day) is valid in this calendar."""

    def to_gregorian(self, year: int, month: int, day: int) -> datetime.date:
        """Convert (year, month, day) in this calendar to a standard Gregorian date."""

    def from_gregorian(self, greg_date: datetime.date) -> CalendarDate:
        """Convert a Gregorian date into a CalendarDate in this calendar."""

    def to_jdn(self, year: int, month: int, day: int) -> int:
        """Convert (year, month, day) in this calendar to a Julian Day Number."""

    def from_jdn(self, jdn: int) -> CalendarDate:
        """Convert a Julian Day Number to a CalendarDate in this calendar."""


@runtime_checkable
class CountryProfileProtocol(Protocol):
    """Contract for country-specific calendar conventions and defaults."""

    @property
    def country_code(self) -> str:
        """ISO 3166-1 alpha-2 country code (e.g. 'IR', 'AF', 'TJ')."""

    @property
    def default_locale(self) -> str:
        """Default BCP-47 style locale identifier (e.g. 'fa-IR', 'fa-AF', 'tg-TJ')."""

    @property
    def supported_locales(self) -> tuple[str, ...]:
        """Locales supported by this country profile."""

    @property
    def calendar_system(self) -> CalendarSystemProtocol:
        """Primary civil calendar system used by the country."""

    @property
    def week_start_weekday(self) -> int:
        """Python weekday integer (0=Mon .. 6=Sun) for the first day of the week."""

    @property
    def weekend_weekdays(self) -> frozenset[int]:
        """Python weekday integers considered official weekly rest days."""


@runtime_checkable
class EventRepositoryProtocol(Protocol):
    """Contract for loading and validating country event definitions and overrides."""

    def load_events(self, country: str) -> tuple[CalendarEvent, ...]:
        """Load validated base event definitions for a country."""

    def load_overrides(self, country: str) -> tuple[EventOverride, ...]:
        """Load validated yearly/country overrides for a country."""
