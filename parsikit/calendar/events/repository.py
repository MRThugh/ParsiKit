"""
parsikit.calendar.events.repository
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Lazy JSON dataset loader and strict schema/integrity validator for country events
and yearly official overrides.
"""

from __future__ import annotations

import datetime
import json
import threading
from importlib import resources
from typing import Any

from parsikit.calendar.exceptions import DatasetValidationError, InvalidCountryError
from parsikit.calendar.models import (
    CalendarEvent,
    DatasetValidationIssue,
    DatasetValidationReport,
    DateRule,
    EventCategory,
    EventOverride,
    EventStatus,
    RuleType,
    WorkdayOverride,
)
from parsikit.calendar.systems.afghan_solar_hijri import AfghanSolarHijriCalendar
from parsikit.calendar.systems.gregorian import GregorianCalendar
from parsikit.calendar.systems.iranian_solar_hijri import IranianSolarHijriCalendar
from parsikit.calendar.systems.lunar import IslamicLunarCalendar

_COUNTRY_DATASET_DIRS: dict[str, str] = {
    "IR": "iran",
    "AF": "afghanistan",
    "TJ": "tajikistan",
}

_COUNTRY_CALENDAR_SYSTEMS: dict[str, str] = {
    "IR": "iranian_solar_hijri",
    "AF": "afghan_solar_hijri",
    "TJ": "gregorian",
}

_VALID_OVERRIDE_SCOPES = frozenset({"yearly", "country"})
_VALID_LUNAR_METHODS = frozenset({"tabular_civil", "tabular_kuwaiti"})

_VALIDATOR_CALENDARS = {
    "gregorian": GregorianCalendar(),
    "iranian_solar_hijri": IranianSolarHijriCalendar(),
    "afghan_solar_hijri": AfghanSolarHijriCalendar(),
    "islamic_lunar": IslamicLunarCalendar(),
}


def _is_valid_date_for_system(cal_sys: str, year: int, month: int, day: int) -> bool:
    cal = _VALIDATOR_CALENDARS.get(cal_sys)
    if cal is None:
        return False
    return cal.is_valid_date(year, month, day)

_SCHEMA_LOCK = threading.RLock()
_CACHED_SCHEMA: dict[str, Any] | None = None


def load_dataset_schema() -> dict[str, Any]:
    """Lazily load and cache the dataset schema JSON."""
    global _CACHED_SCHEMA
    with _SCHEMA_LOCK:
        if _CACHED_SCHEMA is not None:
            return _CACHED_SCHEMA
        pkg = resources.files("parsikit.calendar.datasets")
        raw = pkg.joinpath("schema.json").read_text(encoding="utf-8")
        _CACHED_SCHEMA = json.loads(raw)
        return _CACHED_SCHEMA


def _max_days_for_month(calendar_system: str, month: int) -> int:
    if calendar_system in ("iranian_solar_hijri", "afghan_solar_hijri"):
        return 31 if month <= 6 else 30
    if calendar_system == "islamic_lunar":
        return 30
    # gregorian
    if month == 2:
        return 29
    if month in (4, 6, 9, 11):
        return 30
    return 31


def _validate_localized_map(
    value: Any,
    *,
    field_name: str,
    required: bool,
    country: str,
    dataset_type: str,
    item_id: str,
    issues: list[DatasetValidationIssue],
) -> dict[str, str]:
    if value is None:
        if required:
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type=dataset_type,
                    event_id=item_id,
                    message=f"Missing required field '{field_name}'.",
                )
            )
        return {}
    if not isinstance(value, dict) or (required and len(value) == 0):
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type=dataset_type,
                event_id=item_id,
                message=f"Field '{field_name}' must be a non-empty localization object.",
            )
        )
        return {}
    out: dict[str, str] = {}
    for k, v in value.items():
        if not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip():
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type=dataset_type,
                    event_id=item_id,
                    message=f"Malformed entry in '{field_name}': {k!r} -> {v!r}.",
                )
            )
        else:
            out[k] = v
    return out


