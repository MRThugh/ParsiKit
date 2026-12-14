"""
parsikit.calendar.events
~~~~~~~~~~~~~~~~~~~~~~~~
Event repository, recurrence generation, override resolution, and indexed lookup.
"""

from __future__ import annotations

from parsikit.calendar.events.indexing import (
    YearEventIndex,
    build_year_event_index,
    clear_event_index_cache,
    get_event_index_cache_info,
)
from parsikit.calendar.events.recurrence import generate_event_occurrences_for_year
from parsikit.calendar.events.repository import (
    JsonEventRepository,
    get_default_repository,
    load_dataset_schema,
    validate_dataset_dicts,
    validate_workdays_payload,
)
from parsikit.calendar.events.resolver import resolve_year_occurrences

__all__ = [
    "YearEventIndex",
    "build_year_event_index",
    "clear_event_index_cache",
    "get_event_index_cache_info",
    "generate_event_occurrences_for_year",
    "JsonEventRepository",
    "get_default_repository",
    "load_dataset_schema",
    "validate_dataset_dicts",
    "validate_workdays_payload",
    "resolve_year_occurrences",
]
