"""
parsikit.calendar.localization
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Independent lazy localization loader and formatter for calendar labels.
Keeps translation resources completely decoupled from calendar mathematics.
"""

from __future__ import annotations

import json
import threading
from importlib import resources
from typing import Any

from parsikit.calendar.exceptions import InvalidCalendarDateError, InvalidLocaleError
from parsikit.number import english_to_persian

_LOCALE_FILES: dict[str, str] = {
    "en": "en.json",
    "en-us": "en.json",
    "en-gb": "en.json",
    "fa": "fa_IR.json",
    "fa-ir": "fa_IR.json",
    "fa-af": "fa_AF.json",
    "prs": "fa_AF.json",
    "prs-af": "fa_AF.json",
    "ps": "ps_AF.json",
    "ps-af": "ps_AF.json",
    "tg": "tg_TJ.json",
    "tg-tj": "tg_TJ.json",
}

_CANONICAL_LOCALES: dict[str, str] = {
    "en": "en",
    "en-us": "en",
    "en-gb": "en",
    "fa": "fa-IR",
    "fa-ir": "fa-IR",
    "fa-af": "fa-AF",
    "prs": "fa-AF",
    "prs-af": "fa-AF",
    "ps": "ps-AF",
    "ps-af": "ps-AF",
    "tg": "tg-TJ",
    "tg-tj": "tg-TJ",
}

_LOCALE_CACHE_LOCK = threading.RLock()
_LOCALE_CACHE: dict[str, dict[str, Any]] = {}


def normalize_locale(locale: str) -> str:
    """Normalize a locale code (e.g., 'fa_IR', 'FA-ir', 'tg') to canonical BCP-47 form."""
    if not isinstance(locale, str) or not locale.strip():
        raise InvalidLocaleError("Locale must be a non-empty string.")
    key = locale.strip().replace("_", "-").lower()
    if key not in _CANONICAL_LOCALES:
        raise InvalidLocaleError(
            f"Unsupported locale '{locale}'. Supported: en, fa-IR, fa-AF, ps-AF, tg-TJ."
        )
    return _CANONICAL_LOCALES[key]


def load_locale_data(locale: str) -> dict[str, Any]:
    """Lazily load and cache localization JSON data via importlib.resources."""
    canonical = normalize_locale(locale)
    filename = _LOCALE_FILES[canonical.lower()]
    with _LOCALE_CACHE_LOCK:
        cached = _LOCALE_CACHE.get(canonical)
        if cached is not None:
            return cached
        pkg = resources.files("parsikit.calendar.locales")
        raw = pkg.joinpath(filename).read_text(encoding="utf-8")
        data: dict[str, Any] = json.loads(raw)
        _LOCALE_CACHE[canonical] = data
        return data


def get_month_name(calendar_system: str, month: int, locale: str = "en") -> str:
    """Return localized month name (1..12) for the specified calendar system."""
    if not (1 <= month <= 12):
        raise InvalidCalendarDateError(f"Month must be between 1 and 12, got {month}.")
    data = load_locale_data(locale)
    months_map: dict[str, list[str]] = data.get("months", {})
    if calendar_system not in months_map:
        fallback = load_locale_data("en").get("months", {})
        if calendar_system not in fallback:
            raise InvalidCalendarDateError(
                f"No month localization defined for calendar system '{calendar_system}'."
            )
        return fallback[calendar_system][month - 1]
    return months_map[calendar_system][month - 1]


def get_weekday_name(weekday: int, locale: str = "en", *, short: bool = False) -> str:
    """Return localized weekday name for Python weekday (0=Monday .. 6=Sunday)."""
    if not (0 <= weekday <= 6):
        raise InvalidCalendarDateError(f"Weekday must be between 0 and 6, got {weekday}.")
    data = load_locale_data(locale)
    key = "weekdays_short" if short else "weekdays"
    names: list[str] = data.get(key, [])
    if len(names) != 7:
        names = load_locale_data("en")[key]
    return names[weekday]


def format_digits(text: str, locale: str, *, localize_digits: bool | None = None) -> str:
    """Apply localized digits when requested or configured for the locale."""
    data = load_locale_data(locale)
    use_persian = (data.get("digits") == "persian") if localize_digits is None else localize_digits
    if use_persian:
        return english_to_persian(text)
    return text


def format_localized_date(
    year: int,
    month: int,
    day: int,
    *,
    calendar_system: str,
    locale: str = "en",
    pattern: str = "YYYY/MM/DD",
    localize_digits: bool | None = None,
) -> str:
    """Format a date supporting YYYY, MM, DD, MMM/MMMM (localized month name) tokens."""
    month_name = get_month_name(calendar_system, month, locale)
    res = (
        pattern.replace("MMMM", month_name)
        .replace("MMM", month_name)
        .replace("YYYY", f"{year:04d}")
        .replace("MM", f"{month:02d}")
        .replace("DD", f"{day:02d}")
    )
    return format_digits(res, locale, localize_digits=localize_digits)