def _validate_date_rule(
    raw_rule: Any,
    schema: dict[str, Any],
    *,
    country: str,
    item_id: str,
    issues: list[DatasetValidationIssue],
) -> DateRule | None:
    if not isinstance(raw_rule, dict):
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type="events",
                event_id=item_id,
                message="'date_rule' must be a JSON object.",
            )
        )
        return None

    valid_rule_types = set(schema.get("valid_rule_types", []))
    valid_cals = set(schema.get("valid_calendar_systems", []))

    rule_type_str = raw_rule.get("rule_type")
    cal_sys = raw_rule.get("calendar_system")
    if rule_type_str not in valid_rule_types:
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type="events",
                event_id=item_id,
                message=f"Invalid rule_type '{rule_type_str}'.",
            )
        )
        return None
    if cal_sys not in valid_cals:
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type="events",
                event_id=item_id,
                message=f"Invalid date_rule.calendar_system '{cal_sys}'.",
            )
        )
        return None

    rule_type = RuleType(rule_type_str)
    month = raw_rule.get("month")
    day = raw_rule.get("day")
    year = raw_rule.get("year")
    end_month = raw_rule.get("end_month")
    end_day = raw_rule.get("end_day")
    duration_days = raw_rule.get("duration_days", 1)
    weekday = raw_rule.get("weekday")
    nth = raw_rule.get("nth")
    lunar_method = raw_rule.get("lunar_method", "tabular_civil")
    notes = raw_rule.get("notes", "")

    if not isinstance(duration_days, int) or isinstance(duration_days, bool) or duration_days < 1:
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type="events",
                event_id=item_id,
                message=f"Invalid duration_days '{duration_days}'; must be >= 1.",
            )
        )
        return None

    if month is not None:
        if not isinstance(month, int) or isinstance(month, bool) or not (1 <= month <= 12):
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid month '{month}' in date_rule.",
                )
            )
            return None

    if day is not None:
        max_d = _max_days_for_month(cal_sys, month) if month is not None else 31
        if not isinstance(day, int) or isinstance(day, bool) or not (1 <= day <= max_d):
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid day '{day}' for month {month} in '{cal_sys}'.",
                )
            )
            return None

    if rule_type == RuleType.NTH_WEEKDAY:
        if month is None:
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message="nth_weekday rule requires 'month'.",
                )
            )
            return None
        if not isinstance(weekday, int) or isinstance(weekday, bool) or not (0 <= weekday <= 6):
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid weekday '{weekday}' for nth_weekday (must be 0..6).",
                )
            )
            return None
        if not isinstance(nth, int) or isinstance(nth, bool) or not (nth == -1 or 1 <= nth <= 5):
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid nth '{nth}' for nth_weekday (must be 1..5 or -1).",
                )
            )
            return None
    else:
        if month is None or day is None:
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Rule '{rule_type.value}' requires 'month' and 'day'.",
                )
            )
            return None

    if rule_type == RuleType.ONE_TIME:
        if not isinstance(year, int) or isinstance(year, bool):
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message="one_time rule requires integer 'year'.",
                )
            )
            return None
        if not _is_valid_date_for_system(cal_sys, year, month, day):
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"one_time date {year:04d}-{month:02d}-{day:02d} is invalid in '{cal_sys}'.",
                )
            )
            return None

    if rule_type == RuleType.DATE_RANGE:
        if end_month is not None:
            if not isinstance(end_month, int) or isinstance(end_month, bool) or not (1 <= end_month <= 12):
                issues.append(
                    DatasetValidationIssue(
                        country=country,
                        dataset_type="events",
                        event_id=item_id,
                        message=f"Invalid end_month '{end_month}' in date_range.",
                    )
                )
                return None
        if end_day is not None:
            em = end_month if end_month is not None else month
            max_ed = _max_days_for_month(cal_sys, em) if em is not None else 31
            if not isinstance(end_day, int) or isinstance(end_day, bool) or not (1 <= end_day <= max_ed):
                issues.append(
                    DatasetValidationIssue(
                        country=country,
                        dataset_type="events",
                        event_id=item_id,
                        message=f"Invalid end_day '{end_day}' in date_range.",
                    )
                )
                return None

    if rule_type == RuleType.LUNAR_ESTIMATED:
        if cal_sys != "islamic_lunar":
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message="lunar_estimated rule must use calendar_system='islamic_lunar'.",
                )
            )
            return None
        if lunar_method not in _VALID_LUNAR_METHODS:
            issues.append(
                DatasetValidationIssue(
                    country=country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid lunar_method '{lunar_method}'.",
                )
            )
            return None

    return DateRule(
        rule_type=rule_type,
        calendar_system=cal_sys,
        month=month,
        day=day,
        year=year,
        end_month=end_month,
        end_day=end_day,
        duration_days=duration_days,
        weekday=weekday,
        nth=nth,
        lunar_method=lunar_method,
        notes=str(notes) if notes is not None else "",
    )


