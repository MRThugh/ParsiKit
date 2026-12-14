"""
parsikit.calendar.profiles.base
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Base country profile definition and registry helpers.
"""

from __future__ import annotations

from dataclasses import dataclass

from parsikit.calendar.systems.base import BaseCalendarSystem


@dataclass(frozen=True)
class CountryProfile:
    """Immutable configuration describing a country's official calendar conventions."""

    country_code: str
    country_name: str
    default_locale: str
    supported_locales: tuple[str, ...]
    calendar_system: BaseCalendarSystem
    week_start_weekday: int  # 0=Monday .. 6=Sunday
    weekend_weekdays: frozenset[int]
    secondary_calendar_system: BaseCalendarSystem | None = None
    timezone_name: str = "UTC"
    notes: str = ""
