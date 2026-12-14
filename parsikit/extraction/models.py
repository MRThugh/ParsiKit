"""
parsikit.extraction.models
~~~~~~~~~~~~~~~~~~~~~~~~~~
Structured domain models for Universal Iranian Data Extraction.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class IranianEntityType(str, Enum):
    """Canonical entity types supported by the Iranian data extractor."""

    MOBILE = "mobile"
    LANDLINE = "landline"
    NATIONAL_CODE = "national_code"
    CORPORATE_ID = "corporate_id"
    BANK_CARD = "bank_card"
    SHEBA = "sheba"
    POSTAL_CODE = "postal_code"
    VEHICLE_PLATE = "vehicle_plate"
    BILL = "bill"


@dataclass(frozen=True, slots=True)
class ExtractedMatch:
    """Represents a single structured entity extracted from raw text."""

    type: str
    raw_value: str
    normalized_value: str
    start: int
    end: int
    is_valid: bool
    validation_errors: tuple[str, ...] = ()
    masked_value: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
