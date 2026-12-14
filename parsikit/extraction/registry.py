"""
parsikit.extraction.registry
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Lightweight extensible registry for entity extractor handlers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from parsikit.extraction.models import ExtractedMatch


@dataclass(frozen=True)
class CandidateMatch:
    """Internal candidate match with precedence priority prior to overlap resolution."""

    match: ExtractedMatch
    priority: int
    context_boost: int = 0


ExtractorFn = Callable[[str, str], list[CandidateMatch]]


class ExtractorRegistry:
    """Registry mapping entity type names to candidate extraction callables."""

    def __init__(self) -> None:
        self._extractors: dict[str, ExtractorFn] = {}

    def register(self, entity_type: str, extractor: ExtractorFn) -> None:
        """Register an extractor callable for `entity_type`."""
        key = str(entity_type).strip().lower()
        if not key:
            raise ValueError("Entity type name must be non-empty.")
        self._extractors[key] = extractor

    def registered_types(self) -> tuple[str, ...]:
        """Return tuple of registered entity type names."""
        return tuple(self._extractors.keys())

    def get(self, entity_type: str) -> ExtractorFn | None:
        """Return registered extractor for `entity_type`, if present."""
        return self._extractors.get(str(entity_type).strip().lower())
