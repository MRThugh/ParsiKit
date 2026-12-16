"""
parsikit.extraction.iranian
~~~~~~~~~~~~~~~~~~~~~~~~~~~
Universal Iranian Data Extractor for unstructured Persian, Arabic-digit, and
English text. Reuses parsikit.validators and parsikit.text masking helpers
without duplicating checksum algorithms or silently logging sensitive data.
"""

from __future__ import annotations

import re
from typing import Iterable

from parsikit.exceptions import ParsiKitError
from parsikit.extraction.models import ExtractedMatch, IranianEntityType
from parsikit.extraction.registry import CandidateMatch, ExtractorRegistry
from parsikit.text import mask_card, mask_mobile, mask_national_code
from parsikit.validators import (
    detect_bank_from_card,
    detect_bank_from_sheba,
    detect_landline_province,
    detect_mobile_operator,
    detect_national_code_location,
    extract_account_number_from_sheba,
    extract_bill_details,
    format_card_number,
    format_national_code,
    format_plate,
    format_postal_code,
    format_sheba,
    is_valid_bill_and_payment,
    is_valid_card_number,
    is_valid_corporate_id,
    is_valid_landline,
    is_valid_mobile,
    is_valid_national_code,
    is_valid_postal_code,
    is_valid_sheba,
    normalize_landline,
    normalize_mobile,
    parse_plate,
)

# Strictly 1-to-1 character translation so match.start()/end() map identically to original text.
_ONE_TO_ONE_NORM = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩يك", "01234567890123456789یک")

_TYPE_ALIASES: dict[str, str] = {
    "mobile": IranianEntityType.MOBILE.value,
    "mobile_number": IranianEntityType.MOBILE.value,
    "landline": IranianEntityType.LANDLINE.value,
    "fixed_line": IranianEntityType.LANDLINE.value,
    "phone": IranianEntityType.LANDLINE.value,
    "national_code": IranianEntityType.NATIONAL_CODE.value,
    "melli_code": IranianEntityType.NATIONAL_CODE.value,
    "corporate_id": IranianEntityType.CORPORATE_ID.value,
    "national_id": IranianEntityType.CORPORATE_ID.value,
    "bank_card": IranianEntityType.BANK_CARD.value,
    "card": IranianEntityType.BANK_CARD.value,
    "card_number": IranianEntityType.BANK_CARD.value,
    "sheba": IranianEntityType.SHEBA.value,
    "iban": IranianEntityType.SHEBA.value,
    "postal_code": IranianEntityType.POSTAL_CODE.value,
    "postal": IranianEntityType.POSTAL_CODE.value,
    "zip": IranianEntityType.POSTAL_CODE.value,
    "vehicle_plate": IranianEntityType.VEHICLE_PLATE.value,
    "plate": IranianEntityType.VEHICLE_PLATE.value,
    "bill": IranianEntityType.BILL.value,
    "bill_id": IranianEntityType.BILL.value,
}

# Compiled regex patterns operating on 1-to-1 normalized ASCII-digit text
_SHEBA_RE = re.compile(
    r"(?<![A-Za-z0-9])[Ii][Rr](?:[\s-]?\d{2})(?:[\s-]?\d{4}){5}(?:[\s-]?\d{2})?(?![A-Za-z0-9])"
)
_CARD_RE = re.compile(r"(?<!\d)(?:\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4})(?!\d)")
_MOBILE_RE = re.compile(
    r"(?<![\d+])(?:\+98|0098|98|0)[\s-]?9\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)"
)
_LANDLINE_RE = re.compile(
    r"(?<![\d+])(?:\+98|0098|98|0)[\s-]?[1-8]\d(?:[\s-]?\d{4}[\s-]?\d{4}|[\s-]?\d{8})(?!\d)"
)
_CORPORATE_RE = re.compile(r"(?<!\d)\d{11}(?!\d)")
_NATIONAL_CODE_RE = re.compile(r"(?<!\d)(?:\d{3}[\s-]\d{6}[\s-]\d|\d{10})(?!\d)")
_POSTAL_CODE_RE = re.compile(r"(?<!\d)(?:\d{5}[\s-]\d{5}|\d{10})(?!\d)")
_VEHICLE_PLATE_RE = re.compile(
    r"(?<!\d)\d{2}[\s-]*(?:[بجدسصطقلمنوهیتعپثشزفکگژDS]|الف)[\s-]*\d{3}(?:[\s-]*(?:ایران|Iran|iran)?[\s-]*\d{2})(?!\d)"
)
_BILL_PAIR_RE = re.compile(
    r"(?:شناسه\s*قبض|bill[\s_-]*id)?\s*[:：#-]?\s*(?P<bill>\d{6,13})"
    r"(?:[\s,/;|؛،-]+(?:شناسه\s*پرداخت|pay(?:ment)?[\s_-]*id)?\s*[:：#-]?\s*)(?P<pay>\d{6,13})",
    re.IGNORECASE,
)
_BILL_LABELLED_RE = re.compile(
    r"(?:شناسه\s*قبض|bill[\s_-]*id)\s*[:：#-]?\s*(?P<bill>\d{6,13})(?!\d)",
    re.IGNORECASE,
)

