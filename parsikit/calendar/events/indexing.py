"""
parsikit.calendar.events.indexing
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Per-year O(1) indexed event lookup structure backed by ParsiKit's thread-safe
bounded LRU cache.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import itertools
import threading
import weakref

from parsikit.cache import _MISSING, CacheInfo, ThreadSafeLRUCache
from parsikit.calendar.events.resolver import resolve_year_occurrences
from parsikit.calendar.models import EventOccurrence, WorkdayOverride
from parsikit.calendar.protocols import EventRepositoryProtocol
from parsikit.calendar.systems.base import BaseCalendarSystem
from parsikit.calendar.systems.lunar import LunarMethod
from parsikit.config import config

_YEAR_INDEX_CACHE = ThreadSafeLRUCache(maxsize=256)
_REPO_TOKEN_LOCK = threading.Lock()
_REPO_TOKEN_COUNTER = itertools.count(1)
_REPO_TOKENS: weakref.WeakKeyDictionary[object, int] = weakref.WeakKeyDictionary()


def _repository_cache_token(repository: object) -> object:
    """Return a GC-safe cache identity token for a repository instance."""
    try:
        with _REPO_TOKEN_LOCK:
            token = _REPO_TOKENS.get(repository)
            if token is None:
                token = next(_REPO_TOKEN_COUNTER)
                _REPO_TOKENS[repository] = token
            return token
    except TypeError:
        return (id(repository), type(repository).__qualname__)


@dataclass(frozen=True)
class YearEventIndex:
    """Indexed events for a single (country, calendar_system, year, locale)."""

    country: str
    year: int
    calendar_system: str
    locale: str
    all_events: tuple[EventOccurrence, ...]
    by_month_day: dict[tuple[int, int], tuple[EventOccurrence, ...]]
    by_month: dict[int, tuple[EventOccurrence, ...]]
    holiday_dates: frozenset[tuple[int, int]]
    non_working_dates: frozenset[tuple[int, int]]
    workday_overrides: dict[tuple[int, int], WorkdayOverride] = field(default_factory=dict)
    estimated_holiday_dates: frozenset[tuple[int, int]] = field(default_factory=frozenset)
    estimated_non_working_dates: frozenset[tuple[int, int]] = field(default_factory=frozenset)

    def for_day(self, month: int, day: int) -> tuple[EventOccurrence, ...]:
        """O(1) lookup for events occurring on (month, day)."""
        return self.by_month_day.get((month, day), ())

    def for_month(self, month: int) -> tuple[EventOccurrence, ...]:
        """O(1) lookup for pre-sorted events occurring in `month`."""
        return self.by_month.get(month, ())

    def is_holiday(
        self, month: int, day: int, *, include_estimated: bool = False
    ) -> bool:
        """O(1) holiday membership test (confirmed only unless `include_estimated=True`)."""
        md = (month, day)
        if md in self.holiday_dates:
            return True
        return include_estimated and (md in self.estimated_holiday_dates)

    def is_non_working_holiday(
        self, month: int, day: int, *, include_estimated: bool = False
    ) -> bool:
        """O(1) non-working holiday membership test (confirmed only unless `include_estimated=True`)."""
        md = (month, day)
        if md in self.non_working_dates:
            return True
        return include_estimated and (md in self.estimated_non_working_dates)

    def for_workday_override(self, month: int, day: int) -> WorkdayOverride | None:
        """O(1) lookup for an explicit annual working-day or transferred rest-day override."""
        return self.workday_overrides.get((month, day))


def build_year_event_index(
    *,
    country: str,
    year: int,
    calendar_system: BaseCalendarSystem,
    repository: EventRepositoryProtocol,
    locale: str,
    lunar_method: LunarMethod = "tabular_civil",
    cache_variant: str = "default",
) -> YearEventIndex:
    """Build or retrieve a thread-safely cached YearEventIndex for a country and year."""
    cache_key = (
        country,
        calendar_system.name,
        cache_variant,
        year,
        locale,
        lunar_method,
        _repository_cache_token(repository),
    )

    if config.enable_cache:
        cached = _YEAR_INDEX_CACHE.get(cache_key, default=_MISSING)
        if cached is not _MISSING:
            return cached

    events = repository.load_events(country)
    overrides = repository.load_overrides(country)
    load_workdays = getattr(repository, "load_workday_overrides", None)
    all_workday_overrides: tuple[WorkdayOverride, ...] = (
        load_workdays(country) if callable(load_workdays) else ()
    )
    year_workdays: dict[tuple[int, int], WorkdayOverride] = {
        (wo.month, wo.day): wo
        for wo in all_workday_overrides
        if wo.year == year and calendar_system.is_valid_date(year, wo.month, wo.day)
    }

    resolved = resolve_year_occurrences(
        country=country,
        target_year=year,
        target_calendar=calendar_system,
        events=events,
        overrides=overrides,
        locale=locale,
        lunar_method=lunar_method,
    )

    by_md_raw: dict[tuple[int, int], list[EventOccurrence]] = defaultdict(list)
    by_m_raw: dict[int, list[EventOccurrence]] = defaultdict(list)
    confirmed_holidays: set[tuple[int, int]] = set()
    confirmed_non_working: set[tuple[int, int]] = set()
    est_holidays: set[tuple[int, int]] = set()
    est_non_working: set[tuple[int, int]] = set()

    for occ in resolved:
        md = (occ.date.month, occ.date.day)
        by_md_raw[md].append(occ)
        by_m_raw[occ.date.month].append(occ)
        if occ.is_confirmed:
            if occ.is_public_holiday:
                confirmed_holidays.add(md)
            if occ.is_non_working_day:
                confirmed_non_working.add(md)
        else:
            if occ.is_public_holiday:
                est_holidays.add(md)
            if occ.is_non_working_day:
                est_non_working.add(md)

    index = YearEventIndex(
        country=country,
        year=year,
        calendar_system=calendar_system.name,
        locale=locale,
        all_events=resolved,
        by_month_day={k: tuple(v) for k, v in by_md_raw.items()},
        by_month={k: tuple(v) for k, v in by_m_raw.items()},
        holiday_dates=frozenset(confirmed_holidays),
        non_working_dates=frozenset(confirmed_non_working),
        workday_overrides=year_workdays,
        estimated_holiday_dates=frozenset(est_holidays),
        estimated_non_working_dates=frozenset(est_non_working),
    )

    if config.enable_cache:
        _YEAR_INDEX_CACHE.set(cache_key, index)
    return index


def clear_event_index_cache() -> None:
    """Clear all cached per-year event indexes."""
    _YEAR_INDEX_CACHE.clear()


def get_event_index_cache_info() -> CacheInfo:
    """Return hit/miss/capacity telemetry for the per-year event index cache."""
    return CacheInfo(
        hits=_YEAR_INDEX_CACHE.hits,
        misses=_YEAR_INDEX_CACHE.misses,
        maxsize=_YEAR_INDEX_CACHE.maxsize,
        currsize=len(_YEAR_INDEX_CACHE),
    )
