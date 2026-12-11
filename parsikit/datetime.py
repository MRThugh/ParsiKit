"""
parsikit.datetime
~~~~~~~~~~~~~~~~~
Zero-dependency, high-precision astronomical date conversion utilities 
between Gregorian and Jalali (Shamsi) calendars.
"""

from __future__ import annotations
import datetime
from parsikit.cache import memoize

_JALALI_MONTH_NAMES = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
]


@memoize(maxsize=4096)
def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """Convert a Gregorian date (Year, Month, Day) to Jalali (Shamsi) date."""
    if not (1 <= gm <= 12):
        raise ValueError(f"Invalid Gregorian month {gm}. Month must be between 1 and 12.")
    if not (1 <= gd <= 31):
        raise ValueError(f"Invalid Gregorian day {gd}. Day must be between 1 and 31.")

    if (gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0):
        leap = 1
    else:
        leap = 0

    g_month_days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if gd > g_month_days[gm - 1]:
        raise ValueError(
            f"Invalid Gregorian day {gd} for month {gm} of year {gy} (max {g_month_days[gm - 1]})."
        )

    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    
    gy2 = gy - 1600
    gm2 = gm - 1
    gd2 = gd - 1
    
    g_day_no = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
    
    for i in range(gm2):
        g_day_no += g_d_m[i + 1] - g_d_m[i]
    if gm2 > 1 and leap:
        g_day_no += 1
    g_day_no += gd2
    
    j_day_no = g_day_no - 79
    
    j_np = j_day_no // 12053
    j_day_no %= 12053
    
    jy = 979 + 33 * j_np + 4 * (j_day_no // 1461)
    j_day_no %= 1461
    
    if j_day_no >= 366:
        jy += (j_day_no - 1) // 365
        j_day_no = (j_day_no - 1) % 365
        
    for i in range(11):
        if j_day_no < (31 if i < 6 else 30):
            jm = i + 1
            jd = j_day_no + 1
            return jy, jm, jd
        j_day_no -= 31 if i < 6 else 30
    jm = 12
    jd = j_day_no + 1
    return jy, jm, jd


@memoize(maxsize=4096)
def jalali_to_gregorian(jy: int, jm: int, jd: int) -> tuple[int, int, int]:
    """Convert a Jalali (Shamsi) date (Year, Month, Day) to Gregorian date."""
    if not (1 <= jm <= 12):
        raise ValueError(f"Invalid Jalali month {jm}. Month must be between 1 and 12.")
    if not (1 <= jd <= 31):
        raise ValueError(f"Invalid Jalali day {jd}. Day must be between 1 and 31.")
    max_jd = 31 if jm <= 6 else (30 if jm <= 11 or is_jalali_leap(jy) else 29)
    if jd > max_jd:
        raise ValueError(
            f"Invalid Jalali day {jd} for month {jm} of year {jy} (max {max_jd})."
        )

    jy2 = jy - 979
    jm2 = jm - 1
    jd2 = jd - 1
    
    j_day_no = 365 * jy2 + (jy2 // 33) * 8 + (jy2 % 33 + 3) // 4
    for i in range(jm2):
        j_day_no += 31 if i < 6 else 30
    j_day_no += jd2
    
    g_day_no = j_day_no + 79
    
    gy = 1600 + 400 * (g_day_no // 146097)
    g_day_no %= 146097
    
    leap = 1
    if g_day_no >= 36525:
        g_day_no -= 1
        gy += 100 * (g_day_no // 36524)
        g_day_no %= 36524
        if g_day_no >= 365:
            g_day_no += 1
        else:
            leap = 0
            
    gy += 4 * (g_day_no // 1461)
    g_day_no %= 1461
    
    if g_day_no >= 366:
        leap = 0
        g_day_no -= 1
        gy += g_day_no // 365
        g_day_no %= 365
        
    g_d_m = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if leap:
        g_d_m[2] = 29
        
    for i in range(12):
        if g_day_no < g_d_m[i + 1]:
            gm = i + 1
            gd = g_day_no + 1
            return gy, gm, gd
        g_day_no -= g_d_m[i + 1]
    return gy, 12, 31


def format_jalali(
    jy: int, jm: int, jd: int, 
    pattern: str = "YYYY/MM/DD", 
    *, 
    persian_digits: bool = False
) -> str:
    """Format a Jalali date into a readable string pattern (e.g., YYYY/MM/DD, YYYY-MM-DD)."""
    y_str = str(jy).zfill(4)
    m_str = str(jm).zfill(2)
    d_str = str(jd).zfill(2)
    res = pattern.replace("YYYY", y_str).replace("MM", m_str).replace("DD", d_str)
    if persian_digits:
        from parsikit.number import english_to_persian
        res = english_to_persian(res)
    return res


def get_jalali_month_name(month: int) -> str:
    """Get the Persian name of a Jalali month (1 to 12)."""
    if not (1 <= month <= 12):
        raise ValueError("Month must be between 1 and 12.")
    return _JALALI_MONTH_NAMES[month - 1]


def is_jalali_leap(jy: int) -> bool:
    """Determine if a Jalali year is a leap (Kabiseh) year.
    
    Uses the astronomical 33-year cycle algorithm consistent with `jalali_to_gregorian`.
    A Jalali leap year contains 366 days (with 30 days in Esfand).
    """
    jy2 = jy - 979
    d1 = 365 * jy2 + (jy2 // 33) * 8 + (jy2 % 33 + 3) // 4
    jy3 = jy2 + 1
    d2 = 365 * jy3 + (jy3 // 33) * 8 + (jy3 % 33 + 3) // 4
    return (d2 - d1) == 366


def humanize_relative_time(
    dt_or_seconds: datetime.datetime | float,
    reference: datetime.datetime | None = None,
) -> str:
    """Convert a datetime or a timestamp into a friendly human-readable relative time string in Persian.
    
    E.g. "۳ دقیقه پیش", "دیروز", "۱ سال قبل", "فردا", "هم‌اکنون".
    """
    from parsikit.number import english_to_persian

    if isinstance(dt_or_seconds, (int, float)):
        dt = datetime.datetime.fromtimestamp(dt_or_seconds)
    else:
        dt = dt_or_seconds

    if reference is None:
        if dt.tzinfo is not None and dt.tzinfo.utcoffset(dt) is not None:
            reference = datetime.datetime.now(tz=dt.tzinfo)
        else:
            reference = datetime.datetime.now()

    diff = reference - dt
    seconds = diff.total_seconds()
    is_past = seconds >= 0
    abs_seconds = abs(seconds)

    if abs_seconds < 10:
        return "هم‌اکنون" if is_past else "چند ثانیه بعد"
    elif abs_seconds < 60:
        val = int(abs_seconds)
        val_fa = english_to_persian(str(val))
        suffix = "پیش" if is_past else "بعد"
        return f"{val_fa} ثانیه {suffix}"
    elif abs_seconds < 3600:
        val = int(abs_seconds // 60)
        val_fa = english_to_persian(str(val))
        suffix = "پیش" if is_past else "بعد"
        return f"{val_fa} دقیقه {suffix}"
    elif abs_seconds < 86400:
        val = int(abs_seconds // 3600)
        val_fa = english_to_persian(str(val))
        suffix = "پیش" if is_past else "بعد"
        if val == 1:
            return "۱ ساعت پیش" if is_past else "۱ ساعت بعد"
        return f"{val_fa} ساعت {suffix}"
    elif abs_seconds < 172800:
        if is_past:
            return "دیروز"
        return "فردا"
    elif abs_seconds < 2592000:
        val = int(abs_seconds // 86400)
        val_fa = english_to_persian(str(val))
        suffix = "پیش" if is_past else "بعد"
        return f"{val_fa} روز {suffix}"
    elif abs_seconds < 31104000:
        val = int(abs_seconds // 2592000)
        val_fa = english_to_persian(str(val))
        suffix = "پیش" if is_past else "بعد"
        if val == 1:
            return "۱ ماه پیش" if is_past else "۱ ماه بعد"
        return f"{val_fa} ماه {suffix}"
    else:
        val = int(abs_seconds // 31104000)
        val_fa = english_to_persian(str(val))
        suffix = "قبل" if is_past else "بعد"
        if val == 1:
            return "۱ سال قبل" if is_past else "۱ سال بعد"
        return f"{val_fa} سال {suffix}"