# Context cues for disambiguating 10-digit numbers (national_code vs postal_code)
_POSTAL_CONTEXT_RE = re.compile(r"(?:کد\s*پستی|پستی|postal|zip)", re.IGNORECASE)
_NATIONAL_CONTEXT_RE = re.compile(r"(?:کد\s*ملی|کدملی|شماره\s*ملی|national)", re.IGNORECASE)
_BILL_CONTEXT_RE = re.compile(r"(?:قبض|پرداخت|bill|pay)", re.IGNORECASE)


class InvalidExtractionTypeError(ParsiKitError, ValueError):
    """Raised when an unsupported entity type is requested in extraction."""


def _mask_sheba(norm_sheba: str) -> str:
    clean = norm_sheba.replace(" ", "").replace("-", "")
    if not clean:
        return ""
    if len(clean) == 26:
        return f"{clean[:4]}{'*' * 18}{clean[-4:]}"
    if len(clean) >= 20:
        return f"{clean[:4]}{'*' * (len(clean) - 8)}{clean[-4:]}"
    return "*" * max(4, min(len(clean), 19))


def _mask_landline(norm_phone: str) -> str:
    clean = "".join(c for c in norm_phone if c.isdigit())
    if not clean:
        return ""
    if len(clean) == 11:
        return f"{clean[:3]}****{clean[-4:]}"
    return "*" * max(4, min(len(clean), 11))


def _mask_digits_keep_edges(value: str, left: int = 3, right: int = 3) -> str:
    digits = "".join(c for c in value if c.isdigit())
    if not digits:
        return ""
    if len(digits) <= 6:
        keep_left = min(2, left) if len(digits) == 6 else 0
        keep_right = 1 if len(digits) == 6 else 0
        if keep_left + keep_right >= len(digits):
            return "*" * len(digits)
        right_part = digits[-keep_right:] if keep_right else ""
        return f"{digits[:keep_left]}{'*' * (len(digits) - keep_left - keep_right)}{right_part}"
    if len(digits) <= left + right:
        return "*" * len(digits)
    return f"{digits[:left]}{'*' * (len(digits) - left - right)}{digits[-right:]}"


def _mask_plate(norm_plate: str) -> str:
    parsed = parse_plate(norm_plate)
    if not parsed:
        return "********"
    return f"{parsed['part1']} {parsed['letter']} *** - ایران {parsed['province_code']}"


def _extract_shebas(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _SHEBA_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        norm_seg = m.group(0)
        compact = "".join(c for c in norm_seg.upper() if c.isalnum())
        if len(compact) != 26:
            continue
        valid = is_valid_sheba(compact)
        errors = () if valid else ("invalid_sheba_checksum",)
        normalized = format_sheba(compact, "clean") if valid else compact
        meta: dict[str, object] = {}
        if valid:
            bank = detect_bank_from_sheba(normalized)
            if bank:
                meta["bank"] = bank
            try:
                meta["account_number"] = extract_account_number_from_sheba(normalized)
            except ValueError:
                pass
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.SHEBA.value,
                    raw_value=raw_val,
                    normalized_value=normalized,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=_mask_sheba(normalized),
                    metadata=meta,
                ),
                priority=90,
            )
        )
    return results


def _extract_bank_cards(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _CARD_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        digits = "".join(c for c in m.group(0) if c.isdigit())
        if len(digits) != 16:
            continue
        valid = is_valid_card_number(digits)
        errors = () if valid else ("invalid_luhn_checksum",)
        meta: dict[str, object] = {}
        bank = detect_bank_from_card(digits)
        if bank:
            meta["bank"] = bank
        meta["formatted"] = format_card_number(digits)
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.BANK_CARD.value,
                    raw_value=raw_val,
                    normalized_value=digits,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=mask_card(digits),
                    metadata=meta,
                ),
                priority=80,
            )
        )
    return results


