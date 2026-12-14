"""
Unit tests for CalendarEngine, country profiles, event recurrence, override
resolution, O(1) indexed lookup, dataset schema validation, and concurrency.
"""

from __future__ import annotations

import concurrent.futures
import copy
import datetime
import unittest

from parsikit.calendar import (
    CalendarEngine,
    DatasetValidationError,
    EventCategory,
    EventStatus,
    InvalidCountryError,
    InvalidEventQueryError,
    InvalidLocaleError,
    JsonEventRepository,
    get_default_repository,
    validate_dataset_dicts,
)
from parsikit.config import config


class TestCalendarEngineProfilesAndLocalization(unittest.TestCase):
    def test_country_profiles_and_defaults(self) -> None:
        ir = CalendarEngine("IR")
        af = CalendarEngine("AF")
        tj = CalendarEngine("TJ")

        self.assertEqual(ir.calendar_system.name, "iranian_solar_hijri")
        self.assertEqual(ir.locale, "fa-IR")
        self.assertEqual(ir.profile.week_start_weekday, 5)
        self.assertEqual(ir.profile.weekend_weekdays, frozenset({4}))

        self.assertEqual(af.calendar_system.name, "afghan_solar_hijri")
        self.assertEqual(af.locale, "fa-AF")
        self.assertEqual(af.profile.week_start_weekday, 5)
        self.assertEqual(af.profile.weekend_weekdays, frozenset({4}))

        self.assertEqual(tj.calendar_system.name, "gregorian")
        self.assertEqual(tj.locale, "tg-TJ")
        self.assertEqual(tj.profile.week_start_weekday, 0)
        self.assertEqual(tj.profile.weekend_weekdays, frozenset({5, 6}))

    def test_invalid_country_and_locale_raise_structured_errors(self) -> None:
        with self.assertRaises(InvalidCountryError):
            CalendarEngine("XX")
        with self.assertRaises(InvalidLocaleError):
            CalendarEngine("IR", locale="fr-FR")

    def test_localized_formatting_and_month_grids(self) -> None:
        ir = CalendarEngine("IR")
        self.assertEqual(
            ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY"),
            "۰۱ فروردین ۱۴۰۴",
        )
        self.assertEqual(
            ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY", locale="en"),
            "01 Farvardin 1404",
        )

        af_ps = CalendarEngine("AF", locale="ps-AF")
        self.assertIn("وری", af_ps.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))

        ir_grid = ir.get_month_grid(1404, 1)
        self.assertEqual(ir_grid.weekday_headers[0].weekday, 5)  # Saturday first
        self.assertEqual(len(ir_grid.weekday_headers), 7)
        self.assertTrue(all(len(row) == 7 for row in ir_grid.weeks))

        tj = CalendarEngine("TJ")
        tj_grid = tj.get_month_grid(2025, 3)
        self.assertEqual(tj_grid.weekday_headers[0].weekday, 0)  # Monday first
        self.assertEqual(tj_grid.weekday_headers[0].short_name, "Дш")

    def test_get_week_across_year_boundary(self) -> None:
        ir = CalendarEngine("IR")
        week = ir.get_week(1404, 1, 1)
        self.assertEqual(len(week), 7)
        self.assertEqual(week[0].weekday.weekday, 5)  # Saturday
        self.assertEqual(week[-1].weekday.weekday, 4)  # Friday
        # Verify week contains 1 Farvardin 1404
        self.assertTrue(any((d.date.year, d.date.month, d.date.day) == (1404, 1, 1) for d in week))


