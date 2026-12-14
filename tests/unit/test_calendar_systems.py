"""
Unit tests for parsikit.calendar.systems (Iranian Solar Hijri, Afghan Solar Hijri,
Gregorian, and Islamic Lunar mathematical engines and astronomical accuracy).
"""

from __future__ import annotations

import datetime
import unittest

from parsikit.calendar.core import vernal_equinox_jde
from parsikit.calendar.exceptions import (
    InvalidCalendarDateError,
    UnsupportedDateRangeError,
)
from parsikit.calendar.localization import get_month_name
from parsikit.calendar.systems import (
    AfghanSolarHijriCalendar,
    GregorianCalendar,
    IranianSolarHijriCalendar,
    IslamicLunarCalendar,
)
from parsikit.datetime import gregorian_to_jalali, is_jalali_leap, jalali_to_gregorian


class TestGregorianCalendar(unittest.TestCase):
    def setUp(self) -> None:
        self.greg = GregorianCalendar()

    def test_leap_years_and_month_lengths(self) -> None:
        self.assertTrue(self.greg.is_leap_year(2000))
        self.assertFalse(self.greg.is_leap_year(1900))
        self.assertTrue(self.greg.is_leap_year(2024))
        self.assertFalse(self.greg.is_leap_year(2025))
        self.assertEqual(self.greg.days_in_month(2024, 2), 29)
        self.assertEqual(self.greg.days_in_month(2025, 2), 28)
        self.assertEqual(self.greg.days_in_year(2024), 366)
        self.assertEqual(self.greg.days_in_year(2025), 365)

    def test_roundtrip_and_invalid_dates(self) -> None:
        d = datetime.date(2025, 3, 21)
        cd = self.greg.from_gregorian(d)
        self.assertEqual((cd.year, cd.month, cd.day), (2025, 3, 21))
        self.assertEqual(self.greg.to_gregorian(2025, 3, 21), d)
        self.assertFalse(self.greg.is_valid_date(2025, 2, 29))
        with self.assertRaises(InvalidCalendarDateError):
            self.greg.to_gregorian(2025, 2, 29)
        with self.assertRaises(UnsupportedDateRangeError):
            self.greg.is_leap_year(10000)


