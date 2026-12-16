# `parsikit.extraction` — Universal Iranian Data Extractor

`parsikit.extraction` scans unstructured Persian, Arabic-digit, and English text for Iranian identifiers and financial/telecom patterns while reusing `parsikit.validators` and `parsikit.text` masking rules.

---

## Supported Entity Types (`IranianEntityType`)

| Entity Type | Description | Validation Reused |
|---|---|---|
| `"mobile"` | Iranian mobile numbers (`09...`, `+989...`, `00989...`, `989...`) | `is_valid_mobile`, `normalize_mobile` |
| `"landline"` | Iranian fixed-line area-coded numbers (`021...`, `+9821...`) | `is_valid_landline`, `detect_landline_province` |
| `"national_code"` | 10-digit Iranian National Code (`کد ملی`) | `is_valid_national_code`, `format_national_code` |
| `"corporate_id"` | 11-digit Legal Entity National ID (`شناسه ملی اشخاص حقوقی`) | `is_valid_corporate_id` |
| `"bank_card"` | 16-digit Iranian bank card numbers (Luhn + BIN detection) | `is_valid_card_number`, `detect_bank_from_card` |
| `"sheba"` | 26-char Iranian Sheba IBAN (`IR...` + Modulo 97-10) | `is_valid_sheba`, `detect_bank_from_sheba` |
| `"postal_code"` | 10-digit Iranian postal codes (`کد پستی`) | `is_valid_postal_code`, `format_postal_code` |
| `"vehicle_plate"` | National Iranian vehicle plates (`پلاک ملی`) | `parse_plate`, `format_plate` |
| `"bill"` | Paired or labelled utility Bill ID & Payment ID (`شناسه قبض/پرداخت`) | `is_valid_bill_and_payment`, `extract_bill_details` |

---

## Function Signature

```python
from parsikit.extraction import extract_iranian_data

matches = extract_iranian_data(
    text,
    types=None,           # Optional iterable of entity types to extract
    include_invalid=False, # Include failed checksum candidates when True
    deduplicate=True,     # Deduplicate by (type, normalized_value)
    mask=False,           # Populate masked_value on ExtractedMatch when True
)
```

---

## `ExtractedMatch` Fields

- `type: str` — Canonical entity type name.
- `raw_value: str` — Exact substring slice matching `text[start:end]`.
- `normalized_value: str` — Standardized ASCII form (e.g., `"09123456789"`, `"IR06..."`).
- `start: int`, `end: int` — Exact character offsets in the original input `text`.
- `is_valid: bool` — Result of authoritative format/checksum validation.
- `validation_errors: tuple[str, ...]` — Structured failure codes when `is_valid=False`.
- `masked_value: str | None` — Safe masked string when `mask=True`.
- `metadata: dict[str, Any]` — Enriched details (bank, mobile operator, province, bill amount/type, etc.).

---

## Privacy & Overlap Guarantees

- **Zero Automatic Logging:** Extraction never writes sensitive PII (`raw_value`, cards, Sheba, national codes) to Python logs.
- **Conservative Masking (`mask=True`):** Reuses `parsikit.text` masking rules (full-masking invalid/short mobile or national-code candidates, keeping Sheba edges only for lengths `>= 20`, keeping landline edges only for exact 11-digit numbers, and enforcing multi-digit masking on 6-digit bill IDs). Note that masking is intended for display/log redaction, not cryptographic anonymization.
- **Overlap Suppression:** Higher-specificity structures (such as 26-char Sheba IBANs or 16-digit cards) suppress nested digit substrings so inner digits are never misclassified as national or postal codes.