class TestCountryEventsOverridesAndQueries(unittest.TestCase):
    def test_iran_official_overrides_and_audit_trail(self) -> None:
        ir = CalendarEngine("IR")
        # 1403 Tasua & Ashura officially confirmed via overrides.json
        tasua_events = ir.get_events(1403, 4, 24)
        self.assertEqual(len(tasua_events), 1)
        self.assertEqual(tasua_events[0].event_id, "ir.tasua")
        self.assertEqual(tasua_events[0].status, EventStatus.OFFICIAL)
        self.assertEqual(tasua_events[0].resolution_source, "yearly_override")
        self.assertIsNotNone(tasua_events[0].original_estimated_date)

        # 1405 SH has two Eid al-Fitr occurrences: 1-2 Farvardin (official override) & 19-20 Esfand (estimated!)
        eid_1405 = [e for e in ir.get_year_events(1405) if e.event_id == "ir.eid_al_fitr"]
        self.assertEqual(len(eid_1405), 4)
        self.assertEqual(eid_1405[0].date.month, 1)
        self.assertEqual(eid_1405[0].status, EventStatus.OFFICIAL)
        self.assertEqual(eid_1405[2].date.month, 12)
        self.assertEqual(eid_1405[2].status, EventStatus.ESTIMATED)
        self.assertEqual(eid_1405[2].resolution_source, "provisional_estimate")

        # Pure unoverridden future lunar year MUST NOT claim OFFICIAL status
        eid_1415 = [e for e in ir.get_year_events(1415) if e.event_id == "ir.eid_al_fitr"]
        self.assertTrue(all(e.status == EventStatus.ESTIMATED for e in eid_1415))

    def test_iran_historical_persian_and_cultural_events(self) -> None:
        ir = CalendarEngine("IR", locale="en")
        yalda = ir.get_events(1404, 9, 30)
        self.assertTrue(any(e.event_id == "ir.yalda" for e in yalda))
        saadi = ir.get_events(1404, 2, 1)
        self.assertTrue(any(e.event_id == "ir.saadi_day" for e in saadi))
        oil = ir.get_events(1404, 12, 29)
        self.assertTrue(any(e.event_id == "ir.oil_nationalization" and e.is_non_working_day for e in oil))

    def test_afghanistan_events_and_overrides(self) -> None:
        af = CalendarEngine("AF")
        ind = af.get_events(1404, 5, 28)
        self.assertTrue(any(e.event_id == "af.independence_day" and e.is_public_holiday for e in ind))

        # Confirmed 1404 Eid al-Fitr (10-12 Hamal 1404)
        eid = af.get_events(1404, 1, 10)
        self.assertTrue(any(e.event_id == "af.eid_al_fitr" and e.status == EventStatus.OFFICIAL for e in eid))

    def test_tajikistan_working_vs_non_working_holidays(self) -> None:
        tj = CalendarEngine("TJ")
        # Nowruz: March 21-24 non-working
        for day in (21, 22, 23, 24):
            self.assertTrue(tj.is_holiday(2025, 3, day))
            self.assertTrue(tj.is_non_working_day(2025, 3, day))

        # President's Day (Nov 16) is an official public holiday, NOT non-working by holiday law
        pres = tj.get_events(2025, 11, 16)
        self.assertEqual(len(pres), 1)
        self.assertTrue(pres[0].is_public_holiday)
        self.assertFalse(pres[0].is_non_working_day)
        # Note: 2025-11-16 happens to be Sunday (weekend) — check Nov 16, 2026 (Monday) to verify holiday rule!
        self.assertTrue(tj.is_holiday(2026, 11, 16))
        self.assertFalse(tj.is_non_working_day(2026, 11, 16))

        # Constitution Day Nov 6, 2025 (Thursday) is non-working
        self.assertTrue(tj.is_holiday(2025, 11, 6))
        self.assertTrue(tj.is_non_working_day(2025, 11, 6))

        # Verified Idi Ramazon 2025 (March 30) & Idi Qurbon 2025 (June 6)
        ram = tj.get_events(2025, 3, 30)
        self.assertEqual(ram[0].event_id, "tj.idi_ramazon")
        self.assertEqual(ram[0].status, EventStatus.OFFICIAL)
        qurb = tj.get_events(2025, 6, 6)
        self.assertEqual(qurb[0].event_id, "tj.idi_qurbon")
        self.assertEqual(qurb[0].status, EventStatus.OFFICIAL)

    def test_workdays_upcoming_and_filters(self) -> None:
        ir = CalendarEngine("IR")
        # 1..4 Farvardin 1404 are Nowruz non-working, 1 Farvardin is Friday
        workdays = ir.count_workdays((1404, 1, 1), (1404, 1, 10))
        self.assertGreater(workdays, 0)
        self.assertLess(workdays, 10)

        upcoming = ir.get_upcoming_events((1403, 12, 25), days=12, holidays_only=True)
        self.assertTrue(any(e.event_id == "ir.nowruz" for e in upcoming))
        self.assertTrue(all(e.is_public_holiday for e in upcoming))

        persian_events = ir.get_events_by_category(1404, EventCategory.PERSIAN)
        self.assertTrue(any(e.event_id == "ir.yalda" for e in persian_events))

        with self.assertRaises(InvalidEventQueryError):
            ir.get_events(1404, category="nonexistent")
        with self.assertRaises(InvalidEventQueryError):
            ir.get_events(1404, month=None, day=5)
        with self.assertRaises(InvalidEventQueryError):
            ir.count_workdays((1404, 2, 1), (1404, 1, 1))
        with self.assertRaises(InvalidEventQueryError):
            ir.get_upcoming_events((1404, 1, 1), days=-1)


