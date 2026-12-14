"""
Regression tests for ParsiKit 3.3.3 Calendar Engine accuracy, country data integrity,
Tajikistan statutory completeness & working-day transfers, timezone-aware today(),
and event override / validation / cache hardening (Fixes 1-9).
"""

from __future__ import annotations

import copy
import datetime
import os
import time
import unittest
from unittest import mock
from zoneinfo import ZoneInfoNotFoundError

from parsikit.calendar import (
    CalendarEngine,
    CalendarError,
    EventCategory,
    EventStatus,
    WorkdayOverride,
    validate_dataset_dicts,
)
from parsikit.calendar.events.repository import (
    validate_events_payload,
    validate_overrides_payload,
    validate_workdays_payload,
)
from parsikit.calendar.systems import (
    AfghanSolarHijriCalendar,
    IranianSolarHijriCalendar,
)


class TestFix1IranOfficialOverrides(unittest.TestCase):
    """Fix 1: Official 1405 SH Tasua (3 Tir) and Ashura (4 Tir) corrections."""

    def test_iran_1405_tasua_and_ashura_dates(self) -> None:
        calendar = CalendarEngine(country="IR")

        tasua = calendar.get_events(1405, 4, 3)
        ashura = calendar.get_events(1405, 4, 4)
        next_day = calendar.get_events(1405, 4, 5)

        self.assertEqual(len(tasua), 1)
        self.assertEqual(tasua[0].event_id, "ir.tasua")
        self.assertEqual(tasua[0].date.gregorian_date, datetime.date(2026, 6, 24))
        self.assertEqual(tasua[0].status, EventStatus.OFFICIAL)
        self.assertEqual(tasua[0].resolution_source, "yearly_override")
        self.assertTrue(tasua[0].is_public_holiday)
        self.assertTrue(tasua[0].is_non_working_day)

        self.assertEqual(len(ashura), 1)
        self.assertEqual(ashura[0].event_id, "ir.ashura")
        self.assertEqual(ashura[0].date.gregorian_date, datetime.date(2026, 6, 25))
        self.assertEqual(ashura[0].status, EventStatus.OFFICIAL)
        self.assertEqual(ashura[0].resolution_source, "yearly_override")
        self.assertTrue(ashura[0].is_public_holiday)
        self.assertTrue(ashura[0].is_non_working_day)

        self.assertEqual(next_day, ())

        # Verify no duplicate provisional estimates exist for Tasua/Ashura in 1405
        all_tasua_1405 = [e for e in calendar.get_year_events(1405) if e.event_id == "ir.tasua"]
        all_ashura_1405 = [e for e in calendar.get_year_events(1405) if e.event_id == "ir.ashura"]
        self.assertEqual(len(all_tasua_1405), 1)
        self.assertEqual(len(all_ashura_1405), 1)

        # Verify double Eid al-Fitr in 1405 SH and prior 1403/1404 overrides remain intact
        eid_1405 = [e for e in calendar.get_year_events(1405) if e.event_id == "ir.eid_al_fitr"]
        self.assertEqual(len(eid_1405), 4)
        self.assertEqual(eid_1405[0].status, EventStatus.OFFICIAL)
        self.assertEqual(eid_1405[2].status, EventStatus.ESTIMATED)
        self.assertEqual(calendar.get_events(1404, 4, 14)[0].event_id, "ir.tasua")
        self.assertEqual(calendar.get_events(1404, 4, 15)[0].event_id, "ir.ashura")