class TestIranianSolarHijriCalendar(unittest.TestCase):
    def setUp(self) -> None:
        self.ir = IranianSolarHijriCalendar()

    def test_ut_ac_ir_reference_years_and_equinoxes(self) -> None:
        # Verified against University of Tehran Institute of Geophysics:
        # 1403 SH was a leap year (30 Esfand 1403 = 2025-03-20; equinox 2025 at 12:31:30 IRST after noon)
        # 1404 SH began 2025-03-21 (1 Farvardin 1404)
        self.assertTrue(self.ir.is_leap_year(1403))
        self.assertFalse(self.ir.is_leap_year(1402))
        self.assertFalse(self.ir.is_leap_year(1404))
        self.assertEqual(self.ir.days_in_year(1403), 366)
        self.assertEqual(self.ir.days_in_month(1403, 12), 30)
        self.assertEqual(self.ir.days_in_month(1404, 12), 29)

        self.assertEqual(self.ir.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertEqual(self.ir.to_gregorian(1403, 12, 30), datetime.date(2025, 3, 20))
        self.assertEqual(self.ir.to_gregorian(1404, 1, 1), datetime.date(2025, 3, 21))
        self.assertEqual(self.ir.to_gregorian(1405, 1, 1), datetime.date(2026, 3, 21))

    def test_legacy_datetime_parity_over_modern_window(self) -> None:
        # Verify 100% parity with parsikit.datetime across 1300..1500 SH
        for jy in range(1300, 1501):
            self.assertEqual(self.ir.is_leap_year(jy), is_jalali_leap(jy))
            self.assertEqual(self.ir.to_gregorian(jy, 1, 1), datetime.date(*jalali_to_gregorian(jy, 1, 1)))
            gy, gm, gd = jalali_to_gregorian(jy, 1, 1)
            self.assertEqual(gregorian_to_jalali(gy, gm, gd), (jy, 1, 1))

    def test_day_by_day_roundtrip_across_leap_boundary(self) -> None:
        start = datetime.date(2024, 3, 15)
        for offset in range(400):
            g = start + datetime.timedelta(days=offset)
            cd = self.ir.from_gregorian(g)
            self.assertEqual(self.ir.to_gregorian(cd.year, cd.month, cd.day), g)

    def test_accuracy_notes_and_range_errors(self) -> None:
        self.assertIn("Astronomically validated", self.ir.accuracy_note(1404))
        self.assertIn("approximation", self.ir.accuracy_note(1700))
        self.assertIn("approximation", self.ir.accuracy_note(900))
        with self.assertRaises(UnsupportedDateRangeError):
            self.ir.validate_year_range(0)
        with self.assertRaises(UnsupportedDateRangeError):
            self.ir.validate_year_range(3001)
        with self.assertRaises(InvalidCalendarDateError):
            self.ir.to_gregorian(1404, 12, 30)

    def test_equinox_computation_stability(self) -> None:
        jd_2025 = vernal_equinox_jde(2025)
        self.assertGreater(jd_2025, 2460754.5)
        self.assertLess(jd_2025, 2460755.5)


class TestAfghanSolarHijriCalendar(unittest.TestCase):
    def test_standard_vs_kabul_astronomical_divergence(self) -> None:
        std = AfghanSolarHijriCalendar(mode="standard")
        kabul = AfghanSolarHijriCalendar(mode="kabul_astronomical")

        # 1403-1404 match
        self.assertEqual(std.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertEqual(kabul.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertEqual(std.to_gregorian(1404, 1, 1), datetime.date(2025, 3, 21))
        self.assertEqual(kabul.to_gregorian(1404, 1, 1), datetime.date(2025, 3, 21))

        # 1408 SH (2029 equinox ~08:01 UT): before solar noon in Tehran, after noon in Kabul!
        self.assertEqual(std.to_gregorian(1408, 1, 1), datetime.date(2029, 3, 20))
        self.assertEqual(kabul.to_gregorian(1408, 1, 1), datetime.date(2029, 3, 21))
        self.assertTrue(kabul.is_leap_year(1407))
        self.assertFalse(std.is_leap_year(1407))

    def test_afghan_month_names_dari_and_pashto(self) -> None:
        self.assertEqual(get_month_name("afghan_solar_hijri", 1, "fa-AF"), "حمل")
        self.assertEqual(get_month_name("afghan_solar_hijri", 5, "fa-AF"), "اسد")
        self.assertEqual(get_month_name("afghan_solar_hijri", 1, "ps-AF"), "وری")
        self.assertEqual(get_month_name("afghan_solar_hijri", 5, "ps-AF"), "زمری")

    def test_arithmetic_33_and_accuracy_notes(self) -> None:
        arith = AfghanSolarHijriCalendar(mode="arithmetic_33")
        self.assertEqual(arith.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertIn("1301 SH", arith.accuracy_note(1290))
        self.assertIn("1336 SH", arith.accuracy_note(1320))
        with self.assertRaises(InvalidCalendarDateError):
            AfghanSolarHijriCalendar(mode="unknown")  # type: ignore[arg-type]


class TestIslamicLunarCalendar(unittest.TestCase):
    def test_lunar_roundtrip_and_disclaimers(self) -> None:
        civil = IslamicLunarCalendar("tabular_civil")
        kuwaiti = IslamicLunarCalendar("tabular_kuwaiti")

        self.assertEqual(civil.days_in_year(1445), 355 if civil.is_leap_year(1445) else 354)
        self.assertEqual(civil.days_in_month(1446, 1), 30)
        self.assertEqual(civil.days_in_month(1446, 2), 29)

        g = civil.to_gregorian(1446, 10, 1)
        cd = civil.from_gregorian(g)
        self.assertEqual((cd.year, cd.month, cd.day), (1446, 10, 1))
        self.assertIn("Mathematical tabular Islamic lunar estimate", civil.accuracy_note(1446))
        self.assertNotEqual(kuwaiti.to_gregorian(1446, 10, 1), datetime.date(1900, 1, 1))


if __name__ == "__main__":
    unittest.main()
