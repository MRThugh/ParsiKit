# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Hardened
- **GUI Input Binding (`parsikit.gui`)**: Preserved existing Tkinter callbacks (`add="+"`), filtered non-editing navigation, Alt/Control shortcuts, and OS IME layout switches, fixed live `smart_spacing` trailing spaces and partial `"I"`/`"IR"` Sheba typing, switched text cursor mapping to `difflib.SequenceMatcher`, added Qt UTF-16 offset conversion and minimal-diff undo preservation, added verified adapters for `tk.Text`, `ctk.CTkTextbox`, `QTextEdit`, and `QPlainTextEdit`, and detached Qt `QShortcut` parents on `unbind_persian_input()`.
- **Masking Security & Domain Models (`parsikit.text`, `parsikit.models`, `parsikit.extraction.iranian`)**: Enforced `mask_char` validation, removed 10-digit invalid mobile partial exposure (`"0912345678"` now full-masks to `"**********"`), unified conservative full-masking fallback on short/malformed/whitespace inputs across mobile/card/national code/email, raised `Sheba` exception/extraction edge thresholds (`>= 20`), tightened landline edge masking (`11` digits), and eliminated `< 6`-digit masking bypasses in domain model exceptions.
- **Verification, Benchmarks & 4-Language Docs**: Expanded unit/security/regression/integration suites (with `QT_QPA_PLATFORM=offscreen` and real-Tk probes cleanly gated), added simulated widget-dispatch benchmarks, synchronized all 4 documentation editions (`en`, `fa`, `fa-AF`, `tg`) and `README.tg.md`, and strengthened `scripts/validate_docs.py` with API/consistency checks.

---

## [3.3.3] - 2026-12-14

### Added
- **Modular Multi-Country Calendar Engine (`parsikit.calendar`)**:
  - Independent pure-Python architecture separating calendar math (`core`, `systems`), country profiles (`IR`, `AF`, `TJ`), recurrence generation (`fixed_date`, `date_range`, `nth_weekday`, `gregorian_fixed`, `solar_hijri_fixed`, `one_time`, `cross_calendar`, `lunar_estimated`), official yearly overrides, O(1) indexed lookup (`YearEventIndex` backed by `ThreadSafeLRUCache`), and 5-locale localization (`en`, `fa-IR`, `fa-AF`, `ps-AF`, `tg-TJ`).
  - Astronomical Iranian Solar Hijri year-boundary math (`52.5° E` Tehran apparent solar noon via Jean Meeus Ch. 27 + Espenak & Meeus Delta-T), cross-verified across `1300–1500 SH` against University of Tehran Calendar Center and Borkowski (1996).
  - Afghan Solar Hijri calendar supporting `"standard"`, `"kabul_astronomical"` (`69.1833° E`), and `"arithmetic_33"` modes with Dari and Pashto localization.
  - Tajikistan Gregorian civil calendar with Monday-start weeks, Saturday/Sunday weekends, working vs. non-working official holiday distinction, and Council of Ulema lunar holiday overrides.
  - Strict dataset schema validation (`JsonEventRepository.validate_all_datasets`) and `importlib.resources` resource loading.
- **Universal Iranian Data Extractor (`parsikit.extraction`)**:
  - `extract_iranian_data()` supporting 9 Iranian entity types (`mobile`, `landline`, `national_code`, `corporate_id`, `bank_card`, `sheba`, `postal_code`, `vehicle_plate`, `bill`) across Persian, Arabic-Indic, and English digits with exact `start`/`end` offsets, overlap suppression, deduplication, masking, and zero silent PII logging.
- **Tests, Benchmarks & Four-Language Docs**:
  - Added calendar system, engine/dataset, extraction, and v3.3.3 integration test suites, reproducible `benchmarks/calendar_benchmark.py`, `examples/calendar_and_extraction_demo.py`, and updated `en`, `fa`, `fa-AF`, and `tg` documentation (`100` localized pages).

### Compatibility
- Preserved 100% backward compatibility with all existing public APIs, including `parsikit.datetime` and all exports from `parsikit.__init__`.

---

## [3.3.2] - 2026-12-11

