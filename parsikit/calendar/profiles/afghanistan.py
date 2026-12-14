"""
parsikit.calendar.profiles.afghanistan
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Country profile for Afghanistan (AF).
Default civil calendar: Afghan Solar Hijri (Shamsi / Taqwim).
"""

from __future__ import annotations

from parsikit.calendar.profiles.base import CountryProfile
from parsikit.calendar.systems.afghan_solar_hijri import (
    AfghanLeapMode,
    AfghanSolarHijriCalendar,
)


def build_afghanistan_profile(mode: AfghanLeapMode = "standard") -> CountryProfile:
    """Create an independently configured Afghanistan calendar profile."""
    return CountryProfile(
        country_code="AF",
        country_name="Afghanistan",
        default_locale="fa-AF",
        supported_locales=("fa-AF", "ps-AF", "en"),
        calendar_system=AfghanSolarHijriCalendar(mode=mode),
        week_start_weekday=5,  # Saturday
        weekend_weekdays=frozenset({4}),  # Friday
        secondary_calendar_system=None,
        timezone_name="Asia/Kabul",
        notes=(
            "Official Afghan Solar Hijri calendar (post-1957 Taqwim standardization) "
            "with Dari (fa-AF) and Pashto (ps-AF) localizations."
        ),
    )
