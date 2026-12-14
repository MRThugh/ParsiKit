"""
parsikit.calendar.events.resolver
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Applies official yearly and country-level overrides with strict precedence:
  1. Yearly official overrides (override_scope="yearly")
  2. Country-level overrides (override_scope="country")
  3. Deterministic / astronomical base recurrence rules
  4. Provisional lunar estimates (never silently promoted to 'official')
"""

from __future__ import annotations

from collections import defaultdict

from parsikit.calendar.events.recurrence import (
    GeneratedCycleDay,
    generate_event_occurrences_for_year,
)
from parsikit.calendar.models import (
    CalendarDate,
    CalendarEvent,
    EventCategory,
    EventOccurrence,
    EventOverride,
    EventStatus,
)
from parsikit.calendar.systems.base import BaseCalendarSystem
from parsikit.calendar.systems.lunar import LunarMethod


def _pick_localized_text(
    base_localized: dict[str, str],
    base_fallback: str,
    override_localized: dict[str, str],
    override_fallback: str | None,
    locale: str,
) -> str:
    merged = dict(base_localized)
    merged.update(override_localized)
    if locale in merged:
        return merged[locale]
    lang = locale.split("-")[0].split("_")[0]
    for k, v in merged.items():
        if k.split("-")[0].split("_")[0] == lang:
            return v
    if override_fallback:
        return override_fallback
    return merged.get("en", base_fallback)


def _resolution_source_for_override(override: EventOverride) -> str:
    if override.override_scope == "country":
        return "country_override"
    return "yearly_override"


def _find_nearest_base_estimated_date(
    event: CalendarEvent,
    override_jdn: int,
    target_year: int,
    target_calendar: BaseCalendarSystem,
    lunar_method: LunarMethod,
) -> CalendarDate | None:
    """Locate the closest mathematical base date in [year-1..year+1] for auditability."""
    candidates: list[GeneratedCycleDay] = []
    for y in (target_year - 1, target_year, target_year + 1):
        if target_calendar.min_year <= y <= target_calendar.max_year:
            candidates.extend(
                generate_event_occurrences_for_year(
                    event, y, target_calendar, lunar_method=lunar_method
                )
            )
    seen_starts: dict[int, CalendarDate] = {}
    for item in candidates:
        if item.cycle_start_jdn not in seen_starts:
            seen_starts[item.cycle_start_jdn] = target_calendar.from_jdn(item.cycle_start_jdn)
    if not seen_starts:
        return None
    best_jdn = min(seen_starts.keys(), key=lambda j: abs(j - override_jdn))
    if abs(best_jdn - override_jdn) <= 20:
        return seen_starts[best_jdn]
    return None