### Fixed
- **Pydantic v2 Validation & JSON Deserialization (`parsikit/models.py`)**: Replaced deprecated/incompatible `core_schema.general_plain_validator_function(cls._validate_pydantic)` (which failed with `TypeError: PydanticValidationMixin._validate_pydantic() takes 2 positional arguments but 3 were given`) with `core_schema.no_info_plain_validator_function(cls._validate_pydantic)`, wrapped `json_schema` with `core_schema.no_info_after_validator_function(cls._validate_pydantic, core_schema.str_schema())` so `model_validate_json()` and `TypeAdapter.validate_json()` instantiate and validate domain models instead of returning raw `str`, and rejected non-string types cleanly in `_validate_pydantic`.
- **Model vs. Functional Validator Parity (`parsikit/models.py`)**: Fixed `NationalCode`, `BankCard`, and `Sheba` to validate `self._raw` via `is_valid_national_code`, `is_valid_card_number`, and `is_valid_sheba` before relying on stripped characters, rejecting under-length codes (e.g. `"27"`) and trailing/embedded letters or symbols.
- **Type-Safe `StringLikeMixin` Comparisons (`parsikit/models.py`)**: Returned `NotImplemented` for non-`(str, StringLikeMixin)` operands in `__eq__`, `__lt__`, `__le__`, `__gt__`, and `__ge__` so `PersianText("None") == None` evaluates to `False`.
- **GUI Postal Code Arabic Digits (`parsikit/gui.py`)**: Fixed typo (`'89'` -> `'٨٩'`) in `_format_postal_code` digit translation table.
- **Developer Output Formatting (`parsikit/dev.py`)**: Fixed non-empty dict opening brace (`{}` -> `{`) in `pretty_print()` and added `Has Persian Digits` row to `debug_text()`.
- **Persian Text Processing (`parsikit/text.py`)**: Normalized Arabic `ي`/`ى`/`ك` and `یک‌صد` in `words_to_number()`, and restricted `_PREFIX_PATTERNS` and `_SUFFIX_PATTERNS` to horizontal whitespace so newlines are never converted into ZWNJs.
- **Calendar & Relative Time Validation (`parsikit/datetime.py`)**: Enforced exact per-month day limits in `gregorian_to_jalali` and `jalali_to_gregorian` (accounting for Gregorian and Jalali leap years), and matched input `tzinfo` in `humanize_relative_time` when `reference=None`.
- **Validator & Currency Edge Cases (`parsikit/validators.py`, `parsikit/currency.py`)**: Normalized Arabic `ي`/`ك` in `parse_plate()`, safely returned `None` for non-string inputs in `detect()`, imported `Any` for runtime `typing.get_type_hints()` compatibility on `add_tax_and_toll`, and rejected negative tax or interest rates.

### Security
- **FixedLine Exception Masking (`parsikit/models.py`)**: Masked invalid landline numbers in `FixedLine` `ValidationError` messages to prevent raw phone digits from leaking into logs or stack traces.

### Added
- **Pydantic v2 & v3.3.2 Test Coverage**: Added `tests/unit/test_pydantic.py` covering all seven domain models (`PersianText`, `NationalCode`, `MobileNumber`, `FixedLine`, `BankCard`, `Sheba`, `VehiclePlate`) across `BaseModel`, `TypeAdapter`, JSON roundtrips, JSON schema, type mismatches, and masked error messages, plus `tests/regression/test_v332_regressions.py`.

### Documentation
- **Four-Language Accuracy & Pydantic v2 Updates**: Updated English (`en`), Persian (`fa`), Dari (`fa-AF`), and Tajik (`tg`) READMEs and documentation pages to `3.3.2`, aligned `models.md` and `web_backends.md` examples with actual domain model methods/properties (`to_national()`, `to_international()`, `.bank`, `.clean`, `standardize()`, `strip_diacritics()`), and added `docs/development/RELEASE_AUDIT_3.3.2.md`.

### Packaging
- **Metadata & Source Distribution Sync**: Synchronized version `3.3.2` across `parsikit/__init__.py`, `pyproject.toml`, and `setup.py`, added explicit `license="MIT"` in `setup.py`, declared Python `3.10`–`3.13` classifiers and optional `[project.optional-dependencies] pydantic`, included `README.fa-AF.md` and `README.tg.md` in `MANIFEST.in`, explicitly excluded release archives (`*.zip`, `*.tar.gz`, `*.whl`) and caches (`.pytest_cache`, `.coverage`) from source distributions, and added `twine check` + Pydantic v2 checks to CI.

