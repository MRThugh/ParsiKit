"""
Regression tests for Fixes B, E, and F:
- Estimated and provisional lunar event confidence semantics (`include_estimated=False` default)
- Non-working-day precedence (explicit working override > rest override > weekend > confirmed holiday > optional estimated holiday)
- O(1) YearEventIndex cache safety with separate confirmed vs estimated day sets
"""

from __future__ import annotations

import datetime
import unittest

from parsikit.calendar import (
    CalendarEngine,
    EventStatus,
    WorkdayOverride,
)
from parsikit.calendar.events.repository import (
    validate_events_payload,
    validate_workdays_payload,
)


def _make_engine(events: list[dict], workdays: list[dict] | None = None, country: str = "IR") -> CalendarEngine:
    cal_sys = "gregorian" if country == "TJ" else (
        "afghan_solar_hijri" if country == "AF" else "iranian_solar_hijri"
    )
    events_payload = {
        "schema_version": "1.0.0",
        "country": country,
        "events": [
            {
                "calendar_system": cal_sys,
                "country": country,
                "localized_titles": {"en": ev["title"]},
                "source": "Synthetic Confidence Spec",
                "source_url": "https://example.org",
                **ev,
            }
            for ev in events
        ],
    }
    parsed_events, ev_issues = validate_events_payload(events_payload, expected_country=country)
    assert not ev_issues, ev_issues

    parsed_workdays = ()
    if workdays:
        wd_payload = {
            "schema_version": "1.0.0",
            "country": country,
            "workdays": [
                {
                    "country": country,
                    "source": "Synthetic Workday Spec",
                    "source_url": "https://example.org",
                    **wd,
                }
                for wd in workdays
            ],
        }
        parsed_workdays, wd_issues = validate_workdays_payload(wd_payload, expected_country=country)
        assert not wd_issues, wd_issues

    class SyntheticRepo:
        def load_events(self, c: str):
            return parsed_events

        def load_overrides(self, c: str):
            return ()

        def load_workday_overrides(self, c: str):
            return parsed_workdays

    return CalendarEngine(country=country, locale="en", repository=SyntheticRepo())


