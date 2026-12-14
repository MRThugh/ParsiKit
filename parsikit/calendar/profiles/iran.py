"""
parsikit.calendar.profiles.iran
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Country profile for the Islamic Republic of Iran (IR).
Default civil calendar: Iranian Solar Hijri (Tehran 52.5 deg E vernal equinox).
"""

from __future__ import annotations

from parsikit.calendar.profiles.base import CountryProfile
from parsikit.calendar.systems.iranian_solar_hijri import IranianSolarHijriCalendar


def build_iran_profile() -> CountryProfile:
    """Create an independently configured Iran calendar profile."""
    return CountryProfile(
        country_code="IR",
        country_name="Iran",
        default_locale="fa-IR",
        supported_locales=("fa-IR", "en"),
        calendar_system=IranianSolarHijriCalendar(),
        week_start_weekday=5,  # Saturday
        weekend_weekdays=frozenset({4}),  # Friday
        secondary_calendar_system=None,
        timezone_name="Asia/Tehran",
        notes="Official Iranian Solar Hijri calendar anchored at 52.5 deg E (calendar.ut.ac.ir).",
    )
