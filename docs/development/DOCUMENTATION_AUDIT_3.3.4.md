# Documentation Synchronization Audit: ParsiKit 3.3.4 (Complete Inventory)

**Scope:** Complete repository-wide documentation audit and synchronization across **all 5 READMEs** (`README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `docs/README.md`), `CHANGELOG.md`, `scripts/validate_docs.py`, `examples/*.py`, and **all 100 localized documentation pages** (`25` canonical pages × `4` languages: `en`, `fa`, `fa-AF`, `tg`).  
**Baseline Package Version:** `3.3.3` (`parsikit/__init__.py:__version__`, kept unchanged per task scope).

---

## 1. Summary of Findings & Applied Fixes

1. **Stale Version References (`3.3.2` claiming to be current):**
   - Removed stale `3.3.2` output/version claims in `docs/{fa,fa-AF,tg}/installation.md`, `docs/*/troubleshooting.md`, `docs/*/faq.md`, `docs/*/guides/forms_and_security.md`, and `docs/{en,fa}/api/reshaper.md`. Verified `0` remaining `"3.3.2"` references across `docs/{en,fa,fa-AF,tg}/*.md`.
2. **All 5 READMEs Synchronized (`README*.md` + `docs/README.md`):**
   - Added missing Cross-Framework GUI Binding (`bind_persian_input`) section to `README.tg.md`.
   - Added explicit optional external GUI dependency notes, `mask_email` structural domain/control-char masking behavior (`"***@***"`), and display/logging redaction caveats across `README.md`, `README.fa.md`, `README.fa-AF.md`, and `README.tg.md`.
   - Updated `docs/README.md` to index `AUDIT_GUI_MASKING_3.3.4.md`, `DOCUMENTATION_AUDIT_3.3.4.md`, and `FINAL_REMEDIATION_REPORT_3.3.4.md`, plus runtime & masking scope notes.
3. **Masking Policy & Structural-vs-Checksum Precision:**
   - Synchronized `api/text.md`, `troubleshooting.md`, `guides/forms_and_security.md`, and `tutorials/text_processing.md` across all 4 languages to document:
     - `mask_mobile`: official `is_valid_mobile` formats only (`0912***6789`); invalid 10-digit `"0912345678"` -> `"**********"`.
     - `mask_card`: 16-digit structural check (explicitly NOT Luhn checksum validation); malformed/control inputs -> full mask.
     - `mask_national_code`: 8–10 digit structural check (explicitly NOT modulo-11 checksum validation); `< 8` / `> 10` / control inputs -> full mask.
     - `mask_email`: structural local (`<= 64`) and domain-label (`<= 253`, multi-label `1..63`, alphabetic TLD `>= 2`, IDNA-valid for non-ASCII, NOT full RFC 5322) checks, pre-strip control/format char rejection (`\n`, `\r`, `\x00`, `\u200c`), malformed `@` strings -> `"***@***"`, `@`-less control-free strings trimmed (`"not-an-email"`), `@`-less strings with control chars full-masked.
     - Non-cryptographic display/logging redaction caveat across `api/text.md`, `guides/forms_and_security.md`, and `README*.md`.
   - Updated `api/models.md` and `api/extraction.md` for `Sheba` `>= 20` edge threshold, `_mask_landline` 11-digit threshold, `< 6` raw bypass removal, `VehiclePlate` masked exceptions, and `strict=False` `.masked`.
4. **GUI Documentation Parity & Honest Compatibility Claims:**
   - Synchronized `api/dev_and_gui.md` and `guides/gui_integration.md` across all 4 languages with exact signatures (`digit_style: None | "persian" | "english" | "native" | "none"`, `enable_shortcuts: bool = False`), all 5 `input_type` values (`"text"`, `"national_code"`, `"card_number"`, `"postal_code"`, `"sheba"`), `tk.Text`/`CTkEntry`/`CTkTextbox`/`QTextEdit`/`QPlainTextEdit`, optional external toolkit installation, and headless `QT_QPA_PLATFORM=offscreen` notes.
5. **Automated Enforcement (`scripts/validate_docs.py`):**
   - Added validation for `docs/README.md`, `CHANGELOG.md` `## [Unreleased]`, cross-language `mask_email` `"***@***"` and non-RFC-5322 caveat checks, banned stale GUI/mobile leak patterns, Cyrillic/Perso-Arabic script checks, and full internal Markdown link resolution.

---

## 2. Inventory: All 5 READMEs, Changelog, Scripts & Examples

| Path | Language | APIs / Topics Covered | Updated | Reason | Verification Status |
|---|---|---|---|---|---|
| `README.md` | `en` | Package overview, installation, `bind_persian_input`, `mask_*`, models, calendar | Yes | Added optional GUI toolkit scope & updated `mask_email` malformed/control-char redaction note (`v3.3.3` preserved) | Verified (`validate_docs.py`, `test_docs.py`) |
| `README.fa.md` | `fa` | Iranian Persian package overview, `bind_persian_input`, `mask_*` | Yes | Added optional GUI toolkit note & updated `mask_email` domain/control-char redaction note in Persian | Verified (`validate_docs.py`, `test_docs.py`) |
| `README.fa-AF.md` | `fa-AF` | Afghan Dari package overview, `bind_persian_input`, `mask_*` | Yes | Added optional GUI toolkit note & updated `mask_email` domain/control-char redaction note in Dari | Verified (`validate_docs.py`, `test_docs.py`) |
| `README.tg.md` | `tg` | Tajik Cyrillic overview, `bind_persian_input`, `mask_*` | Yes | Added missing `bind_persian_input` GUI section + optional toolkit & updated `mask_email` redaction note in Cyrillic Tajik | Verified (`validate_docs.py`, `test_docs.py`) |
| `docs/README.md` | Multilingual (`en`/`fa`/`fa-AF`/`tg`) | 4-language hub matrix, root README links, dev & audit index | Yes | Indexed `AUDIT_GUI_MASKING_3.3.4.md`, `DOCUMENTATION_AUDIT_3.3.4.md`, `FINAL_REMEDIATION_REPORT_3.3.4.md`; added runtime/redaction scope note | Verified (`validate_docs.py`, 0 broken links) |
| `CHANGELOG.md` | `en` | Release history & `[Unreleased]` 3.3.4 notes | Yes | Documented masking (`mask_email`, `mask_mobile`, models, extraction), GUI cursor/lifecycle, test, benchmark, and doc updates | Verified (`validate_docs.py`) |
| `scripts/validate_docs.py` | Python | Doc coverage, scripts, links, semantic checks | Yes | Added `docs/README.md`, `CHANGELOG.md`, `mask_email`/`***@***`/RFC-5322-caveat, and anti-regression checks | Executed (`exit 0`) |
| `examples/*.py` | Python | Quickstart, form validation, calendar, extraction, reshaper | No | Already compatible with hardened `3.3.4` APIs; no breaking signature changes | Executed (all 5 scripts `exit 0`) |

---

## 3. Complete Per-File Inventory: All 100 Localized Pages (`25` × `4` Languages)

| Canonical Page | Language | Path | APIs / Topics Covered | Updated | Reason | Verification Status |
|---|---|---|---|---|---|---|
| `index.md` | `en` | `docs/en/index.md` | Feature overview, module index | No | Accurate module links; no stale GUI/masking/version claims | Verified (`validate_docs.py`, links OK) |
| `index.md` | `fa` | `docs/fa/index.md` | Feature overview, module index | No | Accurate module links; no stale GUI/masking/version claims | Verified (`validate_docs.py`, links OK) |
| `index.md` | `fa-AF` | `docs/fa-AF/index.md` | Feature overview, module index | No | Accurate module links; no stale GUI/masking/version claims | Verified (`validate_docs.py`, links OK) |
| `index.md` | `tg` | `docs/tg/index.md` | Feature overview, module index | No | Accurate module links; no stale GUI/masking/version claims | Verified (`validate_docs.py`, links OK) |
| `installation.md` | `en` | `docs/en/installation.md` | `pip install`, optional GUI & `pydantic` extras | Yes | Clarified optional external GUI toolkits & `pydantic` extra | Verified (`validate_docs.py`) |
| `installation.md` | `fa` | `docs/fa/installation.md` | `pip install`, version check, optional extras | Yes | Fixed stale `3.3.2` claim -> `3.3.3`; added optional GUI toolkit note | Verified (`validate_docs.py`) |
| `installation.md` | `fa-AF` | `docs/fa-AF/installation.md` | `pip install`, version check, optional extras | Yes | Fixed stale `3.3.2` claim -> `3.3.3`; added optional GUI toolkit note | Verified (`validate_docs.py`) |
| `installation.md` | `tg` | `docs/tg/installation.md` | `pip install`, version check, optional extras | Yes | Fixed stale `3.3.2` claim -> `3.3.3`; added optional GUI toolkit note | Verified (`validate_docs.py`) |
| `quickstart.md` | `en` | `docs/en/quickstart.md` | Text, validation, models (`MobileNumber.masked`), calendar | No | Only demonstrates valid `MobileNumber.masked` (`'0912***6789'`); matches code | Verified (`validate_docs.py`, examples OK) |
| `quickstart.md` | `fa` | `docs/fa/quickstart.md` | Text, validation, models (`MobileNumber.masked`), calendar | No | Only demonstrates valid `MobileNumber.masked` (`'0912***6789'`); matches code | Verified (`validate_docs.py`, examples OK) |
| `quickstart.md` | `fa-AF` | `docs/fa-AF/quickstart.md` | Text, validation, models (`MobileNumber.masked`), calendar | No | Only demonstrates valid `MobileNumber.masked` (`'0912***6789'`); matches code | Verified (`validate_docs.py`, examples OK) |
| `quickstart.md` | `tg` | `docs/tg/quickstart.md` | Text, validation, models (`MobileNumber.masked`), calendar | No | Only demonstrates valid `MobileNumber.masked` (`'0912***6789'`); matches code | Verified (`validate_docs.py`, examples OK) |
| `faq.md` | `en` | `docs/en/faq.md` | Dependencies, license, GUI deps, masking/redaction scope | Yes | Removed stale `v3.3.2`, added redaction scope & optional GUI dep FAQ | Verified (`validate_docs.py`) |
| `faq.md` | `fa` | `docs/fa/faq.md` | Dependencies, license, GUI deps, masking/redaction scope | Yes | Removed stale `v3.3.2`, added redaction scope & optional GUI dep FAQ | Verified (`validate_docs.py`) |
| `faq.md` | `fa-AF` | `docs/fa-AF/faq.md` | Dependencies, license, GUI deps, masking/redaction scope | Yes | Removed stale `v3.3.2`, added redaction scope & optional GUI dep FAQ | Verified (`validate_docs.py`) |
| `faq.md` | `tg` | `docs/tg/faq.md` | Dependencies, license, GUI deps, masking/redaction scope | Yes | Removed stale `v3.3.2`, added redaction scope & optional GUI dep FAQ | Verified (`validate_docs.py`) |
| `troubleshooting.md` | `en` | `docs/en/troubleshooting.md` | Python 3.10/3.11, UTF-8, reshaper, national code, leap year, masking, headless GUI | Yes | Added leap year, `mask_mobile`/`mask_card`/`mask_email` (`***@***`), headless Qt/Tk sections; removed `3.3.2` | Verified (`validate_docs.py`) |
| `troubleshooting.md` | `fa` | `docs/fa/troubleshooting.md` | Python 3.10/3.11, UTF-8, reshaper, national code, leap year, masking, headless GUI | Yes | Synced `mask_email` (`***@***`), 10-digit `mask_mobile`, headless GUI sections; removed `3.3.2` | Verified (`validate_docs.py`) |
| `troubleshooting.md` | `fa-AF` | `docs/fa-AF/troubleshooting.md` | Python 3.10/3.11, UTF-8, reshaper, national code, leap year, masking, headless GUI | Yes | Added leap year, `mask_mobile`/`mask_card`/`mask_email` (`***@***`), headless GUI sections; removed `3.3.2` | Verified (`validate_docs.py`) |
| `troubleshooting.md` | `tg` | `docs/tg/troubleshooting.md` | Python 3.10/3.11, UTF-8, reshaper, national code, leap year, masking, headless GUI | Yes | Added leap year, `mask_mobile`/`mask_card`/`mask_email` (`***@***`), headless GUI sections; removed `3.3.2` | Verified (`validate_docs.py`) |
| `api/index.md` | `en` | `docs/en/api/index.md` | Top-level API module directory | No | Accurate module links; no stale parameter claims | Verified (`validate_docs.py`) |
| `api/index.md` | `fa` | `docs/fa/api/index.md` | Top-level API module directory | No | Accurate module links; no stale parameter claims | Verified (`validate_docs.py`) |
| `api/index.md` | `fa-AF` | `docs/fa-AF/api/index.md` | Top-level API module directory | No | Accurate module links; no stale parameter claims | Verified (`validate_docs.py`) |
| `api/index.md` | `tg` | `docs/tg/api/index.md` | Top-level API module directory | No | Accurate module links; no stale parameter claims | Verified (`validate_docs.py`) |
| `api/cache.md` | `en` | `docs/en/api/cache.md` | LRU cache utilities (`parsikit.cache`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/cache.md` | `fa` | `docs/fa/api/cache.md` | LRU cache utilities (`parsikit.cache`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/cache.md` | `fa-AF` | `docs/fa-AF/api/cache.md` | LRU cache utilities (`parsikit.cache`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/cache.md` | `tg` | `docs/tg/api/cache.md` | LRU cache utilities (`parsikit.cache`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/calendar.md` | `en` | `docs/en/api/calendar.md` | Multi-country calendar API (`parsikit.calendar`) | No | Calendar out of scope for 3.3.4 upgrade; verified links OK | Verified (`validate_docs.py`) |
| `api/calendar.md` | `fa` | `docs/fa/api/calendar.md` | Multi-country calendar API (`parsikit.calendar`) | No | Calendar out of scope for 3.3.4 upgrade; verified links OK | Verified (`validate_docs.py`) |
| `api/calendar.md` | `fa-AF` | `docs/fa-AF/api/calendar.md` | Multi-country calendar API (`parsikit.calendar`) | No | Calendar out of scope for 3.3.4 upgrade; verified links OK | Verified (`validate_docs.py`) |
| `api/calendar.md` | `tg` | `docs/tg/api/calendar.md` | Multi-country calendar API (`parsikit.calendar`) | No | Calendar out of scope for 3.3.4 upgrade; verified links OK | Verified (`validate_docs.py`) |
| `api/datetime.md` | `en` | `docs/en/api/datetime.md` | Jalali date/datetime/holiday API (`parsikit.datetime`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/datetime.md` | `fa` | `docs/fa/api/datetime.md` | Jalali date/datetime/holiday API (`parsikit.datetime`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/datetime.md` | `fa-AF` | `docs/fa-AF/api/datetime.md` | Jalali date/datetime/holiday API (`parsikit.datetime`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/datetime.md` | `tg` | `docs/tg/api/datetime.md` | Jalali date/datetime/holiday API (`parsikit.datetime`) | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/dev_and_gui.md` | `en` | `docs/en/api/dev_and_gui.md` | `bind_persian_input`, `unbind_persian_input`, `parsikit.dev` | Yes | Fixed parameters/defaults, 5 `input_type`s, `CTkTextbox`, Alt/IME, Qt UTF-16 & `setCursorPosition` minimal edit | Verified (`validate_docs.py`) |
| `api/dev_and_gui.md` | `fa` | `docs/fa/api/dev_and_gui.md` | `bind_persian_input`, `unbind_persian_input`, `parsikit.dev` | Yes | Same GUI signature, widget & cursor/lifecycle synchronization in Persian | Verified (`validate_docs.py`) |
| `api/dev_and_gui.md` | `fa-AF` | `docs/fa-AF/api/dev_and_gui.md` | `bind_persian_input`, `unbind_persian_input`, `parsikit.dev` | Yes | Same GUI signature, widget & cursor/lifecycle synchronization in Dari | Verified (`validate_docs.py`) |
| `api/dev_and_gui.md` | `tg` | `docs/tg/api/dev_and_gui.md` | `bind_persian_input`, `unbind_persian_input`, `parsikit.dev` | Yes | Same GUI signature, widget & cursor/lifecycle synchronization in Tajik Cyrillic | Verified (`validate_docs.py`) |
| `api/extraction.md` | `en` | `docs/en/api/extraction.md` | `extract_iranian_data` (`mask=True` rules) | Yes | Documented `Sheba >= 20`, 11-digit landline, bill-ID conservative masking | Verified (`validate_docs.py`) |
| `api/extraction.md` | `fa` | `docs/fa/api/extraction.md` | `extract_iranian_data` (`mask=True` rules) | Yes | Documented extraction `mask=True` edge thresholds in Persian | Verified (`validate_docs.py`) |
| `api/extraction.md` | `fa-AF` | `docs/fa-AF/api/extraction.md` | `extract_iranian_data` (`mask=True` rules) | Yes | Documented extraction `mask=True` edge thresholds in Dari | Verified (`validate_docs.py`) |
| `api/extraction.md` | `tg` | `docs/tg/api/extraction.md` | `extract_iranian_data` (`mask=True` rules) | Yes | Documented extraction `mask=True` edge thresholds in Tajik Cyrillic | Verified (`validate_docs.py`) |
| `api/models.md` | `en` | `docs/en/api/models.md` | `NationalCode`, `MobileNumber`, `FixedLine`, `BankCard`, `Sheba`, `VehiclePlate` | Yes | Documented `.masked` (`strict=False`) and exception masking thresholds (`Sheba >= 20`, `< 6` fix) | Verified (`validate_docs.py`) |
| `api/models.md` | `fa` | `docs/fa/api/models.md` | Domain models & exception redaction | Yes | Documented hardened exception & `.masked` behavior in Persian | Verified (`validate_docs.py`) |
| `api/models.md` | `fa-AF` | `docs/fa-AF/api/models.md` | Domain models & exception redaction | Yes | Documented hardened exception & `.masked` behavior in Dari | Verified (`validate_docs.py`) |
| `api/models.md` | `tg` | `docs/tg/api/models.md` | Domain models & exception redaction | Yes | Documented hardened exception & `.masked` behavior in Tajik Cyrillic | Verified (`validate_docs.py`) |
| `api/number_and_currency.md` | `en` | `docs/en/api/number_and_currency.md` | `parsikit.number`, `parsikit.currency` | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/number_and_currency.md` | `fa` | `docs/fa/api/number_and_currency.md` | `parsikit.number`, `parsikit.currency` | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/number_and_currency.md` | `fa-AF` | `docs/fa-AF/api/number_and_currency.md` | `parsikit.number`, `parsikit.currency` | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/number_and_currency.md` | `tg` | `docs/tg/api/number_and_currency.md` | `parsikit.number`, `parsikit.currency` | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `api/reshaper.md` | `en` | `docs/en/api/reshaper.md` | `reshape_for_graphics`, `reshape_paragraph_for_graphics` | Yes | Removed stale `3.3.2` string & synced `bind_persian_input` note | Verified (`validate_docs.py`) |
| `api/reshaper.md` | `fa` | `docs/fa/api/reshaper.md` | `reshape_for_graphics`, `reshape_paragraph_for_graphics` | Yes | Removed stale `3.3.2` string & synced `bind_persian_input` note | Verified (`validate_docs.py`) |
| `api/reshaper.md` | `fa-AF` | `docs/fa-AF/api/reshaper.md` | `reshape_for_graphics`, `reshape_paragraph_for_graphics` | Yes | Synced `bind_persian_input` cross-reference note | Verified (`validate_docs.py`) |
| `api/reshaper.md` | `tg` | `docs/tg/api/reshaper.md` | `reshape_for_graphics`, `reshape_paragraph_for_graphics` | Yes | Synced `bind_persian_input` cross-reference note | Verified (`validate_docs.py`) |
| `api/text.md` | `en` | `docs/en/api/text.md` | `parsikit.text` including `mask_mobile`, `mask_card`, `mask_national_code`, `mask_email` | Yes | Documented `mask_char`, control-char rejection, IDN/domain rules, `***@***`, non-RFC-5322 & structural-vs-checksum bounds | Verified (`validate_docs.py`) |
| `api/text.md` | `fa` | `docs/fa/api/text.md` | `parsikit.text` masking & text normalization | Yes | Synced all `mask_*` rules, `***@***`, structural-vs-checksum & redaction caveats in Persian | Verified (`validate_docs.py`) |
| `api/text.md` | `fa-AF` | `docs/fa-AF/api/text.md` | `parsikit.text` masking & text normalization | Yes | Synced all `mask_*` rules, `***@***`, structural-vs-checksum & redaction caveats in Dari | Verified (`validate_docs.py`) |
| `api/text.md` | `tg` | `docs/tg/api/text.md` | `parsikit.text` masking & text normalization | Yes | Synced all `mask_*` rules, `***@***`, structural-vs-checksum & redaction caveats in Tajik Cyrillic | Verified (`validate_docs.py`) |
| `api/validators.md` | `en` | `docs/en/api/validators.md` | `parsikit.validators` | No | Verified consistent (`is_valid_mobile` matches masking official rules) | Verified (`validate_docs.py`) |
| `api/validators.md` | `fa` | `docs/fa/api/validators.md` | `parsikit.validators` | No | Verified consistent (`is_valid_mobile` matches masking official rules) | Verified (`validate_docs.py`) |
| `api/validators.md` | `fa-AF` | `docs/fa-AF/api/validators.md` | `parsikit.validators` | No | Verified consistent (`is_valid_mobile` matches masking official rules) | Verified (`validate_docs.py`) |
| `api/validators.md` | `tg` | `docs/tg/api/validators.md` | `parsikit.validators` | No | Verified consistent (`is_valid_mobile` matches masking official rules) | Verified (`validate_docs.py`) |
| `guides/forms_and_security.md` | `en` | `docs/en/guides/forms_and_security.md` | Form sanitization, log redaction, safe exceptions | Yes | Clarified structural-vs-checksum scope, `mask_email` `***@***`, and non-cryptographic redaction scope | Verified (`validate_docs.py`) |
| `guides/forms_and_security.md` | `fa` | `docs/fa/guides/forms_and_security.md` | Security boundaries, log masking, safe exceptions | Yes | Clarified structural-vs-checksum scope, `mask_email` `***@***`, and non-cryptographic redaction scope in Persian | Verified (`validate_docs.py`) |
| `guides/forms_and_security.md` | `fa-AF` | `docs/fa-AF/guides/forms_and_security.md` | Form sanitization, log redaction, safe exceptions | Yes | Clarified structural-vs-checksum scope, `mask_email` `***@***`, and non-cryptographic redaction scope in Dari | Verified (`validate_docs.py`) |
| `guides/forms_and_security.md` | `tg` | `docs/tg/guides/forms_and_security.md` | Form sanitization, log redaction, safe exceptions | Yes | Clarified structural-vs-checksum scope, `mask_email` `***@***`, and non-cryptographic redaction scope in Tajik | Verified (`validate_docs.py`) |
| `guides/gui_integration.md` | `en` | `docs/en/guides/gui_integration.md` | Tkinter, CustomTkinter, Qt integration & reshaper | Yes | Updated widget list (`CTkTextbox`, `tk.Text`, `QTextEdit`/`QPlainTextEdit`), defaults, optional toolkits & offscreen notes | Verified (`validate_docs.py`) |
| `guides/gui_integration.md` | `fa` | `docs/fa/guides/gui_integration.md` | Tkinter, CustomTkinter, Qt integration & reshaper | Yes | Synced widget list, defaults, optional external toolkit & offscreen notes in Persian | Verified (`validate_docs.py`) |
| `guides/gui_integration.md` | `fa-AF` | `docs/fa-AF/guides/gui_integration.md` | Tkinter, CustomTkinter, Qt integration & reshaper | Yes | Synced widget list, defaults, optional external toolkit & offscreen notes in Dari | Verified (`validate_docs.py`) |
| `guides/gui_integration.md` | `tg` | `docs/tg/guides/gui_integration.md` | Tkinter, CustomTkinter, Qt integration & reshaper | Yes | Synced widget list, defaults, optional external toolkit & offscreen notes in Tajik | Verified (`validate_docs.py`) |
| `guides/web_backends.md` | `en` | `docs/en/guides/web_backends.md` | FastAPI/Django backend usage | No | Unrelated to GUI/masking edge changes; verified accurate | Verified (`validate_docs.py`) |
| `guides/web_backends.md` | `fa` | `docs/fa/guides/web_backends.md` | FastAPI/Django backend usage | No | Unrelated to GUI/masking edge changes; verified accurate | Verified (`validate_docs.py`) |
| `guides/web_backends.md` | `fa-AF` | `docs/fa-AF/guides/web_backends.md` | FastAPI/Django backend usage | No | Unrelated to GUI/masking edge changes; verified accurate | Verified (`validate_docs.py`) |
| `guides/web_backends.md` | `tg` | `docs/tg/guides/web_backends.md` | FastAPI/Django backend usage | No | Unrelated to GUI/masking edge changes; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/calendar.md` | `en` | `docs/en/tutorials/calendar.md` | Multi-country calendar tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/calendar.md` | `fa` | `docs/fa/tutorials/calendar.md` | Multi-country calendar tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/calendar.md` | `fa-AF` | `docs/fa-AF/tutorials/calendar.md` | Multi-country calendar tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/calendar.md` | `tg` | `docs/tg/tutorials/calendar.md` | Multi-country calendar tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/datetime.md` | `en` | `docs/en/tutorials/datetime.md` | Jalali date/time tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/datetime.md` | `fa` | `docs/fa/tutorials/datetime.md` | Jalali date/time tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/datetime.md` | `fa-AF` | `docs/fa-AF/tutorials/datetime.md` | Jalali date/time tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/datetime.md` | `tg` | `docs/tg/tutorials/datetime.md` | Jalali date/time tutorial | No | Out of scope; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/models.md` | `en` | `docs/en/tutorials/models.md` | OOP domain models & Pydantic tutorial | No | Uses valid model inputs (`0912***6789`); accurate | Verified (`validate_docs.py`) |
| `tutorials/models.md` | `fa` | `docs/fa/tutorials/models.md` | OOP domain models & Pydantic tutorial | No | Uses valid model inputs (`0912***6789`); accurate | Verified (`validate_docs.py`) |
| `tutorials/models.md` | `fa-AF` | `docs/fa-AF/tutorials/models.md` | OOP domain models & Pydantic tutorial | No | Uses valid model inputs (`0912***6789`); accurate | Verified (`validate_docs.py`) |
| `tutorials/models.md` | `tg` | `docs/tg/tutorials/models.md` | OOP domain models & Pydantic tutorial | No | Uses valid model inputs (`0912***6789`); accurate | Verified (`validate_docs.py`) |
| `tutorials/numbers_and_currency.md` | `en` | `docs/en/tutorials/numbers_and_currency.md` | Numbers & Rial/Toman currency tutorial | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/numbers_and_currency.md` | `fa` | `docs/fa/tutorials/numbers_and_currency.md` | Numbers & Rial/Toman currency tutorial | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/numbers_and_currency.md` | `fa-AF` | `docs/fa-AF/tutorials/numbers_and_currency.md` | Numbers & Rial/Toman currency tutorial | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/numbers_and_currency.md` | `tg` | `docs/tg/tutorials/numbers_and_currency.md` | Numbers & Rial/Toman currency tutorial | No | Unrelated to GUI/masking; verified accurate | Verified (`validate_docs.py`) |
| `tutorials/text_processing.md` | `en` | `docs/en/tutorials/text_processing.md` | Text cleaning, digits, `mask_*` | Yes | Added Sensitive Data Masking section for 4-language parity | Verified (`validate_docs.py`) |
| `tutorials/text_processing.md` | `fa` | `docs/fa/tutorials/text_processing.md` | Text cleaning, digits, `mask_*` | Yes | Updated conservative masking notes to match 3.3.4 policy | Verified (`validate_docs.py`) |
| `tutorials/text_processing.md` | `fa-AF` | `docs/fa-AF/tutorials/text_processing.md` | Text cleaning, digits, `mask_*` | Yes | Added Sensitive Data Masking section in Dari for parity | Verified (`validate_docs.py`) |
| `tutorials/text_processing.md` | `tg` | `docs/tg/tutorials/text_processing.md` | Text cleaning, digits, `mask_*` | Yes | Added Sensitive Data Masking section in Tajik Cyrillic for parity | Verified (`validate_docs.py`) |
| `tutorials/validation.md` | `en` | `docs/en/tutorials/validation.md` | Iranian data validation tutorial | No | Verified accurate (`validators.py` unchanged) | Verified (`validate_docs.py`) |
| `tutorials/validation.md` | `fa` | `docs/fa/tutorials/validation.md` | Iranian data validation tutorial | No | Verified accurate (`validators.py` unchanged) | Verified (`validate_docs.py`) |
| `tutorials/validation.md` | `fa-AF` | `docs/fa-AF/tutorials/validation.md` | Iranian data validation tutorial | No | Verified accurate (`validators.py` unchanged) | Verified (`validate_docs.py`) |
| `tutorials/validation.md` | `tg` | `docs/tg/tutorials/validation.md` | Iranian data validation tutorial | No | Verified accurate (`validators.py` unchanged) | Verified (`validate_docs.py`) |

**Totals:** `5` READMEs (`100%` synced), `1` `CHANGELOG.md`, `1` validation script (`scripts/validate_docs.py`), `100` localized pages (`44` updated in 3.3.4, `56` verified unchanged = `100%` coverage across `en`, `fa`, `fa-AF`, `tg`), zero broken internal Markdown links, and zero stale `3.3.2` references in localized documentation.