class TestSyntheticRecurrenceAndOverrides(unittest.TestCase):
    def test_nth_weekday_one_time_cancel_add_and_cross_calendar(self) -> None:
        events_payload = {
            "schema_version": "1.0.0",
            "country": "TJ",
            "events": [
                {
                    "id": "tj.nth_sample",
                    "country": "TJ",
                    "title": "Last Friday Sample",
                    "localized_titles": {"en": "Last Friday Sample", "tg-TJ": "Ҷумъаи охирин"},
                    "category": "cultural",
                    "calendar_system": "gregorian",
                    "date_rule": {
                        "rule_type": "nth_weekday",
                        "calendar_system": "gregorian",
                        "month": 5,
                        "weekday": 4,
                        "nth": -1,
                    },
                    "is_public_holiday": False,
                    "is_non_working_day": False,
                    "is_cultural_observance": True,
                    "status": "official",
                    "source": "Synthetic Test Spec",
                    "source_url": "https://example.org",
                },
                {
                    "id": "tj.one_time_sample",
                    "country": "TJ",
                    "title": "One-Time Summit",
                    "localized_titles": {"en": "One-Time Summit"},
                    "category": "governmental",
                    "calendar_system": "gregorian",
                    "date_rule": {
                        "rule_type": "one_time",
                        "calendar_system": "gregorian",
                        "year": 2025,
                        "month": 7,
                        "day": 15,
                    },
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "is_cultural_observance": False,
                    "status": "official",
                    "source": "Synthetic Test Spec",
                    "source_url": "https://example.org",
                },
                {
                    "id": "tj.cross_solar_nowruz",
                    "country": "TJ",
                    "title": "Astronomical Equinox Cross-Calendar",
                    "localized_titles": {"en": "Astronomical Equinox"},
                    "category": "persian",
                    "calendar_system": "iranian_solar_hijri",
                    "date_rule": {
                        "rule_type": "cross_calendar",
                        "calendar_system": "iranian_solar_hijri",
                        "month": 1,
                        "day": 1,
                    },
                    "is_public_holiday": False,
                    "is_non_working_day": False,
                    "is_cultural_observance": True,
                    "status": "calculated",
                    "source": "Synthetic Test Spec",
                    "source_url": "https://example.org",
                },
            ],
        }
        overrides_payload = {
            "schema_version": "1.0.0",
            "country": "TJ",
            "overrides": [
                {
                    "id": "tj.ov.cancel_one_time",
                    "country": "TJ",
                    "target_event_id": "tj.one_time_sample",
                    "year": 2025,
                    "action": "cancel",
                    "status": "official",
                    "override_scope": "yearly",
                    "source": "Synthetic Decree",
                    "source_url": "https://example.org",
                },
                {
                    "id": "tj.ov.add_special",
                    "country": "TJ",
                    "year": 2025,
                    "action": "add",
                    "month": 8,
                    "day": 1,
                    "duration_days": 1,
                    "title": "Special Decree Day",
                    "localized_titles": {"en": "Special Decree Day"},
                    "category": "governmental",
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "status": "official",
                    "override_scope": "yearly",
                    "source": "Synthetic Decree",
                    "source_url": "https://example.org",
                },
            ],
        }

        from parsikit.calendar.events.repository import (
            validate_events_payload,
            validate_overrides_payload,
        )

        parsed_events, ev_issues = validate_events_payload(events_payload, expected_country="TJ")
        self.assertEqual(ev_issues, [])
        parsed_overrides, ov_issues = validate_overrides_payload(
            overrides_payload, known_event_ids={e.id for e in parsed_events}, expected_country="TJ"
        )
        self.assertEqual(ov_issues, [])

        class InMemoryRepo:
            def load_events(self, country: str):
                return parsed_events

            def load_overrides(self, country: str):
                return parsed_overrides

        eng = CalendarEngine("TJ", locale="en", repository=InMemoryRepo())
        # Last Friday of May 2025 = May 30, 2025
        may30 = eng.get_events(2025, 5, 30)
        self.assertEqual(len(may30), 1)
        self.assertEqual(may30[0].event_id, "tj.nth_sample")

        # Cancelled July 15
        self.assertEqual(eng.get_events(2025, 7, 15), ())
        # Added Aug 1
        aug1 = eng.get_events(2025, 8, 1)
        self.assertEqual(aug1[0].title, "Special Decree Day")
        # Cross-calendar 1 Farvardin 1404 = 2025-03-21
        mar21 = eng.get_events(2025, 3, 21)
        self.assertEqual(mar21[0].event_id, "tj.cross_solar_nowruz")


