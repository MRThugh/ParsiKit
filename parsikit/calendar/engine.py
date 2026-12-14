"""
parsikit.calendar.engine
~~~~~~~~~~~~~~~~~~~~~~~~
Primary facade of the ParsiKit Modular Calendar Engine.
"""

from __future__ import annotations

from collections.abc import Callable
import datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from parsikit.cache import CacheInfo
from parsikit.calendar.events.indexing import (
    YearEventIndex,
    build_year_event_index,
    clear_event_index_cache,
    get_event_index_cache_info,
)
from parsikit.calendar.events.repository import JsonEventRepository, get_default_repository
from parsikit.calendar.exceptions import (
    CalendarError,
    InvalidCalendarDateError,
    InvalidEventQueryError,
)
from parsikit.calendar.localization import (
    format_localized_date,
    get_month_name,
    get_weekday_name,
    normalize_locale,
)
from parsikit.calendar.models import (
    CalendarDate,
    CalendarMonthGrid,
    DatasetValidationReport,
    DaySummary,
    EventCategory,
    EventOccurrence,
    EventStatus,
    MonthInfo,
    MonthView,
    WeekDayInfo,
    WorkdayOverride,
    YearInfo,
)
from parsikit.calendar.profiles import SUPPORTED_COUNTRIES, CountryProfile, get_country_profile
from parsikit.calendar.protocols import EventRepositoryProtocol
from parsikit.calendar.systems.afghan_solar_hijri import AfghanLeapMode, AfghanSolarHijriCalendar
from parsikit.calendar.systems.base import BaseCalendarSystem
from parsikit.calendar.systems.gregorian import GregorianCalendar
from parsikit.calendar.systems.iranian_solar_hijri import IranianSolarHijriCalendar
from parsikit.calendar.systems.lunar import IslamicLunarCalendar, LunarMethod

DateLike = CalendarDate | datetime.date | tuple[int, int, int]

_FIXED_TZ_FALLBACKS: dict[str, datetime.tzinfo] = {
    "Asia/Tehran": datetime.timezone(datetime.timedelta(hours=3, minutes=30), name="Asia/Tehran"),
    "Asia/Kabul": datetime.timezone(datetime.timedelta(hours=4, minutes=30), name="Asia/Kabul"),
    "Asia/Dushanbe": datetime.timezone(datetime.timedelta(hours=5), name="Asia/Dushanbe"),
    "UTC": datetime.timezone.utc,
}


def _coerce_category(category: EventCategory | str | None) -> EventCategory | None:
    if category is None:
        return None
    if isinstance(category, EventCategory):
        return category
    try:
        return EventCategory(str(category).strip().lower())
    except ValueError as exc:
        valid = ", ".join(c.value for c in EventCategory)
        raise InvalidEventQueryError(
            f"Invalid event category '{category}'. Valid categories: {valid}."
        ) from exc


def _coerce_status(status: EventStatus | str | None) -> EventStatus | None:
    if status is None:
        return None
    if isinstance(status, EventStatus):
        return status
    try:
        return EventStatus(str(status).strip().lower())
    except ValueError as exc:
        valid = ", ".join(s.value for s in EventStatus)
        raise InvalidEventQueryError(
            f"Invalid event status '{status}'. Valid statuses: {valid}."
        ) from exc


