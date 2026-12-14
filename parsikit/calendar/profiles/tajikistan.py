"""
parsikit.calendar.profiles.tajikistan
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Country profile for the Republic of Tajikistan (TJ).
Default civil calendar: Gregorian Calendar.
"""

from __future__ import annotations

from parsikit.calendar.profiles.base import CountryProfile
from parsikit.calendar.systems.gregorian import GregorianCalendar


def build_tajikistan_profile() -> CountryProfile:
    """Create an independently configured Tajikistan calendar profile."""
    return CountryProfile(
        country_code="TJ",
        country_name="Tajikistan",
        default_locale="tg-TJ",
        supported_locales=("tg-TJ", "en"),
        calendar_system=GregorianCalendar(),
        week_start_weekday=0,  # Monday
        weekend_weekdays=frozenset({5, 6}),  # Saturday & Sunday
        secondary_calendar_system=None,
        timezone_name="Asia/Dushanbe",
        notes=(
            "Official civil calendar of Tajikistan is Gregorian (sole official civil calendar). "
            "Use convert_date(..., 'iranian_solar_hijri') when explicit Solar Hijri conversions are needed."
        ),
    )