class TestDatasetValidationAndThreadSafety(unittest.TestCase):
    def test_builtin_datasets_validate_cleanly(self) -> None:
        report = get_default_repository().validate_all_datasets(raise_on_error=True)
        self.assertTrue(report.is_valid)
        self.assertEqual(report.issues, ())
        self.assertEqual(set(report.checked_countries), {"IR", "AF", "TJ"})

    def test_negative_dataset_validation_errors(self) -> None:
        bad_events = {
            "schema_version": "1.0.0",
            "country": "IR",
            "events": [
                {
                    "id": "ir.dup",
                    "country": "IR",
                    "title": "A",
                    "localized_titles": {"en": "A"},
                    "category": "national",
                    "calendar_system": "iranian_solar_hijri",
                    "date_rule": {"rule_type": "fixed_date", "calendar_system": "iranian_solar_hijri", "month": 1, "day": 1},
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "is_cultural_observance": False,
                    "status": "official",
                    "source": "",
                    "source_url": "https://example.org",
                },
                {
                    "id": "ir.dup",
                    "country": "IR",
                    "title": "B",
                    "localized_titles": {"en": "B"},
                    "category": "invalid_cat",
                    "calendar_system": "iranian_solar_hijri",
                    "date_rule": {"rule_type": "fixed_date", "calendar_system": "iranian_solar_hijri", "month": 1, "day": 2},
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "is_cultural_observance": False,
                    "status": "official",
                    "source": "Test",
                    "source_url": "https://example.org",
                },
            ],
        }
        report = validate_dataset_dicts(copy.deepcopy(bad_events), expected_country="IR")
        self.assertFalse(report.is_valid)
        self.assertGreaterEqual(len(report.issues), 2)
        with self.assertRaises(DatasetValidationError):
            validate_dataset_dicts(bad_events, expected_country="IR", raise_on_error=True)

    def test_concurrent_engine_queries_and_cache(self) -> None:
        CalendarEngine.clear_cache()
        engines = [CalendarEngine("IR"), CalendarEngine("AF"), CalendarEngine("TJ")]

        def worker(idx: int) -> int:
            eng = engines[idx % 3]
            year = 1404 if eng.country in ("IR", "AF") else 2025
            return len(eng.get_holidays(year))

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            counts = list(pool.map(worker, range(60)))

        self.assertTrue(all(c > 0 for c in counts))
        info = CalendarEngine.cache_info()
        self.assertGreater(info.hits, 0)
        self.assertLessEqual(info.currsize, info.maxsize)

        prev_cache_flag = config.enable_cache
        try:
            config.enable_cache = False
            self.assertGreater(len(CalendarEngine("IR").get_holidays(1404)), 0)
        finally:
            config.enable_cache = prev_cache_flag

    def test_packaging_safe_resource_loading_from_temp_cwd(self) -> None:
        import os
        import tempfile

        prev_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                os.chdir(tmpdir)
                repo = JsonEventRepository()
                report = repo.validate_all_datasets(raise_on_error=True)
                self.assertTrue(report.is_valid)
                self.assertEqual(
                    CalendarEngine("AF", locale="ps-AF").format_date(1404, 1, 1, pattern="DD MMMM"),
                    "۰۱ وری",
                )
            finally:
                os.chdir(prev_cwd)


if __name__ == "__main__":
    unittest.main()