class TestFix2And3TajikistanStatutoryCompleteness(unittest.TestCase):
    """Fixes 2 & 3: TJ Sada (Jan 30), Tirgon (Jul 1), Mehrgon (Oct 15), May 1, Yalda removal, and amendments."""

    def setUp(self) -> None:
        self.tj = CalendarEngine(country="TJ", locale="en")

    def test_tajikistan_sada_is_january_30_and_not_solar_hijri(self) -> None:
        jan30 = self.tj.get_events(2025, 1, 30)
        self.assertEqual(len(jan30), 1)
        self.assertEqual(jan30[0].event_id, "tj.sada")
        self.assertTrue(jan30[0].is_public_holiday)
        self.assertFalse(jan30[0].is_non_working_day)
        self.assertTrue(jan30[0].is_cultural_observance)
        self.assertEqual(jan30[0].status, EventStatus.OFFICIAL)
        self.assertTrue(self.tj.is_holiday(2025, 1, 30))
        self.assertFalse(self.tj.is_non_working_day(2025, 1, 30))

        # 10 Bahman 1403 SH = 2025-01-29, 10 Bahman 1404 SH = 2026-01-30 (coincidental leap shift)
        # Verify 2025-01-29 and 2027-01-30 vs 2027-01-30 (10 Bahman 1405 = 2027-01-30, leap 1407 = 2029-01-29)
        self.assertEqual(self.tj.get_events(2025, 1, 29), ())
        self.assertEqual(self.tj.get_events(2025, 2, 10), ())
        self.assertTrue(any(e.event_id == "tj.sada" for e in self.tj.get_events(2029, 1, 30)))

        # Verify Iran and Afghanistan Sadeh remain on 10 Bahman / 10 Dalwa
        ir = CalendarEngine("IR")
        af = CalendarEngine("AF")
        self.assertTrue(any(e.event_id == "ir.sadeh" for e in ir.get_events(1404, 11, 10)))
        self.assertTrue(any(e.event_id == "af.sadeh" for e in af.get_events(1404, 11, 10)))

    def test_tirgon_mehrgon_workers_day_and_no_yalda(self) -> None:
        # Tirgon on July 1 effective 2025+ (absent in 2024)
        self.assertFalse(any(e.event_id == "tj.tirgon" for e in self.tj.get_events(2024, 7, 1)))
        self.assertTrue(any(e.event_id == "tj.tirgon" for e in self.tj.get_events(2025, 7, 1)))

        # Mehrgon on October 15
        mehrgon = self.tj.get_events(2025, 10, 15)
        self.assertTrue(any(e.event_id == "tj.mehrgon" and e.is_public_holiday and not e.is_non_working_day for e in mehrgon))

        # May 1 is Article 2 working holiday (NOT non-working since 2017)
        may1_2025 = self.tj.get_events(2025, 5, 1)  # Thursday
        self.assertTrue(any(e.event_id == "tj.workers_day" and e.is_public_holiday and not e.is_non_working_day for e in may1_2025))
        self.assertTrue(self.tj.is_holiday(2025, 5, 1))
        self.assertFalse(self.tj.is_non_working_day(2025, 5, 1))

        # Yalda removed from TJ statutory dataset, preserved in IR and AF
        self.assertFalse(any("yalda" in e.event_id for e in self.tj.get_year_events(2025)))
        self.assertTrue(any(e.event_id == "ir.yalda" for e in CalendarEngine("IR").get_events(1404, 9, 30)))
        self.assertTrue(any(e.event_id == "af.yalda" for e in CalendarEngine("AF").get_events(1404, 9, 30)))

    def test_tajikistan_amendments_and_strict_article3_non_working_set(self) -> None:
        # Verify recent statutory Article 2 additions
        self.assertTrue(any(e.event_id == "tj.antimonopoly_day" for e in self.tj.get_events(2026, 1, 11)))
        self.assertTrue(any(e.event_id == "tj.consumer_rights_day" for e in self.tj.get_events(2026, 3, 15)))
        self.assertTrue(any(e.event_id == "tj.glaciers_day" for e in self.tj.get_events(2026, 3, 21)))
        self.assertTrue(any(e.event_id == "tj.justice_day" for e in self.tj.get_events(2026, 4, 20)))
        self.assertTrue(any(e.event_id == "tj.innovation_digital_tech_day" for e in self.tj.get_events(2026, 4, 21)))
        self.assertTrue(any(e.event_id == "tj.state_secrets_day" for e in self.tj.get_events(2026, 5, 6)))
        self.assertTrue(any(e.event_id == "tj.world_football_day" for e in self.tj.get_events(2026, 5, 25)))
        self.assertFalse(any(e.event_id == "tj.food_security_day" for e in self.tj.get_events(2026, 6, 7)))
        self.assertTrue(any(e.event_id == "tj.food_security_day" for e in self.tj.get_events(2027, 6, 7)))
        self.assertTrue(any(e.event_id == "tj.civil_servant_day" for e in self.tj.get_events(2026, 6, 23)))
        self.assertTrue(any(e.event_id == "tj.social_insurance_pension_day" for e in self.tj.get_events(2026, 7, 1)))
        self.assertTrue(any(e.event_id == "tj.penitentiary_service_day" for e in self.tj.get_events(2026, 7, 26)))
        self.assertTrue(any(e.event_id == "tj.parliament_day" for e in self.tj.get_events(2026, 9, 26)))
        self.assertTrue(any(e.event_id == "tj.local_governance_day" for e in self.tj.get_events(2026, 12, 1)))
        self.assertTrue(any(e.event_id == "tj.state_audit_day" for e in self.tj.get_events(2026, 12, 12)))

        # Verify ONLY Article 3 holiday IDs are non-working
        nwd_holidays_2025 = self.tj.get_holidays(2025, non_working_only=True)
        nwd_ids = {e.event_id for e in nwd_holidays_2025}
        expected_article3_ids = {
            "tj.new_year",
            "tj.mothers_day",
            "tj.nowruz",
            "tj.victory_day",
            "tj.national_unity_day",
            "tj.independence_day",
            "tj.constitution_day",
            "tj.idi_ramazon",
            "tj.idi_qurbon",
        }
        self.assertEqual(nwd_ids, expected_article3_ids)


