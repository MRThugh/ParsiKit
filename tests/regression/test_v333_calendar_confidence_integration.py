"""
Integration regression tests verifying cross-country cache isolation,
legacy parsikit.datetime & extraction parity, TJ workday transfers combined
with estimated-event filtering, and full dataset validation.
"""

from __future__ import annotations

import datetime
import unittest

from parsikit.calendar import (
    CalendarEngine,
    EventStatus,
    get_default_repository,
)
from parsikit.datetime import gregorian_to_jalali, jalali_to_gregorian
from parsikit.extraction import extract_iranian_data


class TestCalendarConfidenceIntegration(unittest.TestCase):
    def test_cross_country_mode_locale_and_confidence_cache_isolation(self) -> None:
        CalendarEngine.clear_cache()

        ir = CalendarEngine("IR")
        af_std = CalendarEngine("AF", afghan_mode="standard")
        af_kabul = CalendarEngine("AF", afghan_mode="kabul_astronomical", locale="ps-AF")
        tj = CalendarEngine("TJ")

        # Iran 1405-12-19: estimated second Eid al-Fitr
        self.assertFalse(ir.is_holiday(1405, 12, 19))
        self.assertTrue(ir.is_holiday(1405, 12, 19, include_estimated=True))

        # Afghan 1408 divergence stays strictly isolated by mode in cache
        self.assertEqual(af_std.to_gregorian(1408, 1, 1), datetime.date(2029, 3, 20))
        self.assertEqual(af_kabul.to_gregorian(1408, 1, 1), datetime.date(2029, 3, 21))
        self.assertEqual(
            [e.date.gregorian_date for e in af_std.get_events(1408, 1, 1)],
            [datetime.date(2029, 3, 20)],
        )
        self.assertEqual(
            [e.date.gregorian_date for e in af_kabul.get_events(1408, 1, 1)],
            [datetime.date(2029, 3, 21)],
        )

        # Tajikistan 2026 workday transfers remain unaffected by estimated lunar flags
        self.assertTrue(tj.is_non_working_day(2026, 1, 2, include_estimated=False))
        self.assertTrue(tj.is_non_working_day(2026, 1, 2, include_estimated=True))
        self.assertFalse(tj.is_non_working_day(2026, 1, 10, include_estimated=False))
        self.assertFalse(tj.is_non_working_day(2026, 1, 10, include_estimated=True))

        # Built-in dataset validator passes with zero issues
        report = get_default_repository().validate_all_datasets(raise_on_error=True)
        self.assertTrue(report.is_valid)
        self.assertEqual(report.issues, ())

        # Future unoverridden TJ lunar holidays (e.g. 2030) follow confirmed vs estimated rules
        tj_2030_lunar = [
            e for e in tj.get_year_events(2030) if e.event_id in ("tj.idi_ramazon", "tj.idi_qurbon")
        ]
        self.assertEqual(len(tj_2030_lunar), 2)
        self.assertTrue(all(e.status == EventStatus.ESTIMATED for e in tj_2030_lunar))
        for ev in tj_2030_lunar:
            self.assertFalse(tj.is_holiday(ev.date.year, ev.date.month, ev.date.day))
            self.assertTrue(
                tj.is_holiday(ev.date.year, ev.date.month, ev.date.day, include_estimated=True)
            )

    def test_legacy_datetime_and_extraction_unaffected(self) -> None:
        self.assertEqual(jalali_to_gregorian(1404, 1, 1), (2025, 3, 21))
        self.assertEqual(gregorian_to_jalali(2026, 3, 21), (1405, 1, 1))
        matches = extract_iranian_data("شماره تماس 09123456789 و کد پستی 11365-13375")
        self.assertEqual({m.type for m in matches}, {"mobile", "postal_code"})


if __name__ == "__main__":
    unittest.main()
