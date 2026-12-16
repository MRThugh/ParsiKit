"""
Integration tests verifying ParsiKit 3.3.3 subsystems work harmoniously alongside
all legacy v3.3.2 APIs.
"""

from __future__ import annotations

import datetime
import unittest

import parsikit
from parsikit import (
    CalendarEngine,
    extract_iranian_data,
    gregorian_to_jalali,
    jalali_to_gregorian,
)


class TestV333Integration(unittest.TestCase):
    def test_top_level_version_and_exports(self) -> None:
        self.assertEqual(parsikit.__version__, "3.3.4")
        ir = CalendarEngine("IR")
        self.assertEqual(ir.to_gregorian(1404, 1, 1), datetime.date(*jalali_to_gregorian(1404, 1, 1)))
        self.assertEqual(
            gregorian_to_jalali(2025, 3, 21),
            ir.from_gregorian(datetime.date(2025, 3, 21)).as_tuple(),
        )

    def test_isolated_execution_across_countries_and_extractor(self) -> None:
        # Simulate extracting customer identifiers alongside multi-country calendar scheduling
        note = "مشتری با موبایل ۰۹۱۲۳۴۵۶۷۸۹ و کارت ۶۰۳۷۹۹۱۱۲۲۳۳۴۴۵۵ برای تعطیلات نوروز ثبت شد."
        extracted = extract_iranian_data(note, mask=True)
        self.assertEqual(len(extracted), 2)

        ir = CalendarEngine("IR")
        af = CalendarEngine("AF")
        tj = CalendarEngine("TJ")

        self.assertTrue(ir.is_holiday(1404, 1, 1))
        self.assertTrue(af.is_holiday(1404, 1, 1))
        self.assertTrue(tj.is_holiday(2025, 3, 21))


if __name__ == "__main__":
    unittest.main()
