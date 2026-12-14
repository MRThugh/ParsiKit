"""
Regression tests for Fix C: Iranian Solar Hijri long-range accuracy validation
using independently derived astronomical/Borkowski boundary vectors and truthful
accuracy_note() scoping.
"""

from __future__ import annotations

import datetime
import unittest

from parsikit.calendar.systems import IranianSolarHijriCalendar


# Independent golden boundary fixtures:
# (solar_hijri_year, expected_1_farvardin_gregorian, expected_is_leap)
# Sources:
# - 1178..1249 SH & 1551..1633 SH: Borkowski (1996) break-year table (-61..3178 SH)
# - 1300..1500 SH: University of Tehran Institute of Geophysics / calendar.ut.ac.ir
# - 1503 SH: Meeus Ch. 27 vernal equinox + Espenak-Meeus Delta-T at Tehran 52.5 deg E
_INDEPENDENT_IRAN_BOUNDARIES: tuple[tuple[int, datetime.date, bool], ...] = (
    (1178, datetime.date(1799, 3, 21), False),
    (1249, datetime.date(1870, 3, 21), False),
    (1250, datetime.date(1871, 3, 21), False),
    (1300, datetime.date(1921, 3, 21), True),
    (1304, datetime.date(1925, 3, 21), True),
    (1357, datetime.date(1978, 3, 21), False),
    (1375, datetime.date(1996, 3, 20), True),
    (1379, datetime.date(2000, 3, 20), True),
    (1400, datetime.date(2021, 3, 21), False),
    (1402, datetime.date(2023, 3, 21), False),
    (1403, datetime.date(2024, 3, 20), True),
    (1404, datetime.date(2025, 3, 21), False),
    (1405, datetime.date(2026, 3, 21), False),
    (1408, datetime.date(2029, 3, 20), True),
    (1500, datetime.date(2121, 3, 21), False),
    (1503, datetime.date(2124, 3, 20), True),
    (1550, datetime.date(2171, 3, 21), False),
    (1551, datetime.date(2172, 3, 20), False),
    (1602, datetime.date(2223, 3, 22), False),
    (1633, datetime.date(2254, 3, 21), False),
    (1634, datetime.date(2255, 3, 21), False),
)


class TestIranianLongRangeAccuracy(unittest.TestCase):
    def setUp(self) -> None:
        self.ir = IranianSolarHijriCalendar()

    def test_independent_boundary_dates_and_year_transitions(self) -> None:
        for sh_year, expected_nowruz, expected_leap in _INDEPENDENT_IRAN_BOUNDARIES:
            with self.subTest(sh_year=sh_year):
                self.assertEqual(self.ir.to_gregorian(sh_year, 1, 1), expected_nowruz)
                self.assertEqual(self.ir.is_leap_year(sh_year), expected_leap)
                cd = self.ir.from_gregorian(expected_nowruz)
                self.assertEqual(cd.as_tuple(), (sh_year, 1, 1))

                last_month_days = 30 if expected_leap else 29
                self.assertEqual(self.ir.days_in_month(sh_year, 12), last_month_days)
                next_nowruz = self.ir.to_gregorian(sh_year + 1, 1, 1)
                expected_end = next_nowruz - datetime.timedelta(days=1)
                self.assertEqual(self.ir.to_gregorian(sh_year, 12, last_month_days), expected_end)

    def test_1403_leap_vs_1404_non_leap_transition(self) -> None:
        self.assertEqual(self.ir.to_gregorian(1403, 12, 29), datetime.date(2025, 3, 19))
        self.assertEqual(self.ir.to_gregorian(1403, 12, 30), datetime.date(2025, 3, 20))
        self.assertEqual(self.ir.to_gregorian(1404, 1, 1), datetime.date(2025, 3, 21))
        self.assertFalse(self.ir.is_valid_date(1404, 12, 30))

    def test_accuracy_notes_distinguish_ut_direct_and_borkowski_truthfully(self) -> None:
        # 1300..1500 SH: UT-validated direct equinox window
        for y in (1300, 1404, 1500):
            note = self.ir.accuracy_note(y)
            self.assertIn("Astronomically validated", note)
            self.assertIn("University of Tehran", note)
            self.assertIn("1300-1500 SH", note)

        # 1250..1299 and 1501..1550 SH: direct Meeus calculation, NOT claimed UT-validated
        for y in (1250, 1299, 1503, 1550):
            note = self.ir.accuracy_note(y)
            self.assertIn("Direct Meeus Ch. 27", note)
            self.assertNotIn("Astronomically validated", note)
            self.assertIn("Delta-T", note)

        # 1178..1249 and 1551..1633 SH: Borkowski (1996), NOT claimed Astronomically validated
        for y in (1178, 1249, 1551, 1602, 1633):
            note = self.ir.accuracy_note(y)
            self.assertIn("Borkowski (1996)", note)
            self.assertNotIn("Astronomically validated", note)
            self.assertIn("1602 SH", note)

        # Outside 1178..1633 SH: long-range approximation
        for y in (900, 1177, 1634, 2500):
            note = self.ir.accuracy_note(y)
            self.assertIn("approximation", note)
            self.assertNotIn("Astronomically validated", note)


if __name__ == "__main__":
    unittest.main()
