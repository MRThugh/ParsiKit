"""
parsikit.extraction
~~~~~~~~~~~~~~~~~~~
Universal Iranian Data Extraction subsystem for unstructured Persian/English text.
"""

from __future__ import annotations

from parsikit.extraction.iranian import (
    InvalidExtractionTypeError,
    build_default_iranian_registry,
    extract_iranian_data,
)
from parsikit.extraction.models import ExtractedMatch, IranianEntityType
from parsikit.extraction.registry import CandidateMatch, ExtractorRegistry

__all__ = [
    "extract_iranian_data",
    "ExtractedMatch",
    "IranianEntityType",
    "ExtractorRegistry",
    "CandidateMatch",
    "build_default_iranian_registry",
    "InvalidExtractionTypeError",
]