class TestFix4TajikistanWorkdayTransfers(unittest.TestCase):
    """Fix 4: Separate working-day / rest-day transfer overrides without polluting holidays."""

    def setUp(self) -> None:
        self.tj = CalendarEngine(country="TJ", locale="en")

    def test_2026_tajikistan_transferred_days_and_workday_counts(self) -> None:
        # 2026-01-02 (Friday) -> transferred non-working rest day (from 2026-01-10)
        self.assertTrue(self.tj.is_non_working_day(2026, 1, 2))
        self.assertTrue(self.tj.is_non_working_day(2026, 1, 2, include_weekends=False))
        self.assertFalse(self.tj.is_holiday(2026, 1, 2))
        sum_jan2 = self.tj.get_day_summary(2026, 1, 2)
        self.assertTrue(sum_jan2.is_non_working_day)
        self.assertFalse(sum_jan2.is_holiday)
        self.assertIsNotNone(sum_jan2.workday_override)
        self.assertEqual(sum_jan2.workday_override.transferred_from, datetime.date(2026, 1, 10))

        # 2026-01-10 (Saturday) -> transferred ordinary working day (to 2026-01-02)
        # Note: Jan 10 is already an Article 2 working holiday (tj.anticorruption_day); transfer must NOT add extra events.
        self.assertFalse(self.tj.is_non_working_day(2026, 1, 10))
        self.assertFalse(self.tj.is_non_working_day(2026, 1, 10, include_weekends=False))
        self.assertEqual([e.event_id for e in self.tj.get_events(2026, 1, 10)], ["tj.anticorruption_day"])
        sum_jan10 = self.tj.get_day_summary(2026, 1, 10)
        self.assertTrue(sum_jan10.weekday.is_weekend)  # Saturday structurally remains a weekend weekday
        self.assertFalse(sum_jan10.is_non_working_day)  # Yet it IS a working day in 2026
        self.assertIsNotNone(sum_jan10.workday_override)
        self.assertEqual(sum_jan10.workday_override.transferred_to, datetime.date(2026, 1, 2))

        # 2026-03-14 (Saturday -> working; already Article 2 working holiday tj.prosecutors_day) <-> 2026-03-27 (Friday -> rest)
        self.assertFalse(self.tj.is_non_working_day(2026, 3, 14))
        self.assertTrue(self.tj.is_non_working_day(2026, 3, 27))
        self.assertEqual([e.event_id for e in self.tj.get_events(2026, 3, 14)], ["tj.prosecutors_day"])
        self.assertFalse(self.tj.is_holiday(2026, 3, 27))

        # Verify get_month(), get_month_grid(), and get_week() propagate workday transfers cleanly
        jan_grid = self.tj.get_month_grid(2026, 1)
        flat_days = [cell for week in jan_grid.weeks for cell in week if cell is not None]
        by_day = {d.date.day: d for d in flat_days}
        self.assertTrue(by_day[2].is_non_working_day)
        self.assertFalse(by_day[10].is_non_working_day)
        self.assertIsNone(by_day[9].workday_override)

        week_jan10 = self.tj.get_week(2026, 1, 10)
        self.assertFalse(next(d for d in week_jan10 if d.date.day == 10).is_non_working_day)

        # Verify count_workdays balances out over a paired window (2026-01-01..2026-01-11):
        # Jan 1 (Thu, holiday), Jan 2 (Fri, transferred rest), Jan 3-4 (Sat-Sun),
        # Jan 5-9 (Mon-Fri = 5 workdays), Jan 10 (Sat = 1 transferred workday), Jan 11 (Sun) => 6 workdays!
        self.assertEqual(self.tj.count_workdays((2026, 1, 1), (2026, 1, 11)), 6)
        # Just Jan 5..10 = 6 workdays (Mon..Sat)
        self.assertEqual(self.tj.count_workdays((2026, 1, 5), (2026, 1, 10)), 6)
        # Just Jan 1..4 = 0 workdays
        self.assertEqual(self.tj.count_workdays((2026, 1, 1), (2026, 1, 4)), 0)

        # Zero leakage into 2025 or 2027 (same MM-DD are NOT affected)
        self.assertFalse(self.tj.is_non_working_day(2025, 1, 2))  # Thursday 2025
        self.assertTrue(self.tj.is_non_working_day(2027, 1, 2))  # Saturday 2027
        self.assertIsNone(self.tj.get_day_summary(2025, 1, 2).workday_override)
        self.assertIsNone(self.tj.get_day_summary(2027, 3, 27).workday_override)

        # Zero holiday leakage in get_holidays()
        jan_2026_holidays = {h.date.day for h in self.tj.get_holidays(2026, 1)}
        self.assertNotIn(2, jan_2026_holidays)
        jan_2026_nwd_holidays = {h.date.day for h in self.tj.get_holidays(2026, 1, non_working_only=True)}
        self.assertEqual(jan_2026_nwd_holidays, {1})


