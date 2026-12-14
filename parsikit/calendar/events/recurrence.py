"""
parsikit.calendar.events.recurrence
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Deterministic, cross-calendar, Nth-weekday, range, one-time, and estimated lunar
event occurrence generation.
"""

from __future__ import annotations

from dataclasses import dataclass

from parsikit.calendar.models import CalendarDate, CalendarEvent, DateRule, EventStatus, RuleType
from parsikit.calendar.systems.afghan_solar_hijri import AfghanSolarHijriCalendar
from parsikit.calendar.systems.base import BaseCalendarSystem
from parsikit.calendar.systems.gregorian import GregorianCalendar
from parsikit.calendar.systems.iranian_solar_hijri import IranianSolarHijriCalendar
from parsikit.calendar.systems.lunar import IslamicLunarCalendar, LunarMethod

_GREGORIAN_SYS = GregorianCalendar()
_IRANIAN_SYS = IranianSolarHijriCalendar()
_AFGHAN_SYS = AfghanSolarHijriCalendar()


@dataclass(frozen=True, slots=True)
class GeneratedCycleDay:
    """Intermediate unlocalized day within an event cycle before override resolution."""

    cycle_id: int
    cycle_start_jdn: int
    date: CalendarDate
    day_index: int
    total_days: int
    status: EventStatus
    resolution_source: str


def _get_rule_calendar(
    rule: DateRule,
    target_calendar: BaseCalendarSystem,
    lunar_method: LunarMethod,
) -> BaseCalendarSystem:
    if rule.calendar_system == target_calendar.name:
        return target_calendar
    if rule.calendar_system == "gregorian":
        return _GREGORIAN_SYS
    if rule.calendar_system == "iranian_solar_hijri":
        return _IRANIAN_SYS
    if rule.calendar_system == "afghan_solar_hijri":
        return _AFGHAN_SYS
    if rule.calendar_system == "islamic_lunar":
        method: LunarMethod = (
            rule.lunar_method  # type: ignore[assignment]
            if rule.lunar_method in ("tabular_civil", "tabular_kuwaiti")
            else lunar_method
        )
        return IslamicLunarCalendar(method=method)
    return target_calendar


def _nth_weekday_in_month(
    cal: BaseCalendarSystem,
    year: int,
    month: int,
    weekday: int,
    nth: int,
) -> int | None:
    if year < cal.min_year or year > cal.max_year:
        return None
    days_in_m = cal.days_in_month(year, month)
    if nth == -1:
        last_jdn = cal.to_jdn(year, month, days_in_m)
        last_wd = cal.weekday(year, month, days_in_m)
        delta = (last_wd - weekday) % 7
        return last_jdn - delta
    first_jdn = cal.to_jdn(year, month, 1)
    first_wd = cal.weekday(year, month, 1)
    offset = (weekday - first_wd) % 7 + (nth - 1) * 7
    if offset >= days_in_m:
        return None
    return first_jdn + offset


def _expand_cycle(
    *,
    cycle_id: int,
    start_jdn: int,
    total_days: int,
    target_start_jdn: int,
    target_end_jdn: int,
    target_calendar: BaseCalendarSystem,
    status: EventStatus,
    resolution_source: str,
) -> list[GeneratedCycleDay]:
    out: list[GeneratedCycleDay] = []
    if start_jdn + total_days - 1 < target_start_jdn or start_jdn > target_end_jdn:
        return out
    for idx in range(total_days):
        jdn = start_jdn + idx
        if target_start_jdn <= jdn <= target_end_jdn:
            out.append(
                GeneratedCycleDay(
                    cycle_id=cycle_id,
                    cycle_start_jdn=start_jdn,
                    date=target_calendar.from_jdn(jdn),
                    day_index=idx + 1,
                    total_days=total_days,
                    status=status,
                    resolution_source=resolution_source,
                )
            )
    return out


def _base_status_and_source(event: CalendarEvent, rule_cal: BaseCalendarSystem) -> tuple[EventStatus, str]:
    if event.date_rule.rule_type == RuleType.LUNAR_ESTIMATED or rule_cal.name == "islamic_lunar":
        # Pure lunar mathematics must NEVER be labeled as official.
        return EventStatus.ESTIMATED, "provisional_estimate"
    if rule_cal.name in ("iranian_solar_hijri", "afghan_solar_hijri"):
        res_src = "astronomical_rule"
    else:
        res_src = "deterministic_rule"
    return event.status, res_src