def validate_events_payload(
    payload: dict[str, Any],
    *,
    expected_country: str | None = None,
    schema: dict[str, Any] | None = None,
) -> tuple[tuple[CalendarEvent, ...], list[DatasetValidationIssue]]:
    """Parse and strictly validate a raw events JSON dictionary."""
    schema = schema or load_dataset_schema()
    issues: list[DatasetValidationIssue] = []
    valid_countries = set(schema.get("valid_countries", []))
    valid_categories = set(schema.get("valid_categories", []))
    valid_statuses = set(schema.get("valid_statuses", []))
    valid_cals = set(schema.get("valid_calendar_systems", []))
    required_fields = list(schema.get("required_event_fields", []))

    payload_country = str(payload.get("country") or expected_country or "").upper()
    if expected_country and payload.get("country") and payload_country != expected_country.upper():
        issues.append(
            DatasetValidationIssue(
                country=expected_country.upper(),
                dataset_type="events",
                event_id="<dataset>",
                message=f"Dataset country '{payload.get('country')}' does not match expected '{expected_country}'.",
            )
        )

    raw_events = payload.get("events")
    if not isinstance(raw_events, list):
        issues.append(
            DatasetValidationIssue(
                country=payload_country or "UNKNOWN",
                dataset_type="events",
                event_id="<dataset>",
                message="'events' must be a list.",
            )
        )
        return (), issues

    parsed: list[CalendarEvent] = []
    seen_ids: set[str] = set()

    for idx, raw in enumerate(raw_events):
        if not isinstance(raw, dict):
            issues.append(
                DatasetValidationIssue(
                    country=payload_country or "UNKNOWN",
                    dataset_type="events",
                    event_id=f"<index:{idx}>",
                    message="Event entry must be a JSON object.",
                )
            )
            continue

        item_id = str(raw.get("id") or f"<index:{idx}>")
        item_country = str(raw.get("country") or payload_country or "UNKNOWN").upper()

        missing = [f for f in required_fields if f not in raw or raw[f] is None]
        if missing:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Missing required event fields: {', '.join(missing)}.",
                )
            )
            continue

        if item_id in seen_ids:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Duplicate event id '{item_id}'.",
                )
            )
            continue
        seen_ids.add(item_id)

        if item_country not in valid_countries:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid country code '{item_country}'.",
                )
            )
            continue
        if expected_country and item_country != expected_country.upper():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Event country '{item_country}' mismatches dataset country '{expected_country}'.",
                )
            )
            continue

        title = raw.get("title")
        if not isinstance(title, str) or not title.strip():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message="Event 'title' must be a non-empty string.",
                )
            )
            continue

        source = raw.get("source")
        source_url = raw.get("source_url")
        if not isinstance(source, str) or not source.strip() or not isinstance(source_url, str) or not source_url.strip():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message="Event must specify non-empty 'source' and 'source_url'.",
                )
            )
            continue

        cat_val = raw.get("category")
        if cat_val not in valid_categories:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid category '{cat_val}'.",
                )
            )
            continue

        status_val = raw.get("status")
        if status_val not in valid_statuses:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid status '{status_val}'.",
                )
            )
            continue

        cal_sys = raw.get("calendar_system")
        if cal_sys not in valid_cals:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="events",
                    event_id=item_id,
                    message=f"Invalid calendar_system '{cal_sys}'.",
                )
            )
            continue

        for bool_field in ("is_public_holiday", "is_non_working_day", "is_cultural_observance"):
            if not isinstance(raw.get(bool_field), bool):
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="events",
                        event_id=item_id,
                        message=f"Field '{bool_field}' must be boolean.",
                    )
                )
                break
        else:
            localized_titles = _validate_localized_map(
                raw.get("localized_titles"),
                field_name="localized_titles",
                required=True,
                country=item_country,
                dataset_type="events",
                item_id=item_id,
                issues=issues,
            )
            localized_descriptions = _validate_localized_map(
                raw.get("localized_descriptions"),
                field_name="localized_descriptions",
                required=False,
                country=item_country,
                dataset_type="events",
                item_id=item_id,
                issues=issues,
            )
            rule = _validate_date_rule(
                raw.get("date_rule"),
                schema,
                country=item_country,
                item_id=item_id,
                issues=issues,
            )
            effective_from = raw.get("effective_from")
            effective_to = raw.get("effective_to")
            if effective_from is not None and (not isinstance(effective_from, int) or isinstance(effective_from, bool)):
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="events",
                        event_id=item_id,
                        message="Field 'effective_from' must be an integer.",
                    )
                )
                continue
            if effective_to is not None and (not isinstance(effective_to, int) or isinstance(effective_to, bool)):
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="events",
                        event_id=item_id,
                        message="Field 'effective_to' must be an integer.",
                    )
                )
                continue
            if effective_from is not None and effective_to is not None and effective_from > effective_to:
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="events",
                        event_id=item_id,
                        message="'effective_from' cannot exceed 'effective_to'.",
                    )
                )
                continue

            if rule is not None and localized_titles:
                parsed.append(
                    CalendarEvent(
                        id=item_id,
                        country=item_country,
                        title=title,
                        category=EventCategory(cat_val),
                        date_rule=rule,
                        calendar_system=cal_sys,
                        localized_titles=localized_titles,
                        description=str(raw.get("description") or ""),
                        localized_descriptions=localized_descriptions,
                        is_public_holiday=raw["is_public_holiday"],
                        is_non_working_day=raw["is_non_working_day"],
                        is_cultural_observance=raw["is_cultural_observance"],
                        status=EventStatus(status_val),
                        source=source,
                        source_url=source_url,
                        effective_from=effective_from,
                        effective_to=effective_to,
                        notes=str(raw.get("notes") or ""),
                    )
                )

    return tuple(parsed), issues


