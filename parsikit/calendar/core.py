"""
parsikit.calendar.core
~~~~~~~~~~~~~~~~~~~~
Low-level astronomical and arithmetic primitives shared across calendar systems.

Implements:
- Proleptic Gregorian <-> Julian Day Number (JDN) conversions (exact Fliegel-Van Flandern)
- Jean Meeus (Astronomical Algorithms, Ch. 27) Vernal Equinox JDE calculation
- Espenak & Meeus Delta-T piecewise polynomials (1800-2150+ CE)
- Equation of Time approximation around the March equinox (~ -7.5 minutes)
- Shared Solar Hijri month/day indexing helpers
"""

from __future__ import annotations

import datetime
import math

from parsikit.cache import memoize
from parsikit.calendar.exceptions import InvalidCalendarDateError

# Meeus Table 27.C periodic terms for solar equinox longitude perturbations
_EQUINOX_PERIODIC_TERMS: tuple[tuple[int, float, float], ...] = (
    (485, 324.96, 1934.136),
    (203, 337.23, 32964.467),
    (199, 342.08, 20.186),
    (182, 27.85, 445267.112),
    (156, 73.14, 45036.886),
    (136, 171.52, 22518.443),
    (77, 222.54, 65928.934),
    (74, 296.72, 3034.906),
    (70, 243.58, 9037.513),
    (58, 119.81, 33718.147),
    (52, 297.17, 150.678),
    (50, 21.02, 2281.226),
    (45, 247.54, 29929.562),
    (44, 325.15, 31555.956),
    (29, 60.93, 4443.417),
    (18, 155.12, 67555.328),
    (17, 288.79, 4562.452),
    (16, 198.04, 62894.029),
    (14, 199.76, 31436.921),
    (12, 95.39, 14577.848),
    (12, 287.11, 31931.756),
    (12, 320.81, 34777.259),
    (9, 227.73, 1222.114),
    (8, 15.45, 16859.074),
)

# Solar Hijri cumulative days before each 1-indexed month (1..12)
SOLAR_HIJRI_MONTH_OFFSETS: tuple[int, ...] = (
    0, 31, 62, 93, 124, 155, 186, 216, 246, 276, 306, 336
)

# Borkowski (1996) break years for long-range Solar Hijri verification (1..3178 SH)
_BORKOWSKI_BREAKS: tuple[int, ...] = (
    -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181,
    1210, 1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178,
)


def is_gregorian_leap(year: int) -> bool:
    """Return True if Gregorian year is a leap year."""
    return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def gregorian_days_in_month(year: int, month: int) -> int:
    """Return the number of days in a Gregorian month."""
    if not (1 <= month <= 12):
        raise InvalidCalendarDateError(f"Invalid Gregorian month: {month}")
    if month == 2:
        return 29 if is_gregorian_leap(year) else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


