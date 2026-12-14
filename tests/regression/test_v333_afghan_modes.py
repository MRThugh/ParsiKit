"""
Regression tests for Fix D: Afghan Solar Hijri modes (`standard`, `kabul_astronomical`,
`arithmetic_33`), golden divergence years, and truthful accuracy documentation.
"""

from __future__ import annotations

import datetime
import unittest

from parsikit.calendar import CalendarEngine
from parsikit.calendar.systems import AfghanSolarHijriCalendar


class TestAfghanModesAndDocumentation(unittest.TestCase):
    def setUp(self) -> None:
        self.std = AfghanSolarHijriCalendar(mode="standard")
        self.kabul = AfghanSolarHijriCalendar(mode="kabul_astronomical")
        self.arith = AfghanSolarHijriCalendar(mode="arithmetic_33")

    def test_default_engine_remains_standard_for_backward_compatibility(self) -> None:
        eng = CalendarEngine("AF")
        self.assertEqual(eng.calendar_system.mode, "standard")
        self.assertEqual(eng.to_gregorian(1408, 1, 1), datetime.date(2029, 3, 20))

    def test_kabul_vs_standard_divergences_on_equinox_meridian_years(self) -> None:
        # Known boundary years where March equinox falls before noon at 52.5E (Tehran)
        # but at/after noon at 69.1833E (Kabul)
        expected_divergences = {
            1375: (datetime.date(1996, 3, 20), datetime.date(1996, 3, 21)),
            1379: (datetime.date(2000, 3, 20), datetime.date(2000, 3, 21)),
            1408: (datetime.date(2029, 3, 20), datetime.date(2029, 3, 21)),
        }
        for sh_year, (std_g, kabul_g) in expected_divergences.items():
            with self.subTest(sh_year=sh_year):
                self.assertEqual(self.std.to_gregorian(sh_year, 1, 1), std_g)
                self.assertEqual(self.kabul.to_gregorian(sh_year, 1, 1), kabul_g)
                self.assertEqual(self.arith.to_gregorian(sh_year, 1, 1), std_g)

        # Leap year shift in 1407 SH under Kabul meridian
        self.assertTrue(self.kabul.is_leap_year(1407))
        self.assertFalse(self.std.is_leap_year(1407))
        self.assertEqual(self.kabul.days_in_month(1407, 12), 30)
        self.assertEqual(self.std.days_in_month(1407, 12), 29)

        # Standard vs arithmetic_33 agree in 1403..1404 and diverge at 1503 SH (2124 CE)
        self.assertEqual(self.std.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertEqual(self.kabul.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertEqual(self.arith.to_gregorian(1403, 1, 1), datetime.date(2024, 3, 20))
        self.assertEqual(self.std.to_gregorian(1404, 1, 1), datetime.date(2025, 3, 21))
        self.assertEqual(self.std.to_gregorian(1503, 1, 1), datetime.date(2124, 3, 20))
        self.assertEqual(self.arith.to_gregorian(1503, 1, 1), datetime.date(2124, 3, 21))

    def test_truthful_accuracy_notes_across_modes_and_eras(self) -> None:
        std_note = self.std.accuracy_note(1404)
        self.assertIn("technical convention", std_note)
        self.assertIn("CLDR/ICU", std_note)
        self.assertNotIn("government decree", std_note.lower())

        kabul_note = self.kabul.accuracy_note(1408)
        self.assertIn("69.1833 deg E", kabul_note)
        self.assertIn("1375, 1379, and 1408 SH", kabul_note)
        self.assertNotIn("government decree", kabul_note.lower())

        arith_note = self.arith.accuracy_note(1404)
        self.assertIn("33-year arithmetic cycle approximation", arith_note)
        self.assertIn("1503 SH", arith_note)

        # Pre-1301 and pre-1336 historical notices remain accurate
        self.assertIn("1301 SH", self.std.accuracy_note(1295))
        self.assertIn("1336 SH", self.std.accuracy_note(1320))

        # Long-range Borkowski fallback (>1550)
        self.assertIn("Borkowski 1996", self.kabul.accuracy_note(1600))
        self.assertIn("Borkowski 1996", self.std.accuracy_note(1600))


if __name__ == "__main__":
    unittest.main()