def validate_overrides_payload(
    payload: dict[str, Any],
    *,
    known_event_ids: set[str] | None = None,
    expected_country: str | None = None,
    schema: dict[str, Any] | None = None,
) -> tuple[tuple[EventOverride, ...], list[DatasetValidationIssue]]:
    """Parse and validate a raw overrides JSON dictionary."""
    schema = schema or load_dataset_schema()
    issues: list[DatasetValidationIssue] = []
    valid_countries = set(schema.get("valid_countries", []))
    valid_categories = set(schema.get("valid_categories", []))
    valid_statuses = set(schema.get("valid_statuses", []))
    valid_actions = set(schema.get("valid_override_actions", []))
    required_fields = list(schema.get("required_override_fields", []))

    payload_country = str(payload.get("country") or expected_country or "").upper()
    if expected_country and payload.get("country") and payload_country != expected_country.upper():
        issues.append(
            DatasetValidationIssue(
                country=expected_country.upper(),
                dataset_type="overrides",
                event_id="<dataset>",
                message=f"Override dataset country '{payload.get('country')}' mismatches '{expected_country}'.",
            )
        )

    raw_overrides = payload.get("overrides")
    if not isinstance(raw_overrides, list):
        issues.append(
            DatasetValidationIssue(
                country=payload_country or "UNKNOWN",
                dataset_type="overrides",
                event_id="<dataset>",
                message="'overrides' must be a list.",
            )
        )
        return (), issues

    parsed: list[EventOverride] = []
    seen_ids: set[str] = set()
    conflict_tracker: dict[tuple[str, int], list[EventOverride]] = {}

    for idx, raw in enumerate(raw_overrides):
        if not isinstance(raw, dict):
            issues.append(
                DatasetValidationIssue(
                    country=payload_country or "UNKNOWN",
                    dataset_type="overrides",
                    event_id=f"<index:{idx}>",
                    message="Override entry must be a JSON object.",
                )
            )
            continue

        item_id = str(raw.get("id") or f"<index:{idx}>")
        item_country = str(raw.get("country") or payload_country or "UNKNOWN").upper()

        missing = [f for f in required_fields if f not in raw or raw[f] is None]
        if missing:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Missing required override fields: {', '.join(missing)}.",
                )
            )
            continue

        if item_id in seen_ids:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Duplicate override id '{item_id}'.",
                )
            )
            continue
        seen_ids.add(item_id)

        if item_country not in valid_countries:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Invalid country code '{item_country}'.",
                )
            )
            continue
        if expected_country and item_country != expected_country.upper():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Override country '{item_country}' mismatches dataset country '{expected_country}'.",
                )
            )
            continue

        year = raw.get("year")
        if not isinstance(year, int) or isinstance(year, bool):
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message="Override 'year' must be an integer.",
                )
            )
            continue

        action = raw.get("action")
        if action not in valid_actions:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Invalid override action '{action}'.",
                )
            )
            continue

        status_val = raw.get("status")
        if status_val not in valid_statuses:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Invalid override status '{status_val}'.",
                )
            )
            continue

        override_scope = raw.get("override_scope", "yearly")
        if override_scope not in _VALID_OVERRIDE_SCOPES:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Invalid override_scope '{override_scope}'.",
                )
            )
            continue

        source = raw.get("source")
        source_url = raw.get("source_url")
        if not isinstance(source, str) or not source.strip() or not isinstance(source_url, str) or not source_url.strip():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message="Override must specify non-empty 'source' and 'source_url'.",
                )
            )
            continue

        target_event_id = raw.get("target_event_id")
        if action in ("replace_date", "cancel", "update_status"):
            if not isinstance(target_event_id, str) or not target_event_id.strip():
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="overrides",
                        event_id=item_id,
                        message=f"Override action '{action}' requires 'target_event_id'.",
                    )
                )
                continue
            if known_event_ids is not None and target_event_id not in known_event_ids:
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="overrides",
                        event_id=item_id,
                        message=f"Override target_event_id '{target_event_id}' does not exist in country events.",
                    )
                )
                continue

        month = raw.get("month")
        day = raw.get("day")
        duration_days = raw.get("duration_days", 1)
        if not isinstance(duration_days, int) or isinstance(duration_days, bool) or duration_days < 1:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Invalid override duration_days '{duration_days}'.",
                )
            )
            continue

        if action in ("replace_date", "add"):
            if (
                not isinstance(month, int)
                or isinstance(month, bool)
                or not (1 <= month <= 12)
                or not isinstance(day, int)
                or isinstance(day, bool)
                or not (1 <= day <= 31)
            ):
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="overrides",
                        event_id=item_id,
                        message=f"Override action '{action}' requires valid 'month' (1..12) and 'day' (1..31).",
                    )
                )
                continue
            target_cal_sys = _COUNTRY_CALENDAR_SYSTEMS.get(item_country)
            if target_cal_sys is not None and not _is_valid_date_for_system(target_cal_sys, year, month, day):
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="overrides",
                        event_id=item_id,
                        message=f"Override date {year:04d}-{month:02d}-{day:02d} is invalid for '{item_country}' ({target_cal_sys}).",
                    )
                )
                continue

        cat_raw = raw.get("category")
        if cat_raw is not None and cat_raw not in valid_categories:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="overrides",
                    event_id=item_id,
                    message=f"Invalid override category '{cat_raw}'.",
                )
            )
            continue

        if action == "add":
            if not raw.get("title") or cat_raw is None:
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="overrides",
                        event_id=item_id,
                        message="Override action 'add' requires 'title' and 'category'.",
                    )
                )
                continue

        loc_titles = _validate_localized_map(
            raw.get("localized_titles"),
            field_name="localized_titles",
            required=False,
            country=item_country,
            dataset_type="overrides",
            item_id=item_id,
            issues=issues,
        )
        loc_descs = _validate_localized_map(
            raw.get("localized_descriptions"),
            field_name="localized_descriptions",
            required=False,
            country=item_country,
            dataset_type="overrides",
            item_id=item_id,
            issues=issues,
        )

        ov = EventOverride(
            id=item_id,
            country=item_country,
            target_event_id=target_event_id,
            year=year,
            action=action,
            month=month,
            day=day,
            duration_days=duration_days,
            title=raw.get("title"),
            localized_titles=loc_titles,
            description=raw.get("description"),
            localized_descriptions=loc_descs,
            category=EventCategory(cat_raw) if cat_raw is not None else None,
            is_public_holiday=raw.get("is_public_holiday"),
            is_non_working_day=raw.get("is_non_working_day"),
            is_cultural_observance=raw.get("is_cultural_observance"),
            status=EventStatus(status_val),
            override_scope=override_scope,
            source=source,
            source_url=source_url,
            notes=str(raw.get("notes") or ""),
        )

        # Conflict check against prior overrides targeting the same (event_id, year)
        if target_event_id is not None:
            key = (target_event_id, year)
            existing = conflict_tracker.setdefault(key, [])
            conflict_found = False
            for prev in existing:
                if prev.override_scope == ov.override_scope:
                    if prev.action == "cancel" or ov.action == "cancel":
                        conflict_found = True
                    elif prev.action == ov.action == "replace_date" and (prev.month, prev.day) == (ov.month, ov.day):
                        conflict_found = True
                    elif prev.action == ov.action == "update_status":
                        conflict_found = True
            if conflict_found:
                issues.append(
                    DatasetValidationIssue(
                        country=item_country,
                        dataset_type="overrides",
                        event_id=item_id,
                        message=(
                            f"Conflicting override for target_event_id='{target_event_id}' "
                            f"in year={year} (scope='{ov.override_scope}')."
                        ),
                    )
                )
                continue
            existing.append(ov)

        parsed.append(ov)

    return tuple(parsed), issues