def _extract_vehicle_plates(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _VEHICLE_PLATE_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        parsed = parse_plate(m.group(0))
        valid = parsed is not None
        errors = () if valid else ("invalid_plate_structure",)
        normalized = format_plate(m.group(0), "clean") if valid else m.group(0)
        meta: dict[str, object] = dict(parsed) if parsed else {}
        if valid:
            meta["readable"] = format_plate(m.group(0), "readable")
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.VEHICLE_PLATE.value,
                    raw_value=raw_val,
                    normalized_value=normalized,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=_mask_plate(m.group(0)),
                    metadata=meta,
                ),
                priority=75,
            )
        )
    return results


def _extract_bills(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    covered_spans: list[tuple[int, int]] = []

    for m in _BILL_PAIR_RE.finditer(norm_text):
        bill_id = m.group("bill")
        pay_id = m.group("pay")
        # Require either valid checksum OR explicit bill/pay keyword in context to avoid false positives on arbitrary pairs
        full_slice = m.group(0)
        has_kw = bool(_BILL_CONTEXT_RE.search(norm_text[max(0, m.start() - 25) : m.end()]))
        valid = is_valid_bill_and_payment(bill_id, pay_id)
        if not valid and not has_kw:
            continue

        # Trim leading whitespace from span if optional prefix wasn't matched
        start, end = m.span()
        while start < end and raw_text[start].isspace():
            start += 1
        raw_val = raw_text[start:end]
        details = extract_bill_details(bill_id, pay_id)
        errors = () if valid else ("invalid_bill_checksum",)
        meta: dict[str, object] = {"bill_id": bill_id, "payment_id": pay_id}
        if details:
            meta.update(details)
        covered_spans.append((start, end))
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.BILL.value,
                    raw_value=raw_val,
                    normalized_value=f"{bill_id}:{pay_id}",
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=f"{_mask_digits_keep_edges(bill_id, 3, 2)}:{_mask_digits_keep_edges(pay_id, 2, 2)}",
                    metadata=meta,
                ),
                priority=85,
            )
        )

    for m in _BILL_LABELLED_RE.finditer(norm_text):
        start, end = m.span("bill")
        if any(not (end <= cs or start >= ce) for cs, ce in covered_spans):
            continue
        bill_id = m.group("bill")
        raw_val = raw_text[start:end]
        # Single bill ID check digit validation via extract_bill_details / mod11 check digit
        from parsikit.validators import _BILL_TYPES, _calculate_mod11_bill_checksum

        valid = _calculate_mod11_bill_checksum(bill_id[:-1]) == int(bill_id[-1])
        type_code = bill_id[-2]
        bill_type = _BILL_TYPES.get(type_code, "سایر قبوض")
        errors = () if valid else ("invalid_bill_id_checksum",)
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.BILL.value,
                    raw_value=raw_val,
                    normalized_value=bill_id,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=_mask_digits_keep_edges(bill_id, 3, 2),
                    metadata={"bill_id": bill_id, "type": bill_type, "type_code": type_code},
                ),
                priority=84,
            )
        )
    return results


def _extract_mobiles(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _MOBILE_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        compact = "".join(c for c in m.group(0) if c.isdigit() or c == "+")
        valid = is_valid_mobile(compact)
        normalized = normalize_mobile(compact, prefix="0") if valid else compact
        errors = () if valid else ("invalid_mobile_format",)
        meta: dict[str, object] = {}
        if valid:
            op = detect_mobile_operator(normalized)
            if op:
                meta["operator"] = op
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.MOBILE.value,
                    raw_value=raw_val,
                    normalized_value=normalized,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=mask_mobile(normalized),
                    metadata=meta,
                ),
                priority=70,
            )
        )
    return results


