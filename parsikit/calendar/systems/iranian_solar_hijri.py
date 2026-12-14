"""
parsikit.calendar.systems.iranian_solar_hijri
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Official Iranian Solar Hijri (Jalali / Shamsi) calendar system.

Year-boundary rule (University of Tehran Institute of Geophysics, calendar.ut.ac.ir):
- 1 Farvardin begins on the civil day whose vernal equinox occurs before
  apparent solar noon at the official Iranian reference meridian (52.5 deg E,
  Iran Standard Time UTC+3:30). If the equinox occurs at or after apparent
  solar noon, 1 Farvardin falls on the following day.

Validation & Supported Range:
- Supported range: 1..3000 SH (622..3621 CE).
- University of Tehran (calendar.ut.ac.ir) cross-validated window: 1300..1500 SH
  (1921..2122 CE), where direct Meeus Ch. 27 equinox calculation at Tehran
  52.5 deg E matches published official Iranian calendar tables.
- Direct Meeus Ch. 27 vernal equinox + Tehran 52.5 deg E solar noon evaluation:
  1250..1550 SH (1871..2172 CE). Note that 1503 SH (2124 CE, equinox ~11:57
  apparent Tehran solar time -> 2124-03-20) differs from Borkowski (2124-03-21)
  and lies in the secular Delta-T sensitivity zone.
- Extended Borkowski (1996) window: 1178..1249 SH and 1551..1633 SH
  (1799..1870 CE and 2172..2255 CE); these years use Borkowski (1996) rather
  than direct equinox integration (note near-noon Delta-T sensitivity around
  1602 SH / 2223 CE).
- Beyond 1633 SH or prior to 1178 SH, long-range Borkowski (1996) approximation
  is used; secular Delta-T acceleration uncertainty can affect equinoxes near
  local solar noon.
"""

from __future__ import annotations

import datetime

from parsikit.cache import memoize
from parsikit.calendar.core import (
    astronomical_equinox_nowruz_jdn,
    borkowski_jalali_year_start_jdn,
    jdn_to_gregorian,
    solar_hijri_day_of_year,
    solar_hijri_month_day_from_offset,
    solar_hijri_month_length,
)
from parsikit.calendar.exceptions import UnsupportedDateRangeError
from parsikit.calendar.models import CalendarDate
from parsikit.calendar.systems.base import BaseCalendarSystem

TEHRAN_LONGITUDE_DEG = 52.5
_DIRECT_ASTRO_MIN_YEAR = 1250
_DIRECT_ASTRO_MAX_YEAR = 1550
_UT_VALIDATED_MIN_YEAR = 1300
_UT_VALIDATED_MAX_YEAR = 1500
_BORKOWSKI_WINDOW_MIN_YEAR = 1178
_BORKOWSKI_WINDOW_MAX_YEAR = 1633


@memoize(maxsize=4096)
def _iranian_year_start_jdn(year: int) -> int:
    """Compute and cache JDN of 1 Farvardin of Iranian Solar Hijri `year`."""
    if _DIRECT_ASTRO_MIN_YEAR <= year <= _DIRECT_ASTRO_MAX_YEAR:
        # Astronomical vernal equinox evaluated at Tehran 52.5 deg E apparent solar noon.
        # Matches calendar.ut.ac.ir & Borkowski (1996) across 1300..1500 SH.
        return astronomical_equinox_nowruz_jdn(year + 621, TEHRAN_LONGITUDE_DEG)
    return borkowski_jalali_year_start_jdn(year)


class IranianSolarHijriCalendar(BaseCalendarSystem):
    """Astronomical Iranian Solar Hijri calendar system."""

    @property
    def name(self) -> str:
        return "iranian_solar_hijri"

    @property
    def min_year(self) -> int:
        return 1

    @property
    def max_year(self) -> int:
        return 3000

    def accuracy_note(self, year: int) -> str:
        self.validate_year_range(year)
        if _UT_VALIDATED_MIN_YEAR <= year <= _UT_VALIDATED_MAX_YEAR:
            return (
                f"Astronomically validated against University of Tehran reference tables (1300-1500 SH) "
                f"using direct Meeus Ch. 27 vernal equinox at Tehran 52.5 deg E for Iranian Solar Hijri year {year}."
            )
        if _DIRECT_ASTRO_MIN_YEAR <= year <= _DIRECT_ASTRO_MAX_YEAR:
            return (
                f"Direct Meeus Ch. 27 vernal equinox calculation at Tehran 52.5 deg E for year {year} "
                "(outside the 1300-1500 SH UT reference window; secular Delta-T sensitivity applies near solar noon, e.g., 1503 SH)."
            )
        if _BORKOWSKI_WINDOW_MIN_YEAR <= year <= _BORKOWSKI_WINDOW_MAX_YEAR:
            return (
                f"Extended Borkowski (1996) calculation for Iranian Solar Hijri year {year} "
                "(outside direct equinox integration; near-noon Delta-T sensitivity around 1602 SH)."
            )
        return (
            f"Proleptic/long-range Borkowski (1996) approximation for year {year} "
            "(subject to secular Delta-T uncertainty near solar noon)."
        )

    def year_start_jdn(self, year: int) -> int:
        """Return the Julian Day Number of 1 Farvardin of `year`."""
        self.validate_year_range(year)
        return _iranian_year_start_jdn(year)

    def is_leap_year(self, year: int) -> bool:
        self.validate_year_range(year)
        if year == self.max_year:
            # Next year 3001 is computed via Borkowski directly to determine year 3000 length
            return (borkowski_jalali_year_start_jdn(year + 1) - _iranian_year_start_jdn(year)) == 366
        return (_iranian_year_start_jdn(year + 1) - _iranian_year_start_jdn(year)) == 366

    def days_in_year(self, year: int) -> int:
        return 366 if self.is_leap_year(year) else 365

    def days_in_month(self, year: int, month: int) -> int:
        self.validate_year_range(year)
        return solar_hijri_month_length(month, self.is_leap_year(year))

    def to_jdn(self, year: int, month: int, day: int) -> int:
        self.validate_date(year, month, day)
        start_jdn = _iranian_year_start_jdn(year)
        offset = solar_hijri_day_of_year(month, day, self.is_leap_year(year))
        return start_jdn + offset

    def from_jdn(self, jdn: int) -> CalendarDate:
        gy, gm, gd = jdn_to_gregorian(jdn)
        approx_year = gy - 621
        if gm <= 3:
            approx_year -= 1
        # Adjust candidate year around equinox boundary
        year = max(self.min_year, min(self.max_year, approx_year))
        while year > self.min_year and jdn < _iranian_year_start_jdn(year):
            year -= 1
        while year < self.max_year and jdn >= _iranian_year_start_jdn(year + 1):
            year += 1

        start_jdn = _iranian_year_start_jdn(year)
        day_offset = jdn - start_jdn
        max_offset = self.days_in_year(year) - 1
        if day_offset < 0 or day_offset > max_offset:
            raise UnsupportedDateRangeError(
                f"Julian Day Number {jdn} falls outside Iranian Solar Hijri supported range "
                f"[{self.min_year}, {self.max_year}]."
            )
        month, day = solar_hijri_month_day_from_offset(day_offset)
        return CalendarDate(
            year=year,
            month=month,
            day=day,
            calendar_system=self.name,
            gregorian_date=datetime.date(gy, gm, gd),
        )