---

## [3.3.1] - 2026-10-10

### Fixed
- **Terminal Color Detection & Windows Compatibility**: Replaced invalid `sys.environ` call with `os.environ` in `_supports_color()` (`parsikit/dev.py`) and added compliant support for `NO_COLOR`, `FORCE_COLOR`, Windows Terminal (`WT_SESSION`), ConEmu, and Windows 10+ ANSI console.
- **Zero-Padding in PersianFormatter**: Fixed visual width padding in `PersianFormatter` when formatting integers with zero-padding (e.g. `{:05d}`).
- **National Code Length Validation**: Enforced 8 to 10 digit boundary for Iranian national codes (up to 2 leading zeros omitted) in `is_valid_national_code`, rejecting under-length strings (such as `"27"`) and strings with letters or disallowed symbols.
- **Strict Character Sanitization in Validators**: Fixed `is_valid_mobile`, `is_valid_landline`, `is_valid_card_number`, `is_valid_postal_code`, `is_valid_sheba` to reject strings with unexpected alphabetic characters or symbols.
- **Domain Model Comparison**: Added rich comparison operators (`<, <=, >, >=`) to `StringLikeMixin` in `parsikit/models.py` allowing direct sorting with `sorted()`.
- **Non-Strict Property Fallbacks**: Prevented unhandled exceptions in `BankCard.formatted`, `BankCard.masked`, `Sheba.formatted`, `Sheba.account_number`, and `NationalCode.formatted` when initialized with `strict=False`.
- **Date Boundary Validation**: Added explicit month (1-12) and day (1-31) validation in `gregorian_to_jalali` and `jalali_to_gregorian` raising `ValueError` instead of unhandled `IndexError`.
- **Tax Breakdown Option**: Added `breakdown=False` optional parameter to `add_tax_and_toll` returning detailed breakdown dict `{"base", "tax", "rate", "total"}` when `breakdown=True`.
- **Python 3.10/3.11 Compatibility**: Resolved fatal `SyntaxError` in `parsikit/dev.py` caused by backslash expression in f-strings (PEP 701, which only applies to Python >=3.12).
- **Jalali Leap Year Calculation**: Fixed astronomical leap year calculation in `is_jalali_leap()` (`parsikit/datetime.py`) to align with the astronomical Solar Hijri cycle (e.g. 1399 and 1403 are leap years; 1400 and 1404 are normal years) and `jalali_to_gregorian`.
- **Postal Code Formatting Layout**: Corrected `format_postal_code()` in `parsikit/validators.py` from 3-6-1 (`XXX-XXXXXX-X`) to the official Iranian postal standard 5-5 layout (`XXXXX-XXXXX`).
- **Persian Formatter Grouping Separators**: Fixed `PersianFormatter` in `parsikit/dev.py` to localize thousand-grouping commas from ASCII `,` to Persian comma `،` when `:fa` or `:p` formatting specs are used.
- **Transliteration Dictionary (`slugify`)**: Added common Persian word `"نسخه": "neskheh"` to `_COMMON_WORDS_PINGLISH` in `parsikit/text.py`.
- **Relative Time Persian Numerals**: Fixed `humanize_relative_time()` in `parsikit/datetime.py` to format relative minute and hour counts using localized Persian digits rather than ASCII digits.
- **Text Inspection Numeral Detection**: Fixed `inspect_text()` in `parsikit/dev.py` to differentiate between ASCII Latin digits (`has_english_digits`) and Persian digits (`has_persian_digits`).
- **PII Security in Exceptions**: Sanitized `InvalidCardNumberError`, `InvalidNationalCodeError`, `InvalidMobileError`, and `InvalidShebaError` exception messages in `parsikit/models.py` to eliminate exposure of raw card numbers, national codes, and mobile numbers in exception messages and log traces.
- **Safe Masking Fallbacks**: Improved masking utilities (`mask_card`, `mask_mobile`, `mask_national_code`) to safely handle short or malformed inputs without leaking substrings.