def _extract_landlines(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _LANDLINE_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        compact = "".join(c for c in m.group(0) if c.isdigit() or c == "+")
        valid = is_valid_landline(compact)
        province = detect_landline_province(compact) if valid else None
        # Require known province area code when validating landline candidates in free text
        is_valid_flag = bool(valid and province is not None)
        normalized = normalize_landline(compact, prefix="0") if valid else compact
        errors: tuple[str, ...]
        if not valid:
            errors = ("invalid_landline_format",)
        elif province is None:
            errors = ("unknown_landline_area_code",)
        else:
            errors = ()
        meta: dict[str, object] = {}
        if province:
            meta["province"] = province
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.LANDLINE.value,
                    raw_value=raw_val,
                    normalized_value=normalized,
                    start=start,
                    end=end,
                    is_valid=is_valid_flag,
                    validation_errors=errors,
                    masked_value=_mask_landline(normalized),
                    metadata=meta,
                ),
                priority=65,
            )
        )
    return results


def _extract_corporate_ids(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _CORPORATE_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        digits = m.group(0)
        # Skip obvious telephone prefixes starting with 09 (mobile) or 0[1-8] when landline
        valid = is_valid_corporate_id(digits)
        errors = () if valid else ("invalid_corporate_id_checksum",)
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.CORPORATE_ID.value,
                    raw_value=raw_val,
                    normalized_value=digits,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=_mask_digits_keep_edges(digits, 3, 3),
                    metadata={},
                ),
                priority=55,
            )
        )
    return results


def _extract_national_codes(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _NATIONAL_CODE_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        digits = "".join(c for c in m.group(0) if c.isdigit())
        if len(digits) != 10:
            continue
        valid = is_valid_national_code(digits)
        errors = () if valid else ("invalid_national_code_checksum",)
        prefix_ctx = norm_text[max(0, start - 25) : start]
        boost = 2 if _NATIONAL_CONTEXT_RE.search(prefix_ctx) else 0
        if "-" in raw_val and raw_val.count("-") == 2:
            boost += 2
        meta: dict[str, object] = {}
        if valid:
            meta["formatted"] = format_national_code(digits)
            loc = detect_national_code_location(digits)
            if loc:
                meta["location"] = loc
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.NATIONAL_CODE.value,
                    raw_value=raw_val,
                    normalized_value=digits,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=mask_national_code(digits),
                    metadata=meta,
                ),
                priority=45,
                context_boost=boost,
            )
        )
    return results


def _extract_postal_codes(raw_text: str, norm_text: str) -> list[CandidateMatch]:
    results: list[CandidateMatch] = []
    for m in _POSTAL_CODE_RE.finditer(norm_text):
        start, end = m.span()
        raw_val = raw_text[start:end]
        digits = "".join(c for c in m.group(0) if c.isdigit())
        if len(digits) != 10:
            continue
        valid = is_valid_postal_code(digits)
        errors = () if valid else ("invalid_postal_code_format",)
        prefix_ctx = norm_text[max(0, start - 25) : start]
        boost = 3 if _POSTAL_CONTEXT_RE.search(prefix_ctx) else 0
        if "-" in raw_val and raw_val.count("-") == 1:
            boost += 2
        meta: dict[str, object] = {}
        if valid:
            meta["formatted"] = format_postal_code(digits)
        results.append(
            CandidateMatch(
                match=ExtractedMatch(
                    type=IranianEntityType.POSTAL_CODE.value,
                    raw_value=raw_val,
                    normalized_value=digits,
                    start=start,
                    end=end,
                    is_valid=valid,
                    validation_errors=errors,
                    masked_value=_mask_digits_keep_edges(digits, 3, 3),
                    metadata=meta,
                ),
                priority=44,
                context_boost=boost,
            )
        )
    return results


def build_default_iranian_registry() -> ExtractorRegistry:
    """Create the default ExtractorRegistry with all 9 Iranian entity extractors."""
    reg = ExtractorRegistry()
    reg.register(IranianEntityType.SHEBA.value, _extract_shebas)
    reg.register(IranianEntityType.BILL.value, _extract_bills)
    reg.register(IranianEntityType.BANK_CARD.value, _extract_bank_cards)
    reg.register(IranianEntityType.VEHICLE_PLATE.value, _extract_vehicle_plates)
    reg.register(IranianEntityType.MOBILE.value, _extract_mobiles)
    reg.register(IranianEntityType.LANDLINE.value, _extract_landlines)
    reg.register(IranianEntityType.CORPORATE_ID.value, _extract_corporate_ids)
    reg.register(IranianEntityType.NATIONAL_CODE.value, _extract_national_codes)
    reg.register(IranianEntityType.POSTAL_CODE.value, _extract_postal_codes)
    return reg


