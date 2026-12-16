# Guide: Form Validation & Sensitive Data Security

Handling Personally Identifiable Information (PII) such as national identification numbers, credit card numbers, and phone numbers requires strict security controls to prevent exposure in application logs, APM systems, and customer service dashboards.

---

## 1. Input Sanitization Before Storage

Always sanitize text input from web forms before storing it in databases:

```python
import parsikit

def sanitize_user_input(raw_full_name: str, raw_address: str):
    return {
        "full_name": parsikit.clean_text(raw_full_name),
        "address": parsikit.beautify_persian_spacing(parsikit.clean_text(raw_address)),
    }
```

---

## 2. Preventing PII Leakage in Logs

When logging user transactions, NEVER log raw card numbers or national codes. Use the `.masked` property or `mask_*` functions:

```python
import logging
import parsikit

logger = logging.getLogger("payment")

def process_payment(card_number_raw: str, national_code_raw: str):
    card = parsikit.BankCard(card_number_raw)
    nc = parsikit.NationalCode(national_code_raw)

    # SECURE: Log only masked representations
    logger.info(
        "Initiating payment for user (National Code: %s) using Card: %s (%s)",
        nc.masked,
        card.masked,
        card.bank["name"] if card.bank else "Unknown",
    )
```

---

## 3. Safe Exception Handling

Exceptions like `InvalidCardNumberError`, `InvalidNationalCodeError`, `InvalidMobileError`, `InvalidShebaError`, and `InvalidPlateError` sanitize invalid inputs by default so raw secret numbers do not leak into stack traces or APM logs (with conservative full-masking on short or malformed inputs).

> **Redaction & Validation Scope:** ParsiKit's `mask_*` helpers and `.masked` properties prevent casual PII exposure in logs and UI views; they are display/logging redaction utilities, not cryptographic encryption or anonymization. Note that `mask_card()` checks 16-digit structure (not Luhn), `mask_national_code()` checks 8–10 digit structure (not modulo-11), and `mask_email()` checks structural local/domain-label syntax (not full RFC 5322) while returning `"***@***"` on malformed domains or control characters; use validators/domain models (`BankCard`, `NationalCode`, `is_valid_*`) for strict validation.

```python
import parsikit

try:
    card = parsikit.BankCard("6037991122339999")  # Invalid Luhn
except parsikit.InvalidCardNumberError as exc:
    # exc message is safe and contains no sensitive PII
    logger.warning("Payment validation failed: %s", exc)
```
