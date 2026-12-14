"""
parsikit.calendar.models
~~~~~~~~~~~~~~~~~~~~~~~~
Immutable domain models and controlled vocabularies for the Calendar Engine.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventCategory(str, Enum):
    """Controlled event categories."""

    NATIONAL = "national"
    RELIGIOUS = "religious"
    PERSIAN = "persian"
    HISTORICAL = "historical"
    CULTURAL = "cultural"
    INTERNATIONAL = "international"
    GOVERNMENTAL = "governmental"


class EventStatus(str, Enum):
    """Authoritative status / confidence level of an event occurrence."""

    OFFICIAL = "official"
    CALCULATED = "calculated"
    ESTIMATED = "estimated"
    PROVISIONAL = "provisional"


UNCONFIRMED_EVENT_STATUSES: frozenset[EventStatus] = frozenset(
    {EventStatus.ESTIMATED, EventStatus.PROVISIONAL}
)


class RuleType(str, Enum):
    """Supported recurrence and date-rule mechanisms."""

    FIXED_DATE = "fixed_date"
    GREGORIAN_FIXED = "gregorian_fixed"
    SOLAR_HIJRI_FIXED = "solar_hijri_fixed"
    ONE_TIME = "one_time"
    DATE_RANGE = "date_range"
    NTH_WEEKDAY = "nth_weekday"
    CROSS_CALENDAR = "cross_calendar"
    LUNAR_ESTIMATED = "lunar_estimated"


@dataclass(frozen=True, slots=True)
class DateRule:
    """Structured recurrence rule describing how an event occurs."""

    rule_type: RuleType
    calendar_system: str
    month: int | None = None
    day: int | None = None
    year: int | None = None
    end_month: int | None = None
    end_day: int | None = None
    duration_days: int = 1
    weekday: int | None = None  # Python weekday: 0=Monday .. 6=Sunday
    nth: int | None = None  # 1..5, or -1 for last weekday of month
    lunar_method: str = "tabular_civil"
    notes: str = ""


@dataclass(frozen=True, slots=True)
class CalendarDate:
    """Strongly typed immutable date within a specific calendar system."""

    year: int
    month: int
    day: int
    calendar_system: str
    gregorian_date: datetime.date

    @property
    def iso_gregorian(self) -> str:
        """Return the equivalent Gregorian date as YYYY-MM-DD."""
        return self.gregorian_date.isoformat()

    @property
    def weekday(self) -> int:
        """Return Python weekday integer (0=Monday .. 6=Sunday)."""
        return self.gregorian_date.weekday()

    def as_tuple(self) -> tuple[int, int, int]:
        """Return (year, month, day)."""
        return (self.year, self.month, self.day)

    def format(self, pattern: str = "YYYY/MM/DD") -> str:
        """Format as pattern replacing YYYY, MM, DD."""
        return (
            pattern.replace("YYYY", f"{self.year:04d}")
            .replace("MM", f"{self.month:02d}")
            .replace("DD", f"{self.day:02d}")
        )

    def __str__(self) -> str:
        return f"{self.year:04d}/{self.month:02d}/{self.day:02d}"


@dataclass(frozen=True, slots=True)
class WeekDayInfo:
    """Weekday metadata for a given date."""

    weekday: int  # 0=Monday .. 6=Sunday
    name: str
    short_name: str
    is_weekend: bool


@dataclass(frozen=True, slots=True)
class MonthInfo:
    """Metadata describing a calendar month."""

    year: int
    month: int
    name: str
    days_count: int
    calendar_system: str
    start_gregorian: datetime.date
    end_gregorian: datetime.date


@dataclass(frozen=True, slots=True)
class YearInfo:
    """Metadata describing a calendar year."""

    year: int
    calendar_system: str
    is_leap: bool
    days_count: int
    start_gregorian: datetime.date
    end_gregorian: datetime.date
    accuracy_note: str


@dataclass(frozen=True, slots=True)
class CalendarEvent:
    """Immutable base definition of a calendar event loaded from a dataset."""

    id: str
    country: str
    title: str
    category: EventCategory
    date_rule: DateRule
    calendar_system: str
    localized_titles: dict[str, str] = field(default_factory=dict)
    description: str = ""
    localized_descriptions: dict[str, str] = field(default_factory=dict)
    is_public_holiday: bool = False
    is_non_working_day: bool = False
    is_cultural_observance: bool = False
    status: EventStatus = EventStatus.OFFICIAL
    source: str = ""
    source_url: str = ""
    effective_from: int | None = None  # First calendar year in which recurring event occurs (not enactment date)
    effective_to: int | None = None
    notes: str = ""

    def localized_title(self, locale: str) -> str:
        """Return localized title with graceful fallback to base title."""
        if locale in self.localized_titles:
            return self.localized_titles[locale]
        lang = locale.split("-")[0].split("_")[0]
        for k, v in self.localized_titles.items():
            if k.split("-")[0].split("_")[0] == lang:
                return v
        return self.localized_titles.get("en", self.title)

    def localized_description(self, locale: str) -> str:
        """Return localized description with graceful fallback."""
        if locale in self.localized_descriptions:
            return self.localized_descriptions[locale]
        lang = locale.split("-")[0].split("_")[0]
        for k, v in self.localized_descriptions.items():
            if k.split("-")[0].split("_")[0] == lang:
                return v
        return self.localized_descriptions.get("en", self.description)


@dataclass(frozen=True, slots=True)
class EventOverride:
    """Official or country-specific yearly override for an event or one-time decree."""

    id: str
    country: str
    target_event_id: str | None
    year: int
    action: str  # "replace_date" | "cancel" | "add" | "update_status"
    month: int | None = None
    day: int | None = None
    duration_days: int = 1
    title: str | None = None
    localized_titles: dict[str, str] = field(default_factory=dict)
    description: str | None = None
    localized_descriptions: dict[str, str] = field(default_factory=dict)
    category: EventCategory | None = None
    is_public_holiday: bool | None = None
    is_non_working_day: bool | None = None
    is_cultural_observance: bool | None = None
    status: EventStatus = EventStatus.OFFICIAL
    override_scope: str = "yearly"  # "yearly" | "country"
    source: str = ""
    source_url: str = ""
    notes: str = ""


@dataclass(frozen=True, slots=True)
class EventOccurrence:
    """Concrete resolved occurrence of a CalendarEvent on a specific date."""

    event_id: str
    country: str
    date: CalendarDate
    title: str
    description: str
    category: EventCategory
    is_public_holiday: bool
    is_non_working_day: bool
    is_cultural_observance: bool
    status: EventStatus
    resolution_source: str  # "yearly_override" | "country_override" | "deterministic_rule" | "astronomical_rule" | "provisional_estimate"
    source: str
    source_url: str = ""
    day_index: int = 1
    total_days: int = 1
    original_estimated_date: CalendarDate | None = None
    notes: str = ""

    @property
    def is_confirmed(self) -> bool:
        """Return True when the occurrence is confirmed (not estimated or provisional)."""
        return self.status not in UNCONFIRMED_EVENT_STATUSES


@dataclass(frozen=True, slots=True)
class WorkdayOverride:
    """Annual working-day or transferred rest-day schedule override."""

    id: str
    country: str
    year: int
    month: int
    day: int
    is_non_working_day: bool
    transferred_from: datetime.date | None = None
    transferred_to: datetime.date | None = None
    source: str = ""
    source_url: str = ""
    notes: str = ""


@dataclass(frozen=True, slots=True)
class DaySummary:
    """Complete summary for a single day in a calendar query."""

    date: CalendarDate
    weekday: WeekDayInfo
    is_holiday: bool
    is_non_working_day: bool
    events: tuple[EventOccurrence, ...]
    formatted_date: str
    secondary_date: CalendarDate | None = None
    workday_override: WorkdayOverride | None = None


@dataclass(frozen=True, slots=True)
class MonthView:
    """Strongly typed return object for get_month()."""

    info: MonthInfo
    days: tuple[DaySummary, ...]
    events: tuple[EventOccurrence, ...]


@dataclass(frozen=True, slots=True)
class CalendarMonthGrid:
    """Calendar month grid aligned to the country's configured week start."""

    info: MonthInfo
    weekday_headers: tuple[WeekDayInfo, ...]
    weeks: tuple[tuple[DaySummary | None, ...], ...]


@dataclass(frozen=True, slots=True)
class DatasetValidationIssue:
    """Represents a single validation error or warning inside a dataset."""

    country: str
    dataset_type: str  # "events" | "overrides"
    event_id: str
    message: str
    severity: str = "error"  # "error" | "warning"


@dataclass(frozen=True, slots=True)
class DatasetValidationReport:
    """Summary of dataset validation across loaded or specified countries."""

    is_valid: bool
    schema_version: str
    issues: tuple[DatasetValidationIssue, ...]
    checked_countries: tuple[str, ...]
    event_count: int
    override_count: int
    details: dict[str, Any] = field(default_factory=dict)