_DEFAULT_IRANIAN_REGISTRY = build_default_iranian_registry()


def _normalize_requested_types(
    types: Iterable[str | IranianEntityType] | None,
    registry: ExtractorRegistry,
) -> tuple[str, ...]:
    if types is None:
        return registry.registered_types()
    if isinstance(types, (str, IranianEntityType)):
        items: Iterable[str | IranianEntityType] = [types]
    else:
        items = types

    resolved: list[str] = []
    seen: set[str] = set()
    valid_registered = set(registry.registered_types())

    for item in items:
        raw_key = item.value if isinstance(item, IranianEntityType) else str(item).strip().lower()
        canonical = _TYPE_ALIASES.get(raw_key, raw_key)
        if canonical not in valid_registered:
            supported = ", ".join(sorted(valid_registered))
            raise InvalidExtractionTypeError(
                f"Unsupported extraction entity type '{item}'. Supported types: {supported}."
            )
        if canonical not in seen:
            seen.add(canonical)
            resolved.append(canonical)
    return tuple(resolved)


def _spans_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return not (a_end <= b_start or b_end <= a_start)


def extract_iranian_data(
    text: str,
    *,
    types: Iterable[str | IranianEntityType] | None = None,
    include_invalid: bool = False,
    deduplicate: bool = True,
    mask: bool = False,
    registry: ExtractorRegistry | None = None,
) -> list[ExtractedMatch]:
    """Extract structured Iranian identifiers and financial/telecom entities from raw text.

    Args:
        text: Unstructured input text (supports Persian, Arabic-Indic, and English digits).
        types: Optional subset of entity types to extract (e.g. ``["mobile", "sheba"]``).
        include_invalid: If True, also include structurally matched candidates whose checksum failed.
        deduplicate: If True (default), keep only the first occurrence per ``(type, normalized_value)``.
        mask: If True, keep ``masked_value`` populated; if False, still preserves clean None or masked output?
            When ``mask=False``, ``masked_value`` is ``None`` to avoid unnecessary masking allocations;
            when ``mask=True``, ``masked_value`` contains a safely redacted representation.
        registry: Optional custom ``ExtractorRegistry`` instance.

    Returns:
        List of ``ExtractedMatch`` instances sorted by ``(start, end)``.
    """
    if not text or not isinstance(text, str):
        return []

    active_registry = registry or _DEFAULT_IRANIAN_REGISTRY
    target_types = _normalize_requested_types(types, active_registry)
    if not target_types:
        return []

    norm_text = text.translate(_ONE_TO_ONE_NORM)
    candidates: list[CandidateMatch] = []

    for entity_type in target_types:
        extractor = active_registry.get(entity_type)
        if extractor is None:
            continue
        for cand in extractor(text, norm_text):
            if cand.match.is_valid or include_invalid:
                candidates.append(cand)

    if not candidates:
        return []

    # Rank candidates by:
    # 1. Valid candidates ahead of invalid candidates
    # 2. Structural priority + contextual boost (so Sheba/Card/Bill beats substrings; context breaks 10-digit ties)
    # 3. Longer span length
    # 4. Earlier start position
    candidates.sort(
        key=lambda c: (
            not c.match.is_valid,
            -(c.priority + c.context_boost),
            -(c.match.end - c.match.start),
            c.match.start,
        )
    )

    accepted: list[ExtractedMatch] = []
    accepted_spans: list[tuple[int, int]] = []

    for cand in candidates:
        m = cand.match
        if any(_spans_overlap(m.start, m.end, s, e) for s, e in accepted_spans):
            continue
        accepted_spans.append((m.start, m.end))
        final_match = (
            m
            if mask
            else ExtractedMatch(
                type=m.type,
                raw_value=m.raw_value,
                normalized_value=m.normalized_value,
                start=m.start,
                end=m.end,
                is_valid=m.is_valid,
                validation_errors=m.validation_errors,
                masked_value=None,
                metadata=m.metadata,
            )
        )
        accepted.append(final_match)

    # Sort back into document appearance order
    accepted.sort(key=lambda m: (m.start, m.end))

    if deduplicate:
        deduped: list[ExtractedMatch] = []
        seen_keys: set[tuple[str, str]] = set()
        for item in accepted:
            key = (item.type, item.normalized_value)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            deduped.append(item)
        return deduped

    return accepted
