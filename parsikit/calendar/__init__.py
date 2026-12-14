"""
parsikit.calendar
~~~~~~~~~~~~~~~~~
ParsiKit Modular Calendar Engine supporting Iran (IR), Afghanistan (AF), and
Tajikistan (TJ) with country-specific civil calendar systems, astronomical
equinox precision, indexed event/holiday lookup, and decoupled localization.
"""

from __future__ import annotations

from parsikit.calendar.engine import CalendarEngine
from parsikit.calendar.events import (
    JsonEventRepository,
    YearEventIndex,
    clear_event_index_cache,
    get_default_repository,
    get_event_index_cache_info,
    validate_dataset_dicts,
)
from parsikit.calendar.exceptions import (
    CalendarError,
    DatasetValidationError,
    InvalidCalendarDateError,
    InvalidCountryError,
    InvalidEventQueryError,
    InvalidLocaleError,
    UnsupportedDateRangeError,
)
from parsikit.calendar.localization import (
    format_localized_date,
    get_month_name,
    get_weekday_name,
    normalize_locale,
)
from parsikit.calendar.models import (
    CalendarDate,
    CalendarEvent,
    CalendarMonthGrid,
    DatasetValidationIssue,
    DatasetValidationReport,
    DateRule,
    DaySummary,
    EventCategory,
    EventOccurrence,
    EventOverride,
    EventStatus,
    MonthInfo,
    MonthView,
    RuleType,
    WeekDayInfo,
    WorkdayOverride,
    YearInfo,
)
from parsikit.calendar.profiles import (
    SUPPORTED_COUNTRIES,
    CountryProfile,
    build_afghanistan_profile,
    build_iran_profile,
    build_tajikistan_profile,
    get_country_profile,
)
from parsikit.calendar.protocols import (
    CalendarSystemProtocol,
    CountryProfileProtocol,
    EventRepositoryProtocol,
)
from parsikit.calendar.systems import (
    AfghanSolarHijriCalendar,
    BaseCalendarSystem,
    GregorianCalendar,
    IranianSolarHijriCalendar,
    IslamicLunarCalendar,
)

__all__ = [
    # Engine
    "CalendarEngine",
    # Profiles
    "CountryProfile",
    "SUPPORTED_COUNTRIES",
    "get_country_profile",
    "build_iran_profile",
    "build_afghanistan_profile",
    "build_tajikistan_profile",
    # Systems
    "BaseCalendarSystem",
    "GregorianCalendar",
    "IranianSolarHijriCalendar",
    "AfghanSolarHijriCalendar",
    "IslamicLunarCalendar",
    # Protocols
    "CalendarSystemProtocol",
    "CountryProfileProtocol",
    "EventRepositoryProtocol",
    # Models & Enums
    "EventCategory",
    "EventStatus",
    "RuleType",
    "DateRule",
    "CalendarDate",
    "WeekDayInfo",
    "MonthInfo",
    "YearInfo",
    "CalendarEvent",
    "EventOverride",
    "WorkdayOverride",
    "EventOccurrence",
    "DaySummary",
    "MonthView",
    "CalendarMonthGrid",
    "DatasetValidationIssue",
    "DatasetValidationReport",
    # Repository & Indexing
    "JsonEventRepository",
    "YearEventIndex",
    "get_default_repository",
    "validate_dataset_dicts",
    "clear_event_index_cache",
    "get_event_index_cache_info",
    # Localization
    "normalize_locale",
    "get_month_name",
    "get_weekday_name",
    "format_localized_date",
    # Exceptions
    "CalendarError",
    "InvalidCountryError",
    "InvalidLocaleError",
    "InvalidCalendarDateError",
    "UnsupportedDateRangeError",
    "InvalidEventQueryError",
    "DatasetValidationError",
]