class CalendarEngine:
    """Country-aware modular calendar engine supporting IR, AF, and TJ."""

    def __init__(
        self,
        country: str = "IR",
        *,
        locale: str | None = None,
        afghan_mode: AfghanLeapMode = "standard",
        lunar_method: LunarMethod = "tabular_civil",
        repository: EventRepositoryProtocol | None = None,
        clock: Callable[[], datetime.datetime] | None = None,
    ) -> None:
        self._profile: CountryProfile = get_country_profile(country, afghan_mode=afghan_mode)
        self._locale: str = (
            normalize_locale(locale) if locale is not None else self._profile.default_locale
        )
        self._lunar_method: LunarMethod = lunar_method
        self._lunar_calendar = IslamicLunarCalendar(method=lunar_method)
        self._repository: EventRepositoryProtocol = repository or get_default_repository()
        self._afghan_mode: AfghanLeapMode = afghan_mode
        self._cache_variant: str = afghan_mode if self._profile.country_code == "AF" else "default"
        self._clock: Callable[[], datetime.datetime] | None = clock

    @property
    def country(self) -> str:
        """ISO country code ('IR', 'AF', 'TJ')."""
        return self._profile.country_code

    @property
    def locale(self) -> str:
        """Active BCP-47 locale for date/event formatting."""
        return self._locale

    @property
    def profile(self) -> CountryProfile:
        """Country profile configuration."""
        return self._profile

    @property
    def calendar_system(self) -> BaseCalendarSystem:
        """Primary civil calendar system for this country."""
        return self._profile.calendar_system

    @property
    def secondary_calendar_system(self) -> BaseCalendarSystem | None:
        """Optional secondary calendar system (e.g. Gregorian alongside Solar Hijri)."""
        return self._profile.secondary_calendar_system

    @property
    def lunar_calendar(self) -> IslamicLunarCalendar:
        """Configured Islamic lunar estimation calendar."""
        return self._lunar_calendar

    @property
    def repository(self) -> EventRepositoryProtocol:
        """Active event and override repository."""
        return self._repository

    @staticmethod
    def supported_countries() -> tuple[str, ...]:
        """Return supported ISO country codes."""
        return SUPPORTED_COUNTRIES

    @staticmethod
    def clear_cache() -> None:
        """Clear cached event indexes."""
        clear_event_index_cache()

    @staticmethod
    def cache_info() -> CacheInfo:
        """Return cache hit/miss metrics for year event indexes."""
        return get_event_index_cache_info()

    def _resolve_locale(self, locale: str | None) -> str:
        return normalize_locale(locale) if locale is not None else self._locale

    def _get_year_index(self, year: int, locale: str) -> YearEventIndex:
        self.calendar_system.validate_year_range(year)
        return build_year_event_index(
            country=self.country,
            year=year,
            calendar_system=self.calendar_system,
            repository=self._repository,
            locale=locale,
            lunar_method=self._lunar_method,
            cache_variant=self._cache_variant,
        )

    def _coerce_local_date(self, value: DateLike) -> CalendarDate:
        if isinstance(value, CalendarDate):
            if value.calendar_system == self.calendar_system.name:
                self.calendar_system.validate_date(value.year, value.month, value.day)
                return value
            return self.calendar_system.from_gregorian(value.gregorian_date)
        if isinstance(value, datetime.date):
            return self.calendar_system.from_gregorian(value)
        if isinstance(value, tuple) and len(value) == 3:
            y, m, d = value
            self.calendar_system.validate_date(y, m, d)
            return CalendarDate(
                year=y,
                month=m,
                day=d,
                calendar_system=self.calendar_system.name,
                gregorian_date=self.calendar_system.to_gregorian(y, m, d),
            )
        raise InvalidCalendarDateError(
            f"Expected CalendarDate, datetime.date, or (year, month, day) tuple, got {type(value).__name__}."
        )

    def _resolve_tzinfo(self) -> datetime.tzinfo:
        tz_name = self._profile.timezone_name
        try:
            return ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            fallback = _FIXED_TZ_FALLBACKS.get(tz_name)
            if fallback is not None:
                return fallback
            raise CalendarError(
                f"Unable to resolve timezone '{tz_name}' for country '{self.country}'."
            )

    @staticmethod
    def _resolve_is_non_working_day(
        index: YearEventIndex,
        month: int,
        day: int,
        is_weekend: bool,
        *,
        include_weekends: bool = True,
        include_estimated: bool = False,
    ) -> bool:
        override = index.for_workday_override(month, day)
        if override is not None:
            return override.is_non_working_day
        if include_weekends and is_weekend:
            return True
        return index.is_non_working_holiday(
            month, day, include_estimated=include_estimated
        )

    # ------------------------------------------------------------------
    # Date conversion & calendar math API
    # ------------------------------------------------------------------

    def today(self) -> CalendarDate:
        """Return today's date in the country's configured timezone and primary calendar."""
        now = (
            self._clock()
            if self._clock is not None
            else datetime.datetime.now(datetime.timezone.utc)
        )
        if now.tzinfo is None:
            now = now.replace(tzinfo=datetime.timezone.utc)
        local_dt = now.astimezone(self._resolve_tzinfo())
        return self.calendar_system.from_gregorian(local_dt.date())

    def to_gregorian(self, year: int, month: int, day: int) -> datetime.date:
        """Convert a date in the country's primary calendar to Gregorian datetime.date."""
        return self.calendar_system.to_gregorian(year, month, day)

    def from_gregorian(self, greg_date: datetime.date) -> CalendarDate:
        """Convert a Gregorian datetime.date into the country's primary calendar."""
        return self.calendar_system.from_gregorian(greg_date)

    def convert_date(
        self,
        year: int,
        month: int,
        day: int,
        target_calendar: str | BaseCalendarSystem,
    ) -> CalendarDate:
        """Convert (year, month, day) from active calendar to `target_calendar`."""
        jdn = self.calendar_system.to_jdn(year, month, day)
        if isinstance(target_calendar, BaseCalendarSystem):
            return target_calendar.from_jdn(jdn)
        key = str(target_calendar).strip().lower()
        mapping: dict[str, BaseCalendarSystem] = {
            "gregorian": GregorianCalendar(),
            "iranian_solar_hijri": IranianSolarHijriCalendar(),
            "afghan_solar_hijri": AfghanSolarHijriCalendar(mode=self._afghan_mode),
            "islamic_lunar": self._lunar_calendar,
        }
        sys_obj = mapping.get(key)
        if sys_obj is None:
            raise InvalidCalendarDateError(
                f"Unknown target calendar system '{target_calendar}'."
            )
        return sys_obj.from_jdn(jdn)

    def is_valid_date(self, year: int, month: int, day: int) -> bool:
        """Return True if (year, month, day) is valid in the country's calendar."""
        return self.calendar_system.is_valid_date(year, month, day)

    def is_leap_year(self, year: int) -> bool:
        """Return True if `year` is a leap year in the country's calendar."""
        return self.calendar_system.is_leap_year(year)

    def _build_weekday_info(self, weekday: int, locale: str) -> WeekDayInfo:
        return WeekDayInfo(
            weekday=weekday,
            name=get_weekday_name(weekday, locale, short=False),
            short_name=get_weekday_name(weekday, locale, short=True),
            is_weekend=weekday in self._profile.weekend_weekdays,
        )

    def get_weekday(
        self, year: int, month: int, day: int, *, locale: str | None = None
    ) -> WeekDayInfo:
        """Return weekday metadata including weekend status for the country."""
        loc = self._resolve_locale(locale)
        wd = self.calendar_system.weekday(year, month, day)
        return self._build_weekday_info(wd, loc)

    def get_month_info(
        self, year: int, month: int, *, locale: str | None = None
    ) -> MonthInfo:
        """Return metadata for a calendar month."""
        loc = self._resolve_locale(locale)
        self.calendar_system.validate_date(year, month, 1)
        start, end = self.calendar_system.month_boundaries(year, month)
        return MonthInfo(
            year=year,
            month=month,
            name=get_month_name(self.calendar_system.name, month, loc),
            days_count=self.calendar_system.days_in_month(year, month),
            calendar_system=self.calendar_system.name,
            start_gregorian=start.gregorian_date,
            end_gregorian=end.gregorian_date,
        )

    def get_year_info(self, year: int) -> YearInfo:
        """Return metadata and accuracy notes for a calendar year."""
        self.calendar_system.validate_year_range(year)
        start, end = self.calendar_system.year_boundaries(year)
        return YearInfo(
            year=year,
            calendar_system=self.calendar_system.name,
            is_leap=self.calendar_system.is_leap_year(year),
            days_count=self.calendar_system.days_in_year(year),
            start_gregorian=start.gregorian_date,
            end_gregorian=end.gregorian_date,
            accuracy_note=self.calendar_system.accuracy_note(year),
        )

    def format_date(
        self,
        year: int,
        month: int,
        day: int,
        *,
        pattern: str = "YYYY/MM/DD",
        locale: str | None = None,
        localize_digits: bool | None = None,
    ) -> str:
        """Format a calendar date with locale-aware month names and digit conventions."""
        self.calendar_system.validate_date(year, month, day)
        loc = self._resolve_locale(locale)
        return format_localized_date(
            year,
            month,
            day,
            calendar_system=self.calendar_system.name,
            locale=loc,
            pattern=pattern,
            localize_digits=localize_digits,
        )

    # ------------------------------------------------------------------
    # Event & Holiday Query API
    # ------------------------------------------------------------------

    def get_day_summary(
        self,
        year: int,
        month: int,
        day: int,
        *,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> DaySummary:
        """Return a complete summary for a single date (events, weekday, holidays)."""
        self.calendar_system.validate_date(year, month, day)
        loc = self._resolve_locale(locale)
        greg = self.calendar_system.to_gregorian(year, month, day)
        cal_date = CalendarDate(year, month, day, self.calendar_system.name, greg)
        index = self._get_year_index(year, loc)
        events = index.for_day(month, day)
        wd_info = self._build_weekday_info(greg.weekday(), loc)
        is_hol = index.is_holiday(month, day, include_estimated=include_estimated)
        workday_ov: WorkdayOverride | None = index.for_workday_override(month, day)
        is_nwd = self._resolve_is_non_working_day(
            index,
            month,
            day,
            wd_info.is_weekend,
            include_weekends=True,
            include_estimated=include_estimated,
        )
        secondary = (
            self.secondary_calendar_system.from_gregorian(greg)
            if self.secondary_calendar_system is not None
            else None
        )
        formatted = format_localized_date(
            year, month, day, calendar_system=self.calendar_system.name, locale=loc
        )
        return DaySummary(
            date=cal_date,
            weekday=wd_info,
            is_holiday=is_hol,
            is_non_working_day=is_nwd,
            events=events,
            formatted_date=formatted,
            secondary_date=secondary,
            workday_override=workday_ov,
        )

    def get_events(
        self,
        year: int,
        month: int | None = None,
        day: int | None = None,
        *,
        category: EventCategory | str | None = None,
        holidays_only: bool = False,
        non_working_only: bool = False,
        status: EventStatus | str | None = None,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> tuple[EventOccurrence, ...]:
        """Query events for a year, month, or specific date with optional filters."""
        if day is not None and month is None:
            raise InvalidEventQueryError("'day' filter requires 'month' to be specified.")
        if month is not None:
            if day is not None:
                self.calendar_system.validate_date(year, month, day)
            else:
                self.calendar_system.validate_date(year, month, 1)

        loc = self._resolve_locale(locale)
        cat_filter = _coerce_category(category)
        status_filter = _coerce_status(status)

        index = self._get_year_index(year, loc)
        if month is not None and day is not None:
            candidates = index.for_day(month, day)
        elif month is not None:
            candidates = index.for_month(month)
        else:
            candidates = index.all_events

        if cat_filter is None and not holidays_only and not non_working_only and status_filter is None:
            return candidates

        enforce_confirmed = (holidays_only or non_working_only) and not include_estimated and status_filter is None
        return tuple(
            occ
            for occ in candidates
            if (cat_filter is None or occ.category == cat_filter)
            and (not holidays_only or occ.is_public_holiday)
            and (not non_working_only or occ.is_non_working_day)
            and (not enforce_confirmed or occ.is_confirmed)
            and (status_filter is None or occ.status == status_filter)
        )

    def get_year_events(
        self, year: int, *, locale: str | None = None
    ) -> tuple[EventOccurrence, ...]:
        """Return all resolved event occurrences for `year`."""
        return self.get_events(year, locale=locale)

    def get_holidays(
        self,
        year: int,
        month: int | None = None,
        *,
        non_working_only: bool = False,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> tuple[EventOccurrence, ...]:
        """Return confirmed public holidays (or include estimates when `include_estimated=True`)."""
        return self.get_events(
            year,
            month,
            holidays_only=True,
            non_working_only=non_working_only,
            locale=locale,
            include_estimated=include_estimated,
        )

    def get_events_by_category(
        self,
        year: int,
        category: EventCategory | str,
        *,
        month: int | None = None,
        locale: str | None = None,
    ) -> tuple[EventOccurrence, ...]:
        """Return events matching a controlled category."""
        return self.get_events(year, month, category=category, locale=locale)

    def is_holiday(
        self,
        year: int,
        month: int,
        day: int,
        *,
        include_estimated: bool = False,
    ) -> bool:
        """Return True if (year, month, day) has a confirmed public holiday (or estimated if requested)."""
        self.calendar_system.validate_date(year, month, day)
        index = self._get_year_index(year, self._locale)
        return index.is_holiday(month, day, include_estimated=include_estimated)

    def is_non_working_day(
        self,
        year: int,
        month: int,
        day: int,
        *,
        include_weekends: bool = True,
        include_estimated: bool = False,
    ) -> bool:
        """Return True if (year, month, day) is a non-working day (weekend, confirmed holiday, or transfer)."""
        self.calendar_system.validate_date(year, month, day)
        wd = self.calendar_system.weekday(year, month, day)
        is_weekend = wd in self._profile.weekend_weekdays
        index = self._get_year_index(year, self._locale)
        return self._resolve_is_non_working_day(
            index,
            month,
            day,
            is_weekend,
            include_weekends=include_weekends,
            include_estimated=include_estimated,
        )

    def get_month(
        self,
        year: int,
        month: int,
        *,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> MonthView:
        """Return full MonthView with MonthInfo, daily DaySummaries, and month events."""
        loc = self._resolve_locale(locale)
        info = self.get_month_info(year, month, locale=loc)
        days = tuple(
            self.get_day_summary(
                year, month, d, locale=loc, include_estimated=include_estimated
            )
            for d in range(1, info.days_count + 1)
        )
        index = self._get_year_index(year, loc)
        return MonthView(info=info, days=days, events=index.for_month(month))

    def get_month_grid(
        self,
        year: int,
        month: int,
        *,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> CalendarMonthGrid:
        """Return a country-week-aligned 2D calendar grid of DaySummary | None."""
        loc = self._resolve_locale(locale)
        month_view = self.get_month(
            year, month, locale=loc, include_estimated=include_estimated
        )
        week_start = self._profile.week_start_weekday
        ordered_weekdays = tuple((week_start + i) % 7 for i in range(7))
        headers = tuple(self._build_weekday_info(wd, loc) for wd in ordered_weekdays)

        first_wd = month_view.days[0].weekday.weekday
        leading_blanks = (first_wd - week_start) % 7
        cells: list[DaySummary | None] = [None] * leading_blanks
        cells.extend(month_view.days)
        while len(cells) % 7 != 0:
            cells.append(None)

        weeks = tuple(tuple(cells[i : i + 7]) for i in range(0, len(cells), 7))
        return CalendarMonthGrid(info=month_view.info, weekday_headers=headers, weeks=weeks)

    def get_week(
        self,
        year: int,
        month: int,
        day: int,
        *,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> tuple[DaySummary, ...]:
        """Return the 7 DaySummary objects of the week containing (year, month, day)."""
        loc = self._resolve_locale(locale)
        jdn = self.calendar_system.to_jdn(year, month, day)
        wd = self.calendar_system.weekday(year, month, day)
        offset_from_start = (wd - self._profile.week_start_weekday) % 7
        week_start_jdn = jdn - offset_from_start
        summaries: list[DaySummary] = []
        for i in range(7):
            cal_date = self.calendar_system.from_jdn(week_start_jdn + i)
            summaries.append(
                self.get_day_summary(
                    cal_date.year,
                    cal_date.month,
                    cal_date.day,
                    locale=loc,
                    include_estimated=include_estimated,
                )
            )
        return tuple(summaries)

    def count_workdays(
        self,
        start_date: DateLike,
        end_date: DateLike,
        *,
        include_estimated: bool = False,
    ) -> int:
        """Count working days in inclusive [start_date, end_date], excluding weekends and confirmed non-working holidays."""
        start_cd = self._coerce_local_date(start_date)
        end_cd = self._coerce_local_date(end_date)
        start_jdn = self.calendar_system.to_jdn(start_cd.year, start_cd.month, start_cd.day)
        end_jdn = self.calendar_system.to_jdn(end_cd.year, end_cd.month, end_cd.day)
        if end_jdn < start_jdn:
            raise InvalidEventQueryError(
                f"end_date ({end_cd}) cannot precede start_date ({start_cd})."
            )

        workdays = 0
        weekends = self._profile.weekend_weekdays
        # Cache YearEventIndex per year for O(1) holiday and working-day transfer lookup
        year_index_cache: dict[int, YearEventIndex] = {}

        for jdn in range(start_jdn, end_jdn + 1):
            # Weekday from JDN directly: jdn % 7 matches Gregorian Mon=0..Sun=6
            wd = jdn % 7
            cd = self.calendar_system.from_jdn(jdn)
            yr_idx = year_index_cache.get(cd.year)
            if yr_idx is None:
                yr_idx = self._get_year_index(cd.year, self._locale)
                year_index_cache[cd.year] = yr_idx
            if self._resolve_is_non_working_day(
                yr_idx,
                cd.month,
                cd.day,
                wd in weekends,
                include_weekends=True,
                include_estimated=include_estimated,
            ):
                continue
            workdays += 1
        return workdays

    def get_upcoming_events(
        self,
        from_date: DateLike | None = None,
        *,
        days: int = 30,
        holidays_only: bool = False,
        category: EventCategory | str | None = None,
        locale: str | None = None,
        include_estimated: bool = False,
    ) -> tuple[EventOccurrence, ...]:
        """Return sorted upcoming events within `days` days from `from_date` (inclusive)."""
        if not isinstance(days, int) or isinstance(days, bool) or days < 0:
            raise InvalidEventQueryError(f"'days' must be a non-negative integer, got {days!r}.")
        loc = self._resolve_locale(locale)
        cat_filter = _coerce_category(category)
        start_cd = self.today() if from_date is None else self._coerce_local_date(from_date)
        start_jdn = self.calendar_system.to_jdn(start_cd.year, start_cd.month, start_cd.day)
        end_jdn = start_jdn + days

        end_cd = self.calendar_system.from_jdn(end_jdn)
        results: list[EventOccurrence] = []

        for yr in range(start_cd.year, end_cd.year + 1):
            index = self._get_year_index(yr, loc)
            for occ in index.all_events:
                occ_jdn = self.calendar_system.to_jdn(
                    occ.date.year, occ.date.month, occ.date.day
                )
                if not (start_jdn <= occ_jdn <= end_jdn):
                    continue
                if holidays_only and (not occ.is_public_holiday or (not include_estimated and not occ.is_confirmed)):
                    continue
                if cat_filter is not None and occ.category != cat_filter:
                    continue
                results.append(occ)

        return tuple(results)

    def validate_datasets(self, *, raise_on_error: bool = False) -> DatasetValidationReport:
        """Validate datasets via repository when supported."""
        if isinstance(self._repository, JsonEventRepository):
            return self._repository.validate_country_dataset(
                self.country, raise_on_error=raise_on_error
            )
        events = self._repository.load_events(self.country)
        overrides = self._repository.load_overrides(self.country)
        return DatasetValidationReport(
            is_valid=True,
            schema_version="custom",
            issues=(),
            checked_countries=(self.country,),
            event_count=len(events),
            override_count=len(overrides),
            details={"repository_type": type(self._repository).__name__},
        )

    def __repr__(self) -> str:
        return (
            f"CalendarEngine(country={self.country!r}, locale={self.locale!r}, "
            f"calendar_system={self.calendar_system.name!r})"
        )