class TestFix5TimezoneAwareToday(unittest.TestCase):
    """Fix 5: CalendarEngine.today() uses configured country timezone, never host local date."""

    def test_today_across_utc_midnight_boundaries_and_host_tz_isolation(self) -> None:
        # At 2025-03-20T19:30:00Z:
        # - IR (UTC+03:30) => 2025-03-20 23:00 (still 30 Esfand 1403)
        # - AF (UTC+04:30) => 2025-03-21 00:00 (already 1 Hamal 1404!)
        # - TJ (UTC+05:00) => 2025-03-21 00:30 (already 2025-03-21!)
        t_1930 = datetime.datetime(2025, 3, 20, 19, 30, tzinfo=datetime.timezone.utc)
        self.assertEqual(CalendarEngine("IR", clock=lambda: t_1930).today().as_tuple(), (1403, 12, 30))
        self.assertEqual(CalendarEngine("AF", clock=lambda: t_1930).today().as_tuple(), (1404, 1, 1))
        self.assertEqual(CalendarEngine("TJ", clock=lambda: t_1930).today().as_tuple(), (2025, 3, 21))

        # At 2025-03-20T20:30:00Z:
        # - IR (UTC+03:30) => 2025-03-21 00:00 (now 1 Farvardin 1404!)
        t_2030 = datetime.datetime(2025, 3, 20, 20, 30, tzinfo=datetime.timezone.utc)
        self.assertEqual(CalendarEngine("IR", clock=lambda: t_2030).today().as_tuple(), (1404, 1, 1))

        # Verify host OS TZ env var (America/Los_Angeles UTC-7) does not alter result
        prev_tz = os.environ.get("TZ")
        try:
            os.environ["TZ"] = "America/Los_Angeles"
            if hasattr(time, "tzset"):
                time.tzset()
            self.assertEqual(CalendarEngine("IR", clock=lambda: t_2030).today().as_tuple(), (1404, 1, 1))
            self.assertEqual(CalendarEngine("TJ", clock=lambda: t_2030).today().as_tuple(), (2025, 3, 21))
        finally:
            if prev_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = prev_tz
            if hasattr(time, "tzset"):
                time.tzset()

    def test_zoneinfo_not_found_uses_deterministic_country_fixed_offset(self) -> None:
        t_2030 = datetime.datetime(2025, 3, 20, 20, 30, tzinfo=datetime.timezone.utc)
        t_1900 = datetime.datetime(2025, 3, 20, 19, 0, tzinfo=datetime.timezone.utc)

        with mock.patch("parsikit.calendar.engine.ZoneInfo", side_effect=ZoneInfoNotFoundError("no tzdata")):
            self.assertEqual(CalendarEngine("IR", clock=lambda: t_2030).today().as_tuple(), (1404, 1, 1))
            self.assertEqual(CalendarEngine("AF", clock=lambda: t_2030).today().as_tuple(), (1404, 1, 1))
            self.assertEqual(CalendarEngine("TJ", clock=lambda: t_1900).today().as_tuple(), (2025, 3, 21))
            # IR at 19:00Z (+3:30 = 22:30) is still 2025-03-20
            self.assertEqual(CalendarEngine("IR", clock=lambda: t_1900).today().as_tuple(), (1403, 12, 30))

            # Unmapped custom timezone raises CalendarError rather than silently using host TZ
            ir_bad = CalendarEngine("IR", clock=lambda: t_2030)
            object.__setattr__(ir_bad._profile, "timezone_name", "Mars/Olympus") if False else None
            with mock.patch.object(ir_bad, "_profile", mock.MagicMock(timezone_name="Mars/Olympus")):
                with self.assertRaises(CalendarError):
                    ir_bad.today()