def generate_event_occurrences_for_year(
    event: CalendarEvent,
    target_year: int,
    target_calendar: BaseCalendarSystem,
    *,
    lunar_method: LunarMethod = "tabular_civil",
) -> list[GeneratedCycleDay]:
    """Generate base (pre-override) occurrences of `event` falling inside `target_year`.

    Note: `event.effective_from` denotes the first calendar year in which the
    recurring event is legally active and generated (not necessarily its legal
    enactment year when enacted after that year's recurring date).
    """
    if event.effective_from is not None and target_year < event.effective_from:
        return []
    if event.effective_to is not None and target_year > event.effective_to:
        return []

    rule = event.date_rule
    rule_cal = _get_rule_calendar(rule, target_calendar, lunar_method)
    year_start_date, year_end_date = target_calendar.year_boundaries(target_year)
    target_start_jdn = target_calendar.to_jdn(
        year_start_date.year, year_start_date.month, year_start_date.day
    )
    target_end_jdn = target_calendar.to_jdn(
        year_end_date.year, year_end_date.month, year_end_date.day
    )

    status, res_source = _base_status_and_source(event, rule_cal)

    # Determine candidate years in rule_cal overlapping [target_start_jdn, target_end_jdn]
    if rule.rule_type == RuleType.ONE_TIME:
        if rule.year is None:
            return []
        candidate_years = [rule.year]
    elif rule_cal.name == target_calendar.name:
        candidate_years = [y for y in (target_year - 1, target_year) if rule_cal.min_year <= y <= rule_cal.max_year]
    else:
        src_start = rule_cal.from_jdn(target_start_jdn).year
        src_end = rule_cal.from_jdn(target_end_jdn).year
        candidate_years = [
            y
            for y in range(src_start - 1, src_end + 2)
            if rule_cal.min_year <= y <= rule_cal.max_year
        ]

    generated: list[GeneratedCycleDay] = []
    cycle_seq = 0

    for src_year in candidate_years:
        start_jdn: int | None = None
        total_days = rule.duration_days

        if rule.rule_type in (
            RuleType.FIXED_DATE,
            RuleType.GREGORIAN_FIXED,
            RuleType.SOLAR_HIJRI_FIXED,
            RuleType.ONE_TIME,
            RuleType.CROSS_CALENDAR,
        ):
            assert rule.month is not None and rule.day is not None
            if rule_cal.is_valid_date(src_year, rule.month, rule.day):
                start_jdn = rule_cal.to_jdn(src_year, rule.month, rule.day)
                if rule.end_month is not None and rule.end_day is not None and rule_cal.is_valid_date(src_year, rule.end_month, rule.end_day):
                    end_jdn = rule_cal.to_jdn(src_year, rule.end_month, rule.end_day)
                    if end_jdn >= start_jdn:
                        total_days = max(total_days, end_jdn - start_jdn + 1)

        elif rule.rule_type == RuleType.DATE_RANGE:
            assert rule.month is not None and rule.day is not None
            if rule_cal.is_valid_date(src_year, rule.month, rule.day):
                start_jdn = rule_cal.to_jdn(src_year, rule.month, rule.day)
                if rule.end_month is not None and rule.end_day is not None:
                    end_year = src_year if rule.end_month >= rule.month else src_year + 1
                    if end_year <= rule_cal.max_year and rule_cal.is_valid_date(end_year, rule.end_month, rule.end_day):
                        end_jdn = rule_cal.to_jdn(end_year, rule.end_month, rule.end_day)
                        total_days = max(1, end_jdn - start_jdn + 1)

        elif rule.rule_type == RuleType.NTH_WEEKDAY:
            assert rule.month is not None and rule.weekday is not None and rule.nth is not None
            start_jdn = _nth_weekday_in_month(rule_cal, src_year, rule.month, rule.weekday, rule.nth)

        elif rule.rule_type == RuleType.LUNAR_ESTIMATED:
            assert rule.month is not None and rule.day is not None
            # Clamp day 30 to 29 if a tabular lunar month only has 29 days (e.g., 30 Safar)
            max_m_day = rule_cal.days_in_month(src_year, rule.month)
            eff_day = min(rule.day, max_m_day)
            start_jdn = rule_cal.to_jdn(src_year, rule.month, eff_day)

        if start_jdn is not None:
            cycle_days = _expand_cycle(
                cycle_id=cycle_seq,
                start_jdn=start_jdn,
                total_days=total_days,
                target_start_jdn=target_start_jdn,
                target_end_jdn=target_end_jdn,
                target_calendar=target_calendar,
                status=status,
                resolution_source=res_source,
            )
            if cycle_days:
                generated.extend(cycle_days)
                cycle_seq += 1

    return generated