class TestSyntheticConfidenceAndPrecedence(unittest.TestCase):
    def test_scenario_1_estimated_holiday_on_weekday(self) -> None:
        # 1404-06-09 = 2025-08-31 (Sunday, weekday in IR)
        eng = _make_engine([
            {
                "id": "ir.est_weekday",
                "title": "Estimated Weekday Holiday",
                "category": "religious",
                "date_rule": {
                    "rule_type": "fixed_date",
                    "calendar_system": "iranian_solar_hijri",
                    "month": 6,
                    "day": 9,
                },
                "is_public_holiday": True,
                "is_non_working_day": True,
                "is_cultural_observance": False,
                "status": "estimated",
            }
        ])
        self.assertFalse(eng.is_holiday(1404, 6, 9))
        self.assertFalse(eng.is_non_working_day(1404, 6, 9))
        self.assertTrue(eng.is_holiday(1404, 6, 9, include_estimated=True))
        self.assertTrue(eng.is_non_working_day(1404, 6, 9, include_estimated=True))

        # get_events preserves raw event with original ESTIMATED status unless holidays_only/non_working_only filters it
        raw_day = eng.get_events(1404, 6, 9)
        self.assertEqual(len(raw_day), 1)
        self.assertEqual(raw_day[0].status, EventStatus.ESTIMATED)
        self.assertEqual(eng.get_events(1404, 6, 9, holidays_only=True), ())
        self.assertEqual(len(eng.get_events(1404, 6, 9, holidays_only=True, include_estimated=True)), 1)
        self.assertEqual(eng.get_holidays(1404), ())
        self.assertEqual(len(eng.get_holidays(1404, include_estimated=True)), 1)

        # Workday count excludes estimated holiday by default, includes it when include_estimated=True
        self.assertEqual(eng.count_workdays((1404, 6, 9), (1404, 6, 9)), 1)
        self.assertEqual(eng.count_workdays((1404, 6, 9), (1404, 6, 9), include_estimated=True), 0)

    def test_scenario_2_estimated_holiday_on_weekend(self) -> None:
        # 1404-01-01 = 2025-03-21 (Friday, official weekend in IR)
        eng = _make_engine([
            {
                "id": "ir.est_friday",
                "title": "Estimated Friday Holiday",
                "category": "religious",
                "date_rule": {
                    "rule_type": "fixed_date",
                    "calendar_system": "iranian_solar_hijri",
                    "month": 1,
                    "day": 1,
                },
                "is_public_holiday": True,
                "is_non_working_day": True,
                "is_cultural_observance": False,
                "status": "estimated",
            }
        ])
        self.assertFalse(eng.is_holiday(1404, 1, 1))
        self.assertTrue(eng.is_holiday(1404, 1, 1, include_estimated=True))
        # Friday is already a weekend -> non-working regardless
        self.assertTrue(eng.is_non_working_day(1404, 1, 1))
        self.assertFalse(eng.is_non_working_day(1404, 1, 1, include_weekends=False))
        self.assertTrue(eng.is_non_working_day(1404, 1, 1, include_weekends=False, include_estimated=True))

    def test_scenario_3_provisional_holiday(self) -> None:
        eng = _make_engine([
            {
                "id": "ir.prov_holiday",
                "title": "Provisional Holiday",
                "category": "religious",
                "date_rule": {
                    "rule_type": "fixed_date",
                    "calendar_system": "iranian_solar_hijri",
                    "month": 6,
                    "day": 10,
                },
                "is_public_holiday": True,
                "is_non_working_day": True,
                "is_cultural_observance": False,
                "status": "provisional",
            }
        ])
        self.assertFalse(eng.is_holiday(1404, 6, 10))
        self.assertFalse(eng.is_non_working_day(1404, 6, 10))
        self.assertTrue(eng.is_holiday(1404, 6, 10, include_estimated=True))
        self.assertTrue(eng.is_non_working_day(1404, 6, 10, include_estimated=True))

    def test_scenario_4_official_and_calculated_solar_events(self) -> None:
        eng = _make_engine([
            {
                "id": "ir.official_hol",
                "title": "Official Holiday",
                "category": "national",
                "date_rule": {
                    "rule_type": "fixed_date",
                    "calendar_system": "iranian_solar_hijri",
                    "month": 6,
                    "day": 11,
                },
                "is_public_holiday": True,
                "is_non_working_day": True,
                "is_cultural_observance": False,
                "status": "official",
            },
            {
                "id": "ir.calculated_hol",
                "title": "Calculated Solar Holiday",
                "category": "persian",
                "date_rule": {
                    "rule_type": "fixed_date",
                    "calendar_system": "iranian_solar_hijri",
                    "month": 6,
                    "day": 12,
                },
                "is_public_holiday": True,
                "is_non_working_day": True,
                "is_cultural_observance": True,
                "status": "calculated",
            },
        ])
        self.assertTrue(eng.is_holiday(1404, 6, 11))
        self.assertTrue(eng.is_non_working_day(1404, 6, 11))
        self.assertTrue(eng.is_holiday(1404, 6, 12))
        self.assertTrue(eng.is_non_working_day(1404, 6, 12))

    def test_scenario_5_official_and_estimated_sharing_same_date(self) -> None:
        # Official working-day holiday (non_working=False) + Estimated non-working holiday (non_working=True)
        eng = _make_engine(
            [
                {
                    "id": "tj.official_working_hol",
                    "title": "Official Working Holiday",
                    "category": "national",
                    "date_rule": {
                        "rule_type": "fixed_date",
                        "calendar_system": "gregorian",
                        "month": 6,
                        "day": 10,  # Tuesday 2025
                    },
                    "is_public_holiday": True,
                    "is_non_working_day": False,
                    "is_cultural_observance": False,
                    "status": "official",
                },
                {
                    "id": "tj.est_non_working_hol",
                    "title": "Estimated Religious Holiday",
                    "category": "religious",
                    "date_rule": {
                        "rule_type": "fixed_date",
                        "calendar_system": "gregorian",
                        "month": 6,
                        "day": 10,
                    },
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "is_cultural_observance": False,
                    "status": "estimated",
                },
            ],
            country="TJ",
        )
        # Confirmed holiday exists, confirmed non-working does NOT -> is_holiday=True, is_non_working_day=False by default!
        self.assertTrue(eng.is_holiday(2025, 6, 10))
        self.assertFalse(eng.is_non_working_day(2025, 6, 10))
        # When include_estimated=True, estimated non-working holiday turns it non-working
        self.assertTrue(eng.is_non_working_day(2025, 6, 10, include_estimated=True))
        # get_holidays(include_estimated=False) returns ONLY the confirmed one, NOT the estimated one
        self.assertEqual([e.event_id for e in eng.get_holidays(2025, 6)], ["tj.official_working_hol"])
        self.assertEqual(len(eng.get_holidays(2025, 6, include_estimated=True)), 2)

    def test_scenario_6_and_7_workday_override_precedence(self) -> None:
        # 2026-01-06 Tuesday (explicitly forced WORKING), 2026-01-07 Wednesday (explicitly forced REST)
        eng = _make_engine(
            [
                {
                    "id": "tj.est_on_forced_workday",
                    "title": "Estimated On Forced Workday",
                    "category": "religious",
                    "date_rule": {
                        "rule_type": "fixed_date",
                        "calendar_system": "gregorian",
                        "month": 1,
                        "day": 6,
                    },
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "is_cultural_observance": False,
                    "status": "estimated",
                },
                {
                    "id": "tj.est_on_forced_rest",
                    "title": "Estimated On Forced Rest",
                    "category": "religious",
                    "date_rule": {
                        "rule_type": "fixed_date",
                        "calendar_system": "gregorian",
                        "month": 1,
                        "day": 7,
                    },
                    "is_public_holiday": False,
                    "is_non_working_day": False,
                    "is_cultural_observance": True,
                    "status": "estimated",
                },
            ],
            workdays=[
                {
                    "id": "tj.wd.force_work",
                    "year": 2026,
                    "month": 1,
                    "day": 6,
                    "is_non_working_day": False,
                },
                {
                    "id": "tj.wd.force_rest",
                    "year": 2026,
                    "month": 1,
                    "day": 7,
                    "is_non_working_day": True,
                },
            ],
            country="TJ",
        )
        # Explicit working-day override wins even when include_estimated=True!
        self.assertFalse(eng.is_non_working_day(2026, 1, 6, include_estimated=False))
        self.assertFalse(eng.is_non_working_day(2026, 1, 6, include_estimated=True))
        # Explicit rest-day override wins over ordinary working weekday and non-holiday event!
        self.assertTrue(eng.is_non_working_day(2026, 1, 7, include_estimated=False))
        self.assertTrue(eng.is_non_working_day(2026, 1, 7, include_estimated=True))