class TestFix6And7And8AccuracyAndTajikistanProfile(unittest.TestCase):
    """Fixes 6, 7 & 8: IR/AF golden boundary accuracy, truthful notes, TJ secondary_calendar_system=None."""

    def test_iran_golden_boundary_years_and_accuracy_notes(self) -> None:
        ir = IranianSolarHijriCalendar()
        # Golden boundary years
        self.assertEqual(ir.to_gregorian(1178, 1, 1), datetime.date(1799, 3, 21))
        self.assertEqual(ir.to_gregorian(1249, 1, 1), datetime.date(1870, 3, 21))
        self.assertEqual(ir.to_gregorian(1250, 1, 1), datetime.date(1871, 3, 21))
        self.assertEqual(ir.to_gregorian(1550, 1, 1), datetime.date(2171, 3, 21))
        self.assertEqual(ir.to_gregorian(1633, 1, 1), datetime.date(2254, 3, 21))
        # Near-noon boundary year 1503 SH (direct equinox at Tehran 52.5E = 2124-03-20)
        self.assertEqual(ir.to_gregorian(1503, 1, 1), datetime.date(2124, 3, 20))
        # Outside direct equinox (1551..1633) uses Borkowski 1996
        self.assertIn("direct Meeus Ch. 27", ir.accuracy_note(1404))
        self.assertIn("Borkowski (1996)", ir.accuracy_note(1602))
        self.assertNotIn("Astronomically validated", ir.accuracy_note(1602))
        self.assertIn("approximation", ir.accuracy_note(1700))

    def test_afghan_golden_boundary_years_and_truthful_accuracy_notes(self) -> None:
        std = AfghanSolarHijriCalendar(mode="standard")
        kabul = AfghanSolarHijriCalendar(mode="kabul_astronomical")
        arith = AfghanSolarHijriCalendar(mode="arithmetic_33")

        # 1375, 1379, 1408 diverge between Tehran-referenced standard and Kabul 69.1833E
        for y in (1375, 1379, 1408):
            self.assertNotEqual(std.to_gregorian(y, 1, 1), kabul.to_gregorian(y, 1, 1))

        # 1503 SH diverges between standard (2124-03-20) and arithmetic_33 (2124-03-21)
        self.assertEqual(std.to_gregorian(1503, 1, 1), datetime.date(2124, 3, 20))
        self.assertEqual(arith.to_gregorian(1503, 1, 1), datetime.date(2124, 3, 21))
        note = arith.accuracy_note(1404)
        self.assertIn("1503 SH", note)
        self.assertIn("1408 SH", note)

    def test_tajikistan_secondary_calendar_removed_and_explicit_conversion_works(self) -> None:
        tj = CalendarEngine("TJ")
        self.assertIsNone(tj.secondary_calendar_system)
        self.assertIsNone(tj.profile.secondary_calendar_system)
        summary = tj.get_day_summary(2025, 3, 21)
        self.assertIsNone(summary.secondary_date)

        converted = tj.convert_date(2025, 3, 21, "iranian_solar_hijri")
        self.assertEqual(converted.as_tuple(), (1404, 1, 1))