def _parse_optional_iso_date(
    value: Any,
    *,
    field_name: str,
    country: str,
    item_id: str,
    issues: list[DatasetValidationIssue],
) -> tuple[datetime.date | None, bool]:
    if value is None:
        return None, True
    if not isinstance(value, str) or not value.strip():
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type="workdays",
                event_id=item_id,
                message=f"Field '{field_name}' must be an ISO YYYY-MM-DD date string.",
            )
        )
        return None, False
    try:
        return datetime.date.fromisoformat(value.strip()), True
    except ValueError:
        issues.append(
            DatasetValidationIssue(
                country=country,
                dataset_type="workdays",
                event_id=item_id,
                message=f"Invalid ISO date '{value}' in '{field_name}'.",
            )
        )
        return None, False


def validate_workdays_payload(
    payload: dict[str, Any],
    *,
    expected_country: str | None = None,
    schema: dict[str, Any] | None = None,
) -> tuple[tuple[WorkdayOverride, ...], list[DatasetValidationIssue]]:
    """Parse and strictly validate a raw working-day transfer overrides JSON dictionary."""
    schema = schema or load_dataset_schema()
    issues: list[DatasetValidationIssue] = []
    valid_countries = set(schema.get("valid_countries", []))
    required_fields = list(
        schema.get(
            "required_workday_fields",
            ["id", "country", "year", "month", "day", "is_non_working_day", "source", "source_url"],
        )
    )

    payload_country = str(payload.get("country") or expected_country or "").upper()
    if expected_country and payload.get("country") and payload_country != expected_country.upper():
        issues.append(
            DatasetValidationIssue(
                country=expected_country.upper(),
                dataset_type="workdays",
                event_id="<dataset>",
                message=f"Workday dataset country '{payload.get('country')}' mismatches '{expected_country}'.",
            )
        )

    raw_workdays = payload.get("workdays")
    if not isinstance(raw_workdays, list):
        issues.append(
            DatasetValidationIssue(
                country=payload_country or "UNKNOWN",
                dataset_type="workdays",
                event_id="<dataset>",
                message="'workdays' must be a list.",
            )
        )
        return (), issues

    parsed: list[WorkdayOverride] = []
    seen_ids: set[str] = set()
    seen_dates: dict[tuple[str, int, int, int], WorkdayOverride] = {}

    for idx, raw in enumerate(raw_workdays):
        if not isinstance(raw, dict):
            issues.append(
                DatasetValidationIssue(
                    country=payload_country or "UNKNOWN",
                    dataset_type="workdays",
                    event_id=f"<index:{idx}>",
                    message="Workday entry must be a JSON object.",
                )
            )
            continue

        item_id = str(raw.get("id") or f"<index:{idx}>")
        item_country = str(raw.get("country") or payload_country or "UNKNOWN").upper()

        missing = [f for f in required_fields if f not in raw or raw[f] is None]
        if missing:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message=f"Missing required workday fields: {', '.join(missing)}.",
                )
            )
            continue

        if item_id in seen_ids:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message=f"Duplicate workday override id '{item_id}'.",
                )
            )
            continue
        seen_ids.add(item_id)

        if item_country not in valid_countries:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message=f"Invalid country code '{item_country}'.",
                )
            )
            continue
        if expected_country and item_country != expected_country.upper():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message=f"Workday country '{item_country}' mismatches dataset country '{expected_country}'.",
                )
            )
            continue

        year = raw.get("year")
        month = raw.get("month")
        day = raw.get("day")
        if (
            not isinstance(year, int)
            or isinstance(year, bool)
            or not isinstance(month, int)
            or isinstance(month, bool)
            or not isinstance(day, int)
            or isinstance(day, bool)
        ):
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message="Workday 'year', 'month', and 'day' must be integers.",
                )
            )
            continue

        cal_sys = _COUNTRY_CALENDAR_SYSTEMS.get(item_country, "gregorian")
        if not _is_valid_date_for_system(cal_sys, year, month, day):
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message=f"Invalid workday date {year:04d}-{month:02d}-{day:02d} in '{cal_sys}'.",
                )
            )
            continue

        is_nwd = raw.get("is_non_working_day")
        if not isinstance(is_nwd, bool):
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message="Field 'is_non_working_day' must be boolean.",
                )
            )
            continue

        source = raw.get("source")
        source_url = raw.get("source_url")
        if not isinstance(source, str) or not source.strip() or not isinstance(source_url, str) or not source_url.strip():
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message="Workday override must specify non-empty 'source' and 'source_url'.",
                )
            )
            continue

        t_from, ok_from = _parse_optional_iso_date(
            raw.get("transferred_from"),
            field_name="transferred_from",
            country=item_country,
            item_id=item_id,
            issues=issues,
        )
        t_to, ok_to = _parse_optional_iso_date(
            raw.get("transferred_to"),
            field_name="transferred_to",
            country=item_country,
            item_id=item_id,
            issues=issues,
        )
        if not ok_from or not ok_to:
            continue

        date_key = (item_country, year, month, day)
        if date_key in seen_dates:
            issues.append(
                DatasetValidationIssue(
                    country=item_country,
                    dataset_type="workdays",
                    event_id=item_id,
                    message=(
                        f"Conflicting/duplicate workday override for {year:04d}-{month:02d}-{day:02d} "
                        f"(already defined by '{seen_dates[date_key].id}')."
                    ),
                )
            )
            continue

        entry = WorkdayOverride(
            id=item_id,
            country=item_country,
            year=year,
            month=month,
            day=day,
            is_non_working_day=is_nwd,
            transferred_from=t_from,
            transferred_to=t_to,
            source=source,
            source_url=source_url,
            notes=str(raw.get("notes") or ""),
        )
        seen_dates[date_key] = entry
        parsed.append(entry)

    return tuple(parsed), issues