class TestRealDatasetsConfidenceBehavior(unittest.TestCase):
    def test_iran_1405_and_1415_estimated_vs_official_across_all_methods(self) -> None:
        CalendarEngine.clear_cache()
        ir = CalendarEngine("IR", locale="en")

        # 1405-12-19 (2027-03-10 Wed) is the SECOND Eid al-Fitr in 1405 SH -> status=ESTIMATED
        raw_12_19 = ir.get_events(1405, 12, 19)
        self.assertEqual(len(raw_12_19), 1)
        self.assertEqual(raw_12_19[0].event_id, "ir.eid_al_fitr")
        self.assertEqual(raw_12_19[0].status, EventStatus.ESTIMATED)
        self.assertEqual(raw_12_19[0].resolution_source, "provisional_estimate")

        # Default confirmed-only behavior excludes 1405-12-19 from holiday/non-working status
        self.assertFalse(ir.is_holiday(1405, 12, 19))
        self.assertFalse(ir.is_non_working_day(1405, 12, 19))
        self.assertTrue(ir.is_holiday(1405, 12, 19, include_estimated=True))
        self.assertTrue(ir.is_non_working_day(1405, 12, 19, include_estimated=True))

        # Meanwhile 1405-01-01 (First Eid al-Fitr) & 1405-04-03 (Tasua) ARE OFFICIAL
        self.assertTrue(ir.is_holiday(1405, 1, 1))
        self.assertTrue(ir.is_non_working_day(1405, 1, 1))
        self.assertTrue(ir.is_holiday(1405, 4, 3))
        self.assertTrue(ir.is_non_working_day(1405, 4, 3))

        # Check all query methods consistently propagate include_estimated
        sum_default = ir.get_day_summary(1405, 12, 19)
        sum_est = ir.get_day_summary(1405, 12, 19, include_estimated=True)
        self.assertFalse(sum_default.is_holiday)
        self.assertFalse(sum_default.is_non_working_day)
        self.assertEqual(len(sum_default.events), 1)  # raw event still attached for visibility
        self.assertTrue(sum_est.is_holiday)
        self.assertTrue(sum_est.is_non_working_day)

        month_default = {d.date.day: d for d in ir.get_month(1405, 12).days}
        month_est = {d.date.day: d for d in ir.get_month(1405, 12, include_estimated=True).days}
        self.assertFalse(month_default[19].is_holiday)
        self.assertTrue(month_est[19].is_holiday)

        grid_default = [
            cell
            for row in ir.get_month_grid(1405, 12).weeks
            for cell in row
            if cell is not None and cell.date.day == 19
        ][0]
        grid_est = [
            cell
            for row in ir.get_month_grid(1405, 12, include_estimated=True).weeks
            for cell in row
            if cell is not None and cell.date.day == 19
        ][0]
        self.assertFalse(grid_default.is_non_working_day)
        self.assertTrue(grid_est.is_non_working_day)

        week_default = {d.date.day: d for d in ir.get_week(1405, 12, 19)}
        week_est = {d.date.day: d for d in ir.get_week(1405, 12, 19, include_estimated=True)}
        self.assertFalse(week_default[19].is_holiday)
        self.assertTrue(week_est[19].is_holiday)

        self.assertEqual([e.event_id for e in ir.get_holidays(1405, 12)], ["ir.oil_nationalization"])
        self.assertEqual(
            [e.event_id for e in ir.get_holidays(1405, 12, include_estimated=True)],
            [
                "ir.imam_ali_martyrdom",
                "ir.eid_al_fitr",
                "ir.eid_al_fitr",
                "ir.oil_nationalization",
            ],
        )

        self.assertEqual(
            [e.event_id for e in ir.get_events(1405, 12, holidays_only=True)],
            ["ir.oil_nationalization"],
        )
        self.assertEqual(
            len(ir.get_events(1405, 12, holidays_only=True, include_estimated=True)),
            4,
        )

        upcoming_default = ir.get_upcoming_events((1405, 12, 15), days=7, holidays_only=True)
        upcoming_est = ir.get_upcoming_events(
            (1405, 12, 15), days=7, holidays_only=True, include_estimated=True
        )
        self.assertEqual(upcoming_default, ())
        self.assertEqual([e.event_id for e in upcoming_est], ["ir.eid_al_fitr", "ir.eid_al_fitr"])

        # Count workdays across 1405-12-18..1405-12-20 (Tue, Wed, Thu)
        self.assertEqual(ir.count_workdays((1405, 12, 18), (1405, 12, 20)), 3)
        self.assertEqual(ir.count_workdays((1405, 12, 18), (1405, 12, 20), include_estimated=True), 1)

        # Future unoverridden year 1415: no lunar event is treated as confirmed holiday by default
        hols_1415_default = ir.get_holidays(1415)
        hols_1415_est = ir.get_holidays(1415, include_estimated=True)
        self.assertTrue(all(e.status in (EventStatus.OFFICIAL, EventStatus.CALCULATED) for e in hols_1415_default))
        self.assertGreater(len(hols_1415_est), len(hols_1415_default))

        # Single cached YearEventIndex handles both include_estimated=False and True without duplication
        info_before = CalendarEngine.cache_info()
        ir.is_holiday(1405, 12, 19, include_estimated=False)
        ir.is_holiday(1405, 12, 19, include_estimated=True)
        info_after = CalendarEngine.cache_info()
        self.assertEqual(info_after.currsize, info_before.currsize)


if __name__ == "__main__":
    unittest.main()