class TestFix9ResolutionValidationAndCacheIsolation(unittest.TestCase):
    """Fix 9: Override scope precedence, dataset validation hardening, and cache isolation."""

    def test_yearly_cancel_overrides_country_replace_and_vice_versa(self) -> None:
        base_events = {
            "schema_version": "1.0.0",
            "country": "IR",
            "events": [
                {
                    "id": "ir.sample_event",
                    "country": "IR",
                    "title": "Sample Event",
                    "localized_titles": {"en": "Sample Event"},
                    "category": "cultural",
                    "calendar_system": "iranian_solar_hijri",
                    "date_rule": {
                        "rule_type": "fixed_date",
                        "calendar_system": "iranian_solar_hijri",
                        "month": 6,
                        "day": 1,
                    },
                    "is_public_holiday": False,
                    "is_non_working_day": False,
                    "is_cultural_observance": True,
                    "status": "official",
                    "source": "Spec",
                    "source_url": "https://example.org",
                }
            ],
        }
        ov_yearly_cancel = {
            "schema_version": "1.0.0",
            "country": "IR",
            "overrides": [
                {
                    "id": "ir.ov.country_rep",
                    "country": "IR",
                    "target_event_id": "ir.sample_event",
                    "year": 1404,
                    "action": "replace_date",
                    "month": 6,
                    "day": 2,
                    "status": "official",
                    "override_scope": "country",
                    "source": "Country",
                    "source_url": "https://example.org",
                },
                {
                    "id": "ir.ov.yearly_cancel",
                    "country": "IR",
                    "target_event_id": "ir.sample_event",
                    "year": 1404,
                    "action": "cancel",
                    "status": "official",
                    "override_scope": "yearly",
                    "source": "Yearly",
                    "source_url": "https://example.org",
                },
            ],
        }
        evs, _ = validate_events_payload(base_events, expected_country="IR")
        ovs, issues = validate_overrides_payload(
            ov_yearly_cancel, known_event_ids={"ir.sample_event"}, expected_country="IR"
        )
        self.assertEqual(issues, [])

        class RepoA:
            def load_events(self, country: str):
                return evs

            def load_overrides(self, country: str):
                return ovs

        eng_a = CalendarEngine("IR", locale="en", repository=RepoA())
        self.assertEqual(eng_a.get_events(1404, 6, 1), ())
        self.assertEqual(eng_a.get_events(1404, 6, 2), ())

        # Now yearly replace_date vs country replace_date (should emit ONLY yearly on 6/3, not country on 6/2)
        ov_yearly_replace = {
            "schema_version": "1.0.0",
            "country": "IR",
            "overrides": [
                {
                    "id": "ir.ov.country_rep",
                    "country": "IR",
                    "target_event_id": "ir.sample_event",
                    "year": 1404,
                    "action": "replace_date",
                    "month": 6,
                    "day": 2,
                    "status": "official",
                    "override_scope": "country",
                    "source": "Country",
                    "source_url": "https://example.org",
                },
                {
                    "id": "ir.ov.yearly_rep",
                    "country": "IR",
                    "target_event_id": "ir.sample_event",
                    "year": 1404,
                    "action": "replace_date",
                    "month": 6,
                    "day": 3,
                    "status": "official",
                    "override_scope": "yearly",
                    "source": "Yearly",
                    "source_url": "https://example.org",
                },
            ],
        }
        ovs2, issues2 = validate_overrides_payload(
            ov_yearly_replace, known_event_ids={"ir.sample_event"}, expected_country="IR"
        )
        self.assertEqual(issues2, [])

        class RepoB:
            def load_events(self, country: str):
                return evs

            def load_overrides(self, country: str):
                return ovs2

        eng_b = CalendarEngine("IR", locale="en", repository=RepoB())
        self.assertEqual(eng_b.get_events(1404, 6, 2), ())
        self.assertEqual(len(eng_b.get_events(1404, 6, 3)), 1)

    def test_negative_validation_for_one_time_overrides_and_workdays(self) -> None:
        bad_events = {
            "schema_version": "1.0.0",
            "country": "TJ",
            "events": [
                {
                    "id": "tj.bad_leap_one_time",
                    "country": "TJ",
                    "title": "Invalid Leap Day",
                    "localized_titles": {"en": "Invalid Leap Day"},
                    "category": "national",
                    "calendar_system": "gregorian",
                    "date_rule": {
                        "rule_type": "one_time",
                        "calendar_system": "gregorian",
                        "year": 2025,
                        "month": 2,
                        "day": 29,
                    },
                    "is_public_holiday": True,
                    "is_non_working_day": True,
                    "is_cultural_observance": False,
                    "status": "official",
                    "source": "Spec",
                    "source_url": "https://example.org",
                }
            ],
        }
        bad_overrides = {
            "schema_version": "1.0.0",
            "country": "IR",
            "overrides": [
                {
                    "id": "ir.bad_esfand30",
                    "country": "IR",
                    "target_event_id": "tj.bad_leap_one_time",
                    "year": 1404,
                    "action": "replace_date",
                    "month": 12,
                    "day": 30,
                    "status": "official",
                    "override_scope": "yearly",
                    "source": "Spec",
                    "source_url": "https://example.org",
                }
            ],
        }
        bad_workdays = {
            "schema_version": "1.0.0",
            "country": "TJ",
            "workdays": [
                {
                    "id": "tj.wd.bad_date",
                    "country": "TJ",
                    "year": 2025,
                    "month": 2,
                    "day": 29,
                    "is_non_working_day": True,
                    "transferred_from": "not-an-iso-date",
                    "source": "Spec",
                    "source_url": "https://example.org",
                },
                {
                    "id": "tj.wd.dup1",
                    "country": "TJ",
                    "year": 2026,
                    "month": 4,
                    "day": 11,
                    "is_non_working_day": False,
                    "source": "Spec",
                    "source_url": "https://example.org",
                },
                {
                    "id": "tj.wd.dup2",
                    "country": "TJ",
                    "year": 2026,
                    "month": 4,
                    "day": 11,
                    "is_non_working_day": True,
                    "source": "Spec",
                    "source_url": "https://example.org",
                },
            ],
        }

        report = validate_dataset_dicts(
            copy.deepcopy(bad_events),
            overrides_payload=copy.deepcopy(bad_overrides),
            workdays_payload=copy.deepcopy(bad_workdays),
            expected_country="TJ",
        )
        self.assertFalse(report.is_valid)
        messages = " | ".join(i.message for i in report.issues)
        self.assertIn("2025-02-29", messages)
        self.assertIn("mismatches", messages)

        _, wd_issues = validate_workdays_payload(bad_workdays, expected_country="TJ")
        wd_msgs = " | ".join(i.message for i in wd_issues)
        self.assertIn("Invalid workday date", wd_msgs)
        self.assertIn("Conflicting/duplicate workday override", wd_msgs)

    def test_cache_isolation_across_afghan_modes_and_workday_repositories(self) -> None:
        CalendarEngine.clear_cache()

        af_std = CalendarEngine("AF", afghan_mode="standard")
        af_kabul = CalendarEngine("AF", afghan_mode="kabul_astronomical")
        self.assertEqual(af_std.get_year_events(1408)[0].date.gregorian_date, datetime.date(2029, 3, 20))
        self.assertEqual(af_kabul.get_year_events(1408)[0].date.gregorian_date, datetime.date(2029, 3, 21))

        # Two custom repositories with identical events but different workday overrides
        class RepoWithWorkday:
            def __init__(self, flag: bool) -> None:
                self.flag = flag

            def load_events(self, country: str):
                return ()

            def load_overrides(self, country: str):
                return ()

            def load_workday_overrides(self, country: str):
                return (
                    WorkdayOverride(
                        id="tj.wd.custom",
                        country="TJ",
                        year=2026,
                        month=4,
                        day=3,
                        is_non_working_day=self.flag,
                        source="Test",
                        source_url="https://example.org",
                    ),
                )

        eng_rest = CalendarEngine("TJ", repository=RepoWithWorkday(True))
        eng_work = CalendarEngine("TJ", repository=RepoWithWorkday(False))
        self.assertTrue(eng_rest.is_non_working_day(2026, 4, 3))
        self.assertFalse(eng_work.is_non_working_day(2026, 4, 3))


if __name__ == "__main__":
    unittest.main()