def resolve_year_occurrences(
    *,
    country: str,
    target_year: int,
    target_calendar: BaseCalendarSystem,
    events: tuple[CalendarEvent, ...],
    overrides: tuple[EventOverride, ...],
    locale: str,
    lunar_method: LunarMethod = "tabular_civil",
) -> tuple[EventOccurrence, ...]:
    """Resolve all concrete EventOccurrence entries for `country` and `target_year`."""
    year_start_date, year_end_date = target_calendar.year_boundaries(target_year)
    year_start_jdn = target_calendar.to_jdn(
        year_start_date.year, year_start_date.month, year_start_date.day
    )
    year_end_jdn = target_calendar.to_jdn(
        year_end_date.year, year_end_date.month, year_end_date.day
    )

    events_by_id = {ev.id: ev for ev in events}

    # Index overrides for target_year (and sort so yearly precedes country if both exist)
    scope_priority = {"yearly": 0, "country": 1}
    year_overrides = [ov for ov in overrides if ov.year == target_year]
    year_overrides.sort(key=lambda o: scope_priority.get(o.override_scope, 2))

    overrides_by_target: dict[str, list[EventOverride]] = defaultdict(list)
    add_overrides: list[EventOverride] = []
    for ov in year_overrides:
        if ov.action == "add":
            add_overrides.append(ov)
        elif ov.target_event_id is not None:
            overrides_by_target[ov.target_event_id].append(ov)

    occurrences: list[EventOccurrence] = []

    for event in events:
        base_days = generate_event_occurrences_for_year(
            event, target_year, target_calendar, lunar_method=lunar_method
        )
        # Group base_days by cycle_id
        cycles: dict[int, list[GeneratedCycleDay]] = defaultdict(list)
        for bd in base_days:
            cycles[bd.cycle_id].append(bd)

        ev_overrides = overrides_by_target.get(event.id, [])
        if not ev_overrides:
            for bd in base_days:
                occurrences.append(
                    EventOccurrence(
                        event_id=event.id,
                        country=country,
                        date=bd.date,
                        title=event.localized_title(locale),
                        description=event.localized_description(locale),
                        category=event.category,
                        is_public_holiday=event.is_public_holiday,
                        is_non_working_day=event.is_non_working_day,
                        is_cultural_observance=event.is_cultural_observance,
                        status=bd.status,
                        resolution_source=bd.resolution_source,
                        source=event.source,
                        source_url=event.source_url,
                        day_index=bd.day_index,
                        total_days=bd.total_days,
                        original_estimated_date=None,
                        notes=event.notes,
                    )
                )
            continue

        # Apply overrides with yearly -> country precedence
        replaced_cycles: set[int] = set()
        status_override: EventOverride | None = None

        cancel_ovs = [o for o in ev_overrides if o.action == "cancel"]
        replace_ovs = [o for o in ev_overrides if o.action == "replace_date"]
        update_ovs = [o for o in ev_overrides if o.action == "update_status"]
        if update_ovs:
            status_override = update_ovs[0]

        if cancel_ovs:
            best_cancel_prio = min(scope_priority.get(o.override_scope, 2) for o in cancel_ovs)
            if not replace_ovs or all(
                best_cancel_prio <= scope_priority.get(o.override_scope, 2)
                for o in replace_ovs
            ):
                # Cancel all cycles of this event in target_year when cancel has >= precedence
                continue
            replace_ovs = [
                o for o in replace_ovs if scope_priority.get(o.override_scope, 2) < best_cancel_prio
            ]

        # Handle replace_date overrides: match each replace_date to closest cycle so
        # double-in-year lunar events (like Eid al-Fitr in 1405 SH) preserve the untouched occurrence!
        applied_replace_jdns: list[tuple[int, int]] = []
        for ov in replace_ovs:
            assert ov.month is not None and ov.day is not None
            if not target_calendar.is_valid_date(target_year, ov.month, ov.day):
                continue
            ov_start_jdn = target_calendar.to_jdn(target_year, ov.month, ov.day)
            ov_prio = scope_priority.get(ov.override_scope, 2)
            if ov_prio > 0 and any(
                prev_prio < ov_prio and (len(cycles) <= 1 or abs(prev_jdn - ov_start_jdn) <= 25)
                for prev_prio, prev_jdn in applied_replace_jdns
            ):
                continue

            matched_cid: int | None = None
            orig_est_date: CalendarDate | None = None

            unmatched_cids = [cid for cid in cycles if cid not in replaced_cycles]
            if unmatched_cids:
                best_cid = min(
                    unmatched_cids,
                    key=lambda cid: abs(cycles[cid][0].cycle_start_jdn - ov_start_jdn),
                )
                if abs(cycles[best_cid][0].cycle_start_jdn - ov_start_jdn) <= 20:
                    matched_cid = best_cid
                    replaced_cycles.add(best_cid)
                    orig_est_date = target_calendar.from_jdn(cycles[best_cid][0].cycle_start_jdn)
            if orig_est_date is None and event.date_rule.calendar_system == "islamic_lunar":
                orig_est_date = _find_nearest_base_estimated_date(
                    event, ov_start_jdn, target_year, target_calendar, lunar_method
                )
            applied_replace_jdns.append((ov_prio, ov_start_jdn))

            title = _pick_localized_text(
                event.localized_titles,
                event.title,
                ov.localized_titles,
                ov.title,
                locale,
            )
            description = _pick_localized_text(
                event.localized_descriptions,
                event.description,
                ov.localized_descriptions,
                ov.description,
                locale,
            )
            category = ov.category or event.category
            is_pub = event.is_public_holiday if ov.is_public_holiday is None else ov.is_public_holiday
            is_nwd = event.is_non_working_day if ov.is_non_working_day is None else ov.is_non_working_day
            is_cult = (
                event.is_cultural_observance
                if ov.is_cultural_observance is None
                else ov.is_cultural_observance
            )

            for idx in range(ov.duration_days):
                jdn = ov_start_jdn + idx
                if year_start_jdn <= jdn <= year_end_jdn:
                    occurrences.append(
                        EventOccurrence(
                            event_id=event.id,
                            country=country,
                            date=target_calendar.from_jdn(jdn),
                            title=title,
                            description=description,
                            category=category,
                            is_public_holiday=is_pub,
                            is_non_working_day=is_nwd,
                            is_cultural_observance=is_cult,
                            status=ov.status,
                            resolution_source=_resolution_source_for_override(ov),
                            source=ov.source,
                            source_url=ov.source_url,
                            day_index=idx + 1,
                            total_days=ov.duration_days,
                            original_estimated_date=orig_est_date,
                            notes=ov.notes or event.notes,
                        )
                    )

        # Emit any remaining unmatched cycles (e.g., second Eid al-Fitr in 1405 SH)
        for cid, cdays in cycles.items():
            if cid in replaced_cycles or cancel_ovs:
                continue
            for bd in cdays:
                eff_status = status_override.status if status_override else bd.status
                eff_res_src = (
                    _resolution_source_for_override(status_override)
                    if status_override
                    else bd.resolution_source
                )
                eff_source = status_override.source if status_override else event.source
                eff_source_url = status_override.source_url if status_override else event.source_url
                occurrences.append(
                    EventOccurrence(
                        event_id=event.id,
                        country=country,
                        date=bd.date,
                        title=event.localized_title(locale),
                        description=event.localized_description(locale),
                        category=event.category,
                        is_public_holiday=event.is_public_holiday,
                        is_non_working_day=event.is_non_working_day,
                        is_cultural_observance=event.is_cultural_observance,
                        status=eff_status,
                        resolution_source=eff_res_src,
                        source=eff_source,
                        source_url=eff_source_url,
                        day_index=bd.day_index,
                        total_days=bd.total_days,
                        original_estimated_date=None,
                        notes=event.notes,
                    )
                )

    # Apply one-time 'add' overrides for target_year
    for add_ov in add_overrides:
        if add_ov.target_event_id and add_ov.target_event_id in events_by_id:
            # Skip only if base target existed; otherwise add works independently
            pass
        assert add_ov.month is not None and add_ov.day is not None
        if not target_calendar.is_valid_date(target_year, add_ov.month, add_ov.day):
            continue
        start_jdn = target_calendar.to_jdn(target_year, add_ov.month, add_ov.day)
        title = _pick_localized_text(
            {},
            add_ov.title or add_ov.id,
            add_ov.localized_titles,
            add_ov.title,
            locale,
        )
        description = _pick_localized_text(
            {},
            add_ov.description or "",
            add_ov.localized_descriptions,
            add_ov.description,
            locale,
        )
        for idx in range(add_ov.duration_days):
            jdn = start_jdn + idx
            if year_start_jdn <= jdn <= year_end_jdn:
                occurrences.append(
                    EventOccurrence(
                        event_id=add_ov.target_event_id or add_ov.id,
                        country=country,
                        date=target_calendar.from_jdn(jdn),
                        title=title,
                        description=description,
                        category=add_ov.category or EventCategory.NATIONAL,
                        is_public_holiday=True
                        if add_ov.is_public_holiday is None
                        else add_ov.is_public_holiday,
                        is_non_working_day=True
                        if add_ov.is_non_working_day is None
                        else add_ov.is_non_working_day,
                        is_cultural_observance=False
                        if add_ov.is_cultural_observance is None
                        else add_ov.is_cultural_observance,
                        status=add_ov.status,
                        resolution_source=_resolution_source_for_override(add_ov),
                        source=add_ov.source,
                        source_url=add_ov.source_url,
                        day_index=idx + 1,
                        total_days=add_ov.duration_days,
                        original_estimated_date=None,
                        notes=add_ov.notes,
                    )
                )

    occurrences.sort(
        key=lambda occ: (
            occ.date.month,
            occ.date.day,
            not occ.is_non_working_day,
            not occ.is_public_holiday,
            occ.event_id,
        )
    )
    return tuple(occurrences)