def gregorian_to_jdn(year: int, month: int, day: int) -> int:
    """Convert proleptic Gregorian (year, month, day) to Julian Day Number (integer at noon)."""
    if not (1 <= month <= 12):
        raise InvalidCalendarDateError(f"Invalid Gregorian month: {month}")
    max_d = gregorian_days_in_month(year, month)
    if not (1 <= day <= max_d):
        raise InvalidCalendarDateError(
            f"Invalid Gregorian day {day} for {year:04d}-{month:02d} (max {max_d})."
        )
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def jdn_to_gregorian(jdn: int) -> tuple[int, int, int]:
    """Convert Julian Day Number to proleptic Gregorian (year, month, day)."""
    a = jdn + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + (m // 10)
    return year, month, day


def jdn_to_weekday(jdn: int) -> int:
    """Return Python weekday (0=Monday .. 6=Sunday) from Julian Day Number."""
    return jdn % 7


@memoize(maxsize=2048)
def vernal_equinox_jde(gregorian_year: int) -> float:
    """Compute the Julian Ephemeris Day (JDE) of the March vernal equinox.

    Uses Jean Meeus (Astronomical Algorithms, 2nd ed., Ch. 27, Table 27.B & 27.C).
    Accurate to within a few seconds across 1000..3000 CE.
    """
    y = (gregorian_year - 2000) / 1000.0
    jde0 = (
        2451623.80984
        + 365242.37404 * y
        + 0.05169 * (y ** 2)
        - 0.00411 * (y ** 3)
        - 0.00057 * (y ** 4)
    )
    t = (jde0 - 2451545.0) / 36525.0
    w = 35999.373 * t - 2.47
    dl = 1.0 + 0.0334 * math.cos(math.radians(w)) + 0.0007 * math.cos(math.radians(2.0 * w))
    s = sum(a * math.cos(math.radians(b + c * t)) for a, b, c in _EQUINOX_PERIODIC_TERMS)
    return jde0 + (0.00001 * s) / dl


def estimate_delta_t_seconds(year: float) -> float:
    """Estimate Delta-T (TT - UT) in seconds using Espenak & Meeus (2006) polynomials."""
    if 1920 <= year <= 1940:
        t = year - 1920.0
        return 21.20 + 0.84493 * t - 0.076100 * (t ** 2) + 0.0020936 * (t ** 3)
    if 1941 <= year <= 1960:
        t = year - 1950.0
        return 29.07 + 0.407 * t - (t ** 2) / 233.0 + (t ** 3) / 2547.0
    if 1961 <= year <= 1986:
        t = year - 1975.0
        return 45.45 + 1.067 * t - (t ** 2) / 260.0 - (t ** 3) / 718.0
    if 1986 <= year <= 2005:
        t = year - 2000.0
        return (
            63.86
            + 0.3345 * t
            - 0.060374 * (t ** 2)
            + 0.0017275 * (t ** 3)
            + 0.000651814 * (t ** 4)
            + 0.00002373599 * (t ** 5)
        )
    if 2005 <= year <= 2050:
        t = year - 2000.0
        return 62.92 + 0.32217 * t + 0.005589 * (t ** 2)
    if 2050 < year <= 2150:
        return -20.0 + 32.0 * (((year - 1820.0) / 100.0) ** 2) - 0.5628 * (2150.0 - year)
    # Long-term historical/future parabolic approximation (Stephenson & Morrison / Meeus)
    u = (year - 1820.0) / 100.0
    return -20.0 + 32.0 * (u ** 2)


def equation_of_time_minutes_march_equinox(jde: float) -> float:
    """Compute Equation of Time in minutes near the March vernal equinox (Meeus Ch. 28)."""
    t = (jde - 2451545.0) / 36525.0
    eps = math.radians(23.439291 - 0.0130042 * t)
    l0 = math.radians((280.46646 + 36000.76983 * t + 0.0003032 * (t ** 2)) % 360.0)
    m = math.radians((357.52911 + 35999.05029 * t - 0.0001537 * (t ** 2)) % 360.0)
    e = 0.016708634 - 0.000042037 * t
    y = math.tan(eps / 2.0) ** 2
    eot_rad = (
        y * math.sin(2.0 * l0)
        - 2.0 * e * math.sin(m)
        + 4.0 * e * y * math.sin(m) * math.cos(2.0 * l0)
        - 0.5 * (y ** 2) * math.sin(4.0 * l0)
        - 1.25 * (e ** 2) * math.sin(2.0 * m)
    )
    return 4.0 * math.degrees(eot_rad)


def astronomical_equinox_nowruz_jdn(gregorian_year: int, longitude_deg: float) -> int:
    """Determine the JDN of 1 Farvardin/Hamal for a given meridian longitude.

    Evaluates whether the vernal equinox occurs before apparent solar noon
    (12:00 apparent solar time) at `longitude_deg` (e.g. 52.5 deg E for Tehran,
    69.1833 deg E for Kabul). If before apparent solar noon, that civil day is
    Nowruz; if at or after apparent solar noon, the next day is Nowruz.
    """
    jde = vernal_equinox_jde(gregorian_year)
    dt_sec = estimate_delta_t_seconds(gregorian_year + 0.22)
    jd_ut = jde - dt_sec / 86400.0
    eot_min = equation_of_time_minutes_march_equinox(jde)
    # Apparent solar time at longitude_deg in days from JDN midnight
    jd_apparent = jd_ut + (longitude_deg / 15.0 + eot_min / 60.0) / 24.0
    # JDN at 0h midnight of that local apparent date:
    z = math.floor(jd_apparent + 0.5)
    frac = (jd_apparent + 0.5) - z
    if frac >= 0.5:
        z += 1
    return int(z)


def borkowski_jalali_year_start_jdn(jy: int) -> int:
    """Compute the Julian Day Number of 1 Farvardin of Jalali year `jy` using Borkowski (1996).

    Validated across Jalali years 1..3178 (622..3800 CE).
    """
    gy = jy + 621
    leap_g = (gy // 4) - ((gy // 100 + 1) * 3 // 4) - 150
    bl = len(_BORKOWSKI_BREAKS)
    leap_j_acc = -14
    jp2 = _BORKOWSKI_BREAKS[0]
    jump2 = 0
    for j in range(1, bl):
        jm2 = _BORKOWSKI_BREAKS[j]
        jump2 = jm2 - jp2
        if jy < jm2:
            break
        leap_j_acc += (jump2 // 33) * 8 + (jump2 % 33) // 4
        jp2 = jm2
    n2 = jy - jp2
    leap_j_acc += (n2 // 33) * 8 + ((n2 % 33 + 3) // 4)
    if (jump2 % 33) == 4 and (jump2 - n2) == 4:
        leap_j_acc += 1
    march = 20 + leap_j_acc - leap_g
    return gregorian_to_jdn(gy, 3, 1) + (march - 1)


def solar_hijri_month_length(month: int, is_leap: bool) -> int:
    """Return days in a Solar Hijri month (1..12)."""
    if not (1 <= month <= 12):
        raise InvalidCalendarDateError(f"Invalid Solar Hijri month: {month}")
    if month <= 6:
        return 31
    if month <= 11:
        return 30
    return 30 if is_leap else 29


def solar_hijri_day_of_year(month: int, day: int, is_leap: bool) -> int:
    """Return 0-based day offset within the Solar Hijri year."""
    if not (1 <= month <= 12):
        raise InvalidCalendarDateError(f"Invalid Solar Hijri month: {month}")
    max_d = solar_hijri_month_length(month, is_leap)
    if not (1 <= day <= max_d):
        raise InvalidCalendarDateError(
            f"Invalid Solar Hijri day {day} for month {month} (max {max_d})."
        )
    return SOLAR_HIJRI_MONTH_OFFSETS[month - 1] + (day - 1)


def solar_hijri_month_day_from_offset(day_offset: int) -> tuple[int, int]:
    """Convert 0-based day-of-year offset (0..365) to 1-based (month, day)."""
    for idx in range(11, -1, -1):
        start = SOLAR_HIJRI_MONTH_OFFSETS[idx]
        if day_offset >= start:
            return idx + 1, (day_offset - start) + 1
    return 1, day_offset + 1