### Added
- **Smart Typing & Cursor Preservation**: Implemented content-based relative cursor tracking in `parsikit/gui.py` (`_compute_text_cursor_pos` and `_compute_structured_cursor_pos`), eliminating cursor jumping during middle or end editing across Tkinter, CustomTkinter, and Qt (`QLineEdit`, `QTextEdit`, `QPlainTextEdit`).
- **Safe Unbinding**: Added `unbind_persian_input(widget)` for clean disconnection of event traces, listeners, and Qt signals.
- **Typing Options**: Added `digit_style`, `smart_spacing`, `snippets` dictionary expansion, and `enable_shortcuts` (Shift+Space for ZWNJ in Tkinter) to `bind_persian_input`.
- **Bidirectional Keyboard Layout Correction**: Enhanced `correct_keyboard_layout` with `to="persian"|"english"|"auto"`, reverse QWERTY mapping, CapsLock handling, and preservation of already-correct Persian.
- **Digits Normalization**: Added `normalize_digits` to convert digits across Latin, Persian, and Arabic-Indic Unicode blocks to a specified target script (`"persian"`, `"english"`, or `"arabic"`).
- **Smart Persian Spacing**: Added `smart_persian_spacing` with URL, email, and quotation protection.
- **Snippet Expansion**: Added `expand_snippets` with word boundary enforcement.
- **Persian Digits in format_jalali**: Added `persian_digits=True` option to `format_jalali`.
- **Masked Property on Models**: Added `.masked` property to `BankCard`, `MobileNumber`, and `NationalCode` domain models for safe logging and administration interfaces.
- **Reorganized Modular Test Suite**: Structured automated tests into `tests/unit/`, `tests/integration/`, `tests/regression/`, `tests/security/`, and `tests/fixtures/`.
- **Synthetic Test Fixtures**: Created `tests/fixtures/synthetic_data.py` providing valid synthetic test fixtures that do not expose real customer PII.
- **Bilingual Documentation**: Comprehensive, navigable documentation across 4 languages (`en`, `fa`, `fa-AF`, `tg`), including tutorials, guides, and complete API references.
- **Runnable Examples**: Standalone educational demonstrations in canonical `examples/` directory.
- **Continuous Integration**: Added GitHub Actions workflow (`.github/workflows/ci.yml`) testing Python 3.10, 3.11, 3.12, and 3.13.

---

## [3.3.0] - 2026-04-12

### Added
- **Developer Utilities & Diagnostics**: Added `parsikit.dev` with `pformat`, `persian_fstring`, `inspect_text`, `debug_text`, and `validate_batch`.
- **Visual Width Awareness**: Visual length calculation accounting for Zero-Width Non-Joiners (ZWNJ) and Arabic diacritics.
- **Thread-Safe Caching**: Introduced `parsikit.cache` thread-safe LRU-like cache for expensive number-to-words transformations.
- **Centralized Configuration**: Added `parsikit.config` (`ParsiKitConfig`) to configure default tax rates, default currencies, and caching.
- **Object-Oriented Domain Models**: Added `PersianText`, `NationalCode`, `MobileNumber`, `FixedLine`, `BankCard`, `Sheba`, and `VehiclePlate` with native Pydantic v2 support.
- **Sensitive Data Masking**: Added `mask_mobile`, `mask_card`, `mask_national_code`, and `mask_email`.
- **Smart Data Classifier**: Added `detect()` utility in `parsikit.validators`.

---

## [3.2.0] - 2025-11-05

### Added
- Currency conversion utilities (`rial_to_toman`, `toman_to_rial`).
- Formatted currency string generators with Persian digits (`format_currency`).
- Value-Added Tax (VAT) computation (`add_tax_and_toll`).
- Loan installment amortization calculations (`calculate_installments`).

---

## [3.1.0] - 2025-08-20

### Added
- Astronomical Solar Hijri (Jalali) to Gregorian conversions (`gregorian_to_jalali`, `jalali_to_gregorian`).
- Jalali month name lookups and leap year detection.
- Persian relative-time humanization (`humanize_relative_time`).
- Words-to-number parser (`words_to_number`).

---

## [3.0.0] - 2025-05-15

### Added
- Initial unified architecture for ParsiKit Persian text processing, national code validation, and telephone number handling.