class JsonEventRepository:
    """Lazy, thread-safe repository loading country event, override, and workday JSON datasets."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._events_cache: dict[str, tuple[CalendarEvent, ...]] = {}
        self._overrides_cache: dict[str, tuple[EventOverride, ...]] = {}
        self._workdays_cache: dict[str, tuple[WorkdayOverride, ...]] = {}

    @staticmethod
    def _normalize_country(country: str) -> str:
        if not isinstance(country, str) or not country.strip():
            raise InvalidCountryError("Country code must be a non-empty string.")
        code = country.strip().upper()
        if code not in _COUNTRY_DATASET_DIRS:
            raise InvalidCountryError(
                f"No dataset registered for country '{country}'. "
                f"Supported: {', '.join(sorted(_COUNTRY_DATASET_DIRS))}."
            )
        return code

    @staticmethod
    def _read_country_json(country_code: str, filename: str) -> dict[str, Any]:
        folder = _COUNTRY_DATASET_DIRS[country_code]
        pkg = resources.files(f"parsikit.calendar.datasets.{folder}")
        try:
            raw = pkg.joinpath(filename).read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise DatasetValidationError(
                f"Dataset file '{filename}' missing for country '{country_code}'."
            ) from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise DatasetValidationError(
                f"Malformed JSON in '{folder}/{filename}': {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise DatasetValidationError(f"Root of '{folder}/{filename}' must be a JSON object.")
        return data

    @staticmethod
    def _read_country_json_optional(country_code: str, filename: str) -> dict[str, Any] | None:
        folder = _COUNTRY_DATASET_DIRS[country_code]
        pkg = resources.files(f"parsikit.calendar.datasets.{folder}")
        try:
            raw = pkg.joinpath(filename).read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise DatasetValidationError(
                f"Malformed JSON in '{folder}/{filename}': {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise DatasetValidationError(f"Root of '{folder}/{filename}' must be a JSON object.")
        return data

    def load_events(self, country: str) -> tuple[CalendarEvent, ...]:
        """Lazily load and validate base events for `country`."""
        code = self._normalize_country(country)
        with self._lock:
            cached = self._events_cache.get(code)
            if cached is not None:
                return cached
            raw = self._read_country_json(code, "events.json")
            events, issues = validate_events_payload(raw, expected_country=code)
            errors = [iss for iss in issues if iss.severity == "error"]
            if errors:
                raise DatasetValidationError(
                    f"Event dataset validation failed for '{code}': {errors[0].message}"
                )
            self._events_cache[code] = events
            return events

    def load_overrides(self, country: str) -> tuple[EventOverride, ...]:
        """Lazily load and validate official yearly overrides for `country`."""
        code = self._normalize_country(country)
        with self._lock:
            cached = self._overrides_cache.get(code)
            if cached is not None:
                return cached
            events = self.load_events(code)
            known_ids = {ev.id for ev in events}
            raw = self._read_country_json(code, "overrides.json")
            overrides, issues = validate_overrides_payload(
                raw, known_event_ids=known_ids, expected_country=code
            )
            errors = [iss for iss in issues if iss.severity == "error"]
            if errors:
                raise DatasetValidationError(
                    f"Override dataset validation failed for '{code}': {errors[0].message}"
                )
            self._overrides_cache[code] = overrides
            return overrides

    def load_workday_overrides(self, country: str) -> tuple[WorkdayOverride, ...]:
        """Lazily load and validate optional annual working-day transfer overrides for `country`."""
        code = self._normalize_country(country)
        with self._lock:
            cached = self._workdays_cache.get(code)
            if cached is not None:
                return cached
            raw = self._read_country_json_optional(code, "workdays.json")
            if raw is None:
                self._workdays_cache[code] = ()
                return ()
            workdays, issues = validate_workdays_payload(raw, expected_country=code)
            errors = [iss for iss in issues if iss.severity == "error"]
            if errors:
                raise DatasetValidationError(
                    f"Workday dataset validation failed for '{code}': {errors[0].message}"
                )
            self._workdays_cache[code] = workdays
            return workdays

    def validate_country_dataset(
        self, country: str, *, raise_on_error: bool = False
    ) -> DatasetValidationReport:
        """Validate events, overrides, and optional workday transfers for a single country."""
        code = self._normalize_country(country)
        schema = load_dataset_schema()
        raw_events = self._read_country_json(code, "events.json")
        events, event_issues = validate_events_payload(
            raw_events, expected_country=code, schema=schema
        )
        known_ids = {ev.id for ev in events}
        raw_overrides = self._read_country_json(code, "overrides.json")
        overrides, override_issues = validate_overrides_payload(
            raw_overrides, known_event_ids=known_ids, expected_country=code, schema=schema
        )
        workdays: tuple[WorkdayOverride, ...] = ()
        workday_issues: list[DatasetValidationIssue] = []
        raw_workdays = self._read_country_json_optional(code, "workdays.json")
        if raw_workdays is not None:
            workdays, workday_issues = validate_workdays_payload(
                raw_workdays, expected_country=code, schema=schema
            )

        all_issues = tuple(event_issues + override_issues + workday_issues)
        is_valid = not any(iss.severity == "error" for iss in all_issues)
        if raise_on_error and not is_valid:
            first = next(iss for iss in all_issues if iss.severity == "error")
            raise DatasetValidationError(
                f"Dataset validation failed for '{code}' ({first.event_id}): {first.message}"
            )
        return DatasetValidationReport(
            is_valid=is_valid,
            schema_version=str(schema.get("schema_version", "1.0.0")),
            issues=all_issues,
            checked_countries=(code,),
            event_count=len(events),
            override_count=len(overrides),
            details={"workday_override_count": len(workdays)},
        )

    def validate_all_datasets(self, *, raise_on_error: bool = False) -> DatasetValidationReport:
        """Validate datasets across all registered countries."""
        schema = load_dataset_schema()
        all_issues: list[DatasetValidationIssue] = []
        total_events = 0
        total_overrides = 0
        total_workdays = 0
        checked: list[str] = []

        for code in sorted(_COUNTRY_DATASET_DIRS):
            report = self.validate_country_dataset(code, raise_on_error=False)
            checked.append(code)
            total_events += report.event_count
            total_overrides += report.override_count
            total_workdays += int(report.details.get("workday_override_count", 0))
            all_issues.extend(report.issues)

        is_valid = not any(iss.severity == "error" for iss in all_issues)
        if raise_on_error and not is_valid:
            first = next(iss for iss in all_issues if iss.severity == "error")
            raise DatasetValidationError(
                f"Dataset validation failed for '{first.country}' ({first.event_id}): {first.message}"
            )
        return DatasetValidationReport(
            is_valid=is_valid,
            schema_version=str(schema.get("schema_version", "1.0.0")),
            issues=tuple(all_issues),
            checked_countries=tuple(checked),
            event_count=total_events,
            override_count=total_overrides,
            details={"workday_override_count": total_workdays},
        )


def validate_dataset_dicts(
    events_payload: dict[str, Any],
    overrides_payload: dict[str, Any] | None = None,
    *,
    workdays_payload: dict[str, Any] | None = None,
    expected_country: str | None = None,
    raise_on_error: bool = False,
) -> DatasetValidationReport:
    """Validate arbitrary in-memory event, override, and workday dataset dictionaries."""
    schema = load_dataset_schema()
    events, event_issues = validate_events_payload(
        events_payload, expected_country=expected_country, schema=schema
    )
    known_ids = {ev.id for ev in events}
    overrides: tuple[EventOverride, ...] = ()
    override_issues: list[DatasetValidationIssue] = []
    if overrides_payload is not None:
        overrides, override_issues = validate_overrides_payload(
            overrides_payload,
            known_event_ids=known_ids,
            expected_country=expected_country,
            schema=schema,
        )
    workdays: tuple[WorkdayOverride, ...] = ()
    workday_issues: list[DatasetValidationIssue] = []
    if workdays_payload is not None:
        workdays, workday_issues = validate_workdays_payload(
            workdays_payload, expected_country=expected_country, schema=schema
        )

    all_issues = tuple(event_issues + override_issues + workday_issues)
    is_valid = not any(iss.severity == "error" for iss in all_issues)
    if raise_on_error and not is_valid:
        first = next(iss for iss in all_issues if iss.severity == "error")
        raise DatasetValidationError(
            f"Dataset validation failed ({first.country}/{first.event_id}): {first.message}"
        )
    country_label = str(expected_country or events_payload.get("country") or "UNKNOWN").upper()
    return DatasetValidationReport(
        is_valid=is_valid,
        schema_version=str(schema.get("schema_version", "1.0.0")),
        issues=all_issues,
        checked_countries=(country_label,),
        event_count=len(events),
        override_count=len(overrides),
        details={"workday_override_count": len(workdays)},
    )


_DEFAULT_REPOSITORY = JsonEventRepository()


def get_default_repository() -> JsonEventRepository:
    """Return the shared default lazy JSON event repository."""
    return _DEFAULT_REPOSITORY
