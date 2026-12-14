"""
parsikit.calendar.exceptions
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Structured exceptions for the ParsiKit Modular Calendar Engine.
"""

from __future__ import annotations

from parsikit.exceptions import ParsiKitError


class CalendarError(ParsiKitError):
    """Base exception for all calendar engine errors."""


class InvalidCountryError(CalendarError, ValueError):
    """Raised when an unsupported or invalid country code is requested."""


class InvalidLocaleError(CalendarError, ValueError):
    """Raised when an unsupported or invalid locale code is requested."""


class InvalidCalendarDateError(CalendarError, ValueError):
    """Raised when a year, month, or day is invalid for the target calendar."""


class UnsupportedDateRangeError(CalendarError, ValueError):
    """Raised when a date falls outside a calendar system's validated range."""


class InvalidEventQueryError(CalendarError, ValueError):
    """Raised when an event query uses invalid filters or bounds."""


class DatasetValidationError(CalendarError, ValueError):
    """Raised when an event or override dataset fails schema or integrity checks."""
