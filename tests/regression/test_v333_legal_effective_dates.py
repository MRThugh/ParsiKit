"""
Regression tests for Fix A: Tajikistan legal effective-date accuracy
(effective_from reflects the first legally valid calendar year of annual occurrence,
not the law enactment year when enacted after that year's observance date).
"""

from __future__ import annotations

import unittest

from parsikit.calendar import CalendarEngine


class TestTajikistanLegalEffectiveDates(unittest.TestCase):
    def setUp(self) -> None:
        self.tj = CalendarEngine(country="TJ", locale="en")

    def test_enacted_after_annual_date_starts_following_year(self) -> None:
        # 1. Antimonopoly Organs Employees' Day (Jan 11):
        #    Enacted Feb 11, 2025 (Law No. 2146) -> Jan 11, 2025 had already passed;
        #    first valid occurrence is 2026-01-11.
        self.assertFalse(
            any(e.event_id == "tj.antimonopoly_day" for e in self.tj.get_events(2025, 1, 11))
        )
        self.assertFalse(
            any(e.event_id == "tj.antimonopoly_day" for e in self.tj.get_year_events(2025))
        )
        jan11_2026 = self.tj.get_events(2026, 1, 11)
        self.assertTrue(
            any(
                e.event_id == "tj.antimonopoly_day"
                and e.is_public_holiday
                and not e.is_non_working_day
                and "167602" in e.source_url
                for e in jan11_2026
            )
        )
        self.assertTrue(
            any(e.event_id == "tj.antimonopoly_day" for e in self.tj.get_events(2027, 1, 11))
        )

        # 2. Day of Innovation and Digital Technologies (Apr 21):
        #    Law No. 2182 signed May 14, 2025, entered into force May 16, 2025 ->
        #    Apr 21, 2025 predated enactment; first valid occurrence is 2026-04-21.
        self.assertFalse(
            any(
                e.event_id == "tj.innovation_digital_tech_day"
                for e in self.tj.get_events(2025, 4, 21)
            )
        )
        self.assertFalse(
            any(
                e.event_id == "tj.innovation_digital_tech_day"
                for e in self.tj.get_year_events(2025)
            )
        )
        apr21_2026 = self.tj.get_events(2026, 4, 21)
        self.assertTrue(
            any(
                e.event_id == "tj.innovation_digital_tech_day"
                and e.is_public_holiday
                and not e.is_non_working_day
                and "169262" in e.source_url
                for e in apr21_2026
            )
        )
        self.assertTrue(
            any(
                e.event_id == "tj.innovation_digital_tech_day"
                for e in self.tj.get_events(2027, 4, 21)
            )
        )

        # 3. Food Security Day (Jun 7):
        #    Law No. 2317 enacted Oct 21, 2026 -> Jun 7, 2026 had already passed;
        #    first valid occurrence is 2027-06-07.
        self.assertFalse(
            any(e.event_id == "tj.food_security_day" for e in self.tj.get_events(2025, 6, 7))
        )
        self.assertFalse(
            any(e.event_id == "tj.food_security_day" for e in self.tj.get_events(2026, 6, 7))
        )
        self.assertFalse(
            any(e.event_id == "tj.food_security_day" for e in self.tj.get_year_events(2026))
        )
        jun7_2027 = self.tj.get_events(2027, 6, 7)
        self.assertTrue(
            any(
                e.event_id == "tj.food_security_day"
                and e.is_public_holiday
                and not e.is_non_working_day
                and "174599" in e.source_url
                for e in jun7_2027
            )
        )

    def test_enacted_before_annual_date_and_remaining_2022_to_2026_amendments(self) -> None:
        # Enacted BEFORE the calendar date in the same year (valid starting that year)
        cases = (
            ("tj.justice_day", 4, 20, 2022),
            ("tj.penitentiary_service_day", 7, 26, 2022),
            ("tj.consumer_rights_day", 3, 15, 2023),
            ("tj.state_secrets_day", 5, 6, 2023),
            ("tj.parliament_day", 9, 26, 2023),
            ("tj.local_governance_day", 12, 1, 2023),
            ("tj.glaciers_day", 3, 21, 2025),
            ("tj.world_football_day", 5, 25, 2025),
            ("tj.tirgon", 7, 1, 2025),
            ("tj.civil_servant_day", 6, 23, 2026),
            ("tj.social_insurance_pension_day", 7, 1, 2026),
            ("tj.state_audit_day", 12, 12, 2026),
        )
        for event_id, month, day, start_year in cases:
            with self.subTest(event_id=event_id, start_year=start_year):
                before_events = self.tj.get_events(start_year - 1, month, day)
                self.assertFalse(
                    any(e.event_id == event_id for e in before_events),
                    f"{event_id} unexpectedly appeared in {start_year - 1}",
                )
                first_events = self.tj.get_events(start_year, month, day)
                self.assertTrue(
                    any(
                        e.event_id == event_id
                        and e.is_public_holiday
                        and not e.is_non_working_day
                        and e.source_url.startswith("https://")
                        for e in first_events
                    ),
                    f"{event_id} missing in effective_from year {start_year}",
                )

    def test_no_duplicate_ids_and_no_cross_country_leakage(self) -> None:
        for year in (2025, 2026, 2027):
            year_events = self.tj.get_year_events(year)
            seen_keys = [(e.event_id, e.date.as_tuple()) for e in year_events]
            self.assertEqual(len(seen_keys), len(set(seen_keys)))
            self.assertTrue(all(e.country == "TJ" for e in year_events))

        ir = CalendarEngine("IR")
        af = CalendarEngine("AF")
        self.assertFalse(any(e.event_id.startswith("tj.") for e in ir.get_year_events(1405)))
        self.assertFalse(any(e.event_id.startswith("tj.") for e in af.get_year_events(1405)))


if __name__ == "__main__":
    unittest.main()
