# Final Remediation Report: ParsiKit 3.3.4 — GUI Integration, Masking Hardening & Complete Documentation Synchronization

**Repository:** `MRThugh/ParsiKit`  
**Current Package Version (`__version__`):** `3.3.3` (`parsikit/__init__.py`, unchanged per scope constraints)  
**Target Engineering Milestone:** `3.3.4` (Pre-Release Final Remediation Review)  
**Python Requirement:** `>=3.10`, zero mandatory external dependencies, MIT License

---

## 1. Executive Summary

This final remediation phase closes all remaining masking validation gaps, Qt cursor positioning edge cases, GUI editing test-matrix gaps, documentation parity/precision gaps, and benchmark provenance reporting before `3.3.4` release review:

- **Email Domain, Length & Control-Character Validation (`MASK-R01`, `MASK-R02`):** `parsikit/text.py` now validates local-part bounds (`<= 64` chars, no leading/trailing/consecutive dots, safe allowed characters) and DNS/IDNA domain-label rules (`<= 253` chars total, `>= 2` labels of `1..63` chars without leading/trailing `-`, alphabetic TLD `>= 2` chars, valid Punycode conversion via `domain.encode("idna")` for non-ASCII IDN domains). Control and invisible format characters (`Unicode` categories `Cc`/`Cf`/`Cs`, e.g., `\n`, `\r`, `\x00`, `\u200c`, lone surrogates) are rejected **before** `.strip()` across `mask_email()`, `mask_mobile()`, `mask_card()`, and `mask_national_code()`, and separator regexes were narrowed from `\s` to horizontal spaces `" "`.
- **Qt Pure-Insertion Cursor & GUI Editing Matrix (`GUI-R01`):** `parsikit/gui.py` (`_bind_qt_line_edit`) now calls `widget.setCursorPosition(utf16_start)` instead of `setSelection(utf16_start, 0)` on pure insertions (`utf16_del_len == 0`). `tests/integration/test_gui_integration.py` now exercises backspace, middle edits, selection replacement, paste, undo/redo, combining characters (`ۀ` -> `هٔ`), surrogate emojis, repeated bind/unbind, and `deleteLater()` across both simulated widgets and `skipUnless`-gated real Tkinter/Qt harnesses.
- **Complete 5-README & 4-Language Synchronization (`DOC-R01`):** Synchronized `README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `docs/README.md`, `CHANGELOG.md`, `docs/{en,fa,fa-AF,tg}/{api/text.md,troubleshooting.md,guides/forms_and_security.md}`, `docs/development/DOCUMENTATION_AUDIT_3.3.4.md`, and `scripts/validate_docs.py`.
- **Honest Verification & Scope:** Across `Python 3.11.2`, `309` unit/integration/security/regression/docs tests ran (`298` passed, `11` skipped due to optional `pydantic`, `tkinter`/`DISPLAY`, and Qt bindings absent in container), `23` legacy tests in `test.py` passed, all `5` scripts in `examples/` passed, all `100` localized documentation pages and `5` READMEs passed `scripts/validate_docs.py`, and both JSON benchmarks executed cleanly. Live OS Tkinter/Qt event loops remain explicitly reported as **environment-blocked/skipped** in this container rather than fabricated.

---

## 2. Repository Inspection & Issue Inventory

Full remediation-pass findings are catalogued in `docs/development/AUDIT_GUI_MASKING_3.3.4.md` (Part 5), complementing Parts 1–4 (`GUI-001`–`GUI-009`, `MASK-001`–`MASK-007`, `DOC-001`, `MASK-H01`–`MASK-H02`, `GUI-H01`–`GUI-H02`, `DOC-H01`, `BENCH-H01`):

| Issue ID | Severity | Affected File & Function | Summary | Status |
|---|---|---|---|---|
| `MASK-R01` | High | `parsikit/text.py`: `_has_control_or_format_char`, `_is_valid_email_local`, `_is_valid_email_domain`, `mask_email` | Added DNS/IDNA domain-label validation, length limits (`254`/`64`/`253`/`63`), and pre-strip Unicode `"C*"` control/format rejection. | **Resolved** |
| `MASK-R02` | Medium | `parsikit/text.py`: `mask_mobile`, `mask_card`, `mask_national_code`, docstrings | Added pre-strip Unicode `"C*"` rejection across numeric maskers, tightened `\s` to `" "`, and clarified structural-vs-checksum boundaries in docstrings. | **Resolved** |
| `GUI-R01` | Medium | `parsikit/gui.py`: `_bind_qt_line_edit`; `tests/integration/test_gui_integration.py` | Replaced 0-length `setSelection(utf16_start, 0)` with `setCursorPosition(utf16_start)` on pure inserts; expanded simulated + `skipUnless` real-widget editing matrix. | **Resolved** |
| `DOC-R01` | Medium | `docs/README.md`, `README*.md`, `CHANGELOG.md`, `docs/{en,fa,fa-AF,tg}/*`, `scripts/validate_docs.py`, `DOCUMENTATION_AUDIT_3.3.4.md` | Indexed 3.3.4 audit/remediation docs in `docs/README.md`, synced email/redaction/checksum docs across 4 languages, added complete 100-page inventory & validator checks. | **Resolved** |

---

## 3. Root Causes

1. **`mask_email()` Missing Hostname Label & Pre-Strip Control Rules (`MASK-R01`):** The earlier implementation validated only absence of whitespace, `".."`, and leading/trailing dots. As a result, `"alice@bad!domain.com"`, `"alice@-bad.com"`, `"alice@bad-.com"`, `"alice@localhost"`, `"alice@1.2.3.4"`, `"alice@bad..com"`, and control-padded inputs such as `"alice\x00@example.com"` or `"alice@example.com\n"` either partially exposed the username + broken domain or silently stripped trailing `\n` instead of flagging malformed input.
2. **Permissive `\s` and Pre-Trim Strip in Numeric Maskers (`MASK-R02`):** Calling `.strip()` unconditionally before control-character checks stripped `\n`/`\r`/`\t`, and `[\d\s\-]+` allowed embedded newlines/vertical tabs inside card or national-code inputs to be treated as harmless formatting spaces.
3. **Zero-Length Qt Selection & Thin Integration Coverage (`GUI-R01`):** `_bind_qt_line_edit` used `setSelection(utf16_start, 0)` even when deleting zero characters instead of `setCursorPosition(utf16_start)`, and integration harnesses lacked combined coverage for middle backspaces, paste, undo, combining `ۀ -> هٔ`, and repeated bind/unbind cycles.
4. **Documentation Indexing & Validator Gaps (`DOC-R01`):** `docs/README.md` did not index the 3.3.4 audit/remediation reports, `api/text.md` / `troubleshooting.md` / `guides/forms_and_security.md` lacked explicit `mask_email()` domain/control-char examples and structural-vs-checksum boundaries (`mask_card` != Luhn, `mask_national_code` != mod-11, `mask_email` != full RFC 5322), and `scripts/validate_docs.py` omitted checks on `docs/README.md` and `CHANGELOG.md`.

---

## 4. `mask_email` Validation Architecture & Design

`parsikit/text.py` (lines 956–1136) structures email redaction into four pure-Python, zero-dependency stages:

1. **Input & Control-Character Gate (Pre-Trim):**
   - Validates `mask_char` via `_validate_mask_char(mask_char)` (single char, non-whitespace, non-control, non-digit).
   - Non-string or blank strings (`not email.strip()`) return `""`.
   - Scans raw `email` **before** space trimming via `_has_control_or_format_char(email)` (`unicodedata.category(ch).startswith("C")`). Inputs containing `\n`, `\r`, `\x00`, `\u200c`, or lone surrogates return `f"{mask_char * 3}@{mask_char * 3}"` when `"@"` is present, or `_bounded_full_mask(...)` when `"@"` is absent.
2. **`@`-less Compatibility Handling:**
   - Control-free strings without `"@"` (`"not-an-email"`) return `email.strip(" ")`, preserving existing unit/security contracts.
3. **Envelope & Local-Part Validation (`_is_valid_email_local`):**
   - Rejects total lengths `> 254` or `email.count("@") != 1`.
   - Enforces `1 <= len(username) <= 64`, disallows leading/trailing `"."` and `".."`, rejects spaces/control characters, and permits Unicode letters/numbers, combining nonspacing marks (`Mn`), and `._-+`.
4. **Multi-Label & IDN Domain Validation (`_is_valid_email_domain`):**
   - Enforces `3 <= len(domain) <= 253` and presence of at least two `.`-separated labels (`localhost` -> invalid).
   - Each label must be `1..63` chars, cannot start or end with `-` (`-bad.com`, `bad-.com` -> invalid), must start with a Unicode letter/number (`L`/`N`), and contain only letters/numbers/`Mn`/`-` (`bad!domain.com` -> invalid).
   - Final TLD label must be `>= 2` chars (`example.c` -> invalid) and contain at least one letter (`1.2.3.4` -> invalid).
   - Non-ASCII domains (e.g., `"علی@مثال.ایران"`) are verified via `domain.encode("idna").decode("ascii")` to ensure Punycode label limits (`<= 63` ASCII chars per label, `<= 253` total) and valid IDNA mapping; invalid IDN labels fall back to `"***@***"`.
   - Valid emails mask the local part (1–2 chars: `a*`, `ax` -> `a*`; >= 3 chars: `username[:2] + mask_char * max(3, len(username) - 3) + username[-1:]`) while preserving subdomains, `+` tags, Punycode, and Unicode IDN domains.

---

## 5. Consistency Across Masking & Extraction/Model Integration

- **Uniform Control-Character Rejection (`parsikit/text.py`):** `mask_mobile`, `mask_card`, and `mask_national_code` check `_has_control_or_format_char(raw_str)` before trimming spaces (`strip(" ")`) and accept only horizontal spaces `" "` and `"-"` (plus `"()"` in invalid-mobile full-mask sizing) instead of `\s`. Newlines, carriage returns, tabs, null bytes, or invisible formatting chars force conservative bounded full masking.
- **No Raw PII Leakage in Domain Models (`parsikit/models.py`):** `NationalCode`, `MobileNumber`, `FixedLine`, `BankCard`, `Sheba`, and `VehiclePlate` sanitize invalid values in exceptions without `< 6` digit raw bypasses; `Sheba` preserves `IRxx...xxxx` edges only for `len >= 20` and full-masks shorter values; `strict=False` `.masked` properties check structural eligibility rather than exposing short fragments via `.zfill()`.
- **Extraction Pipeline Alignment (`parsikit/extraction/iranian.py`):** `_mask_sheba` (`>= 20`), `_mask_landline` (`== 11` digits), and `_mask_digits_keep_edges` align with the same conservative redaction rules.
- **Structural vs Checksum Precision:** Docstrings and docs now explicitly distinguish structural checks from full validators (`mask_card` != Luhn; `mask_national_code` != modulo-11; `mask_email` != full RFC 5322).

---

## 6. GUI Compatibility, Lifecycle & Editing Fixes

- **Qt Zero-Length Cursor Fix (`GUI-R01`, `parsikit/gui.py:596-600`):** Inside `_bind_qt_line_edit`, minimal diff application checks `if utf16_del_len > 0: widget.setSelection(utf16_start, utf16_del_len)` and `else: widget.setCursorPosition(utf16_start)` before calling `widget.insert(new_val[prefix:new_end])`.
- **Previously Completed GUI Fixes Maintained & Re-Verified:**
  - Safe Tkinter callback coexistence via `add="+"` and ParsiKit-scoped binding teardown (`unbind_persian_input`).
  - Filtering non-mutating navigation keys, `XF86*`, OS IME group switches (`ISO_Next_Group`, `ISO_Prev_Group`, `Mode_switch`, `Multi_key`), `Alt` chords (`0x20008`), and `Control` chords (except paste/cut `v`/`V`/`x`/`X`) while preserving `Shift`/`CapsLock`/`NumLock`.
  - Shared `_unwrap_widget` covering both `CTkEntry` (`_entry`) and `CTkTextbox` (`_textbox`).
  - Live-typing `smart_spacing` space preservation, partial `"I"`/`"IR"` typing in `_format_sheba`, structured cursor filtering of stripped characters, `difflib.SequenceMatcher` dual-sided text cursor mapping, Qt UTF-16 <-> Python code-point offset translation, undo-preserving `QLineEdit`/`QTextEdit`/`QPlainTextEdit` minimal edits, and Qt `QShortcut` parent detachment (`setParent(None)` + `deleteLater()`).

---

## 7. Unit, Security & Regression Test Expansion

- **`tests/unit/test_text.py`:** Added coverage for valid subdomains (`user@mail.sub.example.com`), `+tag` addresses (`ali+work@example.com`), Punycode domains (`alice@xn--e1afmkfd.xn--p1ai`), trimmed email inputs, IDN domains (`علی@مثال.ایران`), and invalid domain fallbacks (`bad..com`, `bad!domain.com`, `-bad.com`, `bad-.com`, `localhost`).
- **`tests/security/test_masking.py`:** Added comprehensive matrix for malformed email domains (`bad..com`, `bad!domain.com`, `-bad.com`, `bad-.com`, `localhost`, `1.2.3.4`, `example.c`), overlong local (`65` chars), overlong label (`64` chars), overlong total (`255` chars), custom `mask_char="#"` -> `"###@###"`, pre-strip control/format chars (`\n`, `\r`, `\t`, `\x00`, `\u200c`, `\ud800`), `@`-less control-char strings, and `test_control_chars_rejected_across_numeric_maskers`.
- **`tests/regression/test_gui_masking_regressions.py`:** Added `test_mask_r01_r02_email_domains_and_control_chars` and `test_gui_r01_qt_pure_insert_uses_cursor_position_not_zero_selection`.
- **`tests/integration/test_gui_integration.py`:** Added `backspace`/`paste` to `RealisticTkEntry`, `undo` to `RealisticQLineEdit`, `test_simulated_editing_backspace_paste_undo_and_combining_chars` (verifying `ۀ` -> `هٔ`, undo stack preservation, and ZWNJ insertion), and expanded both `skipUnless`-gated real Tkinter and real Qt offscreen tests across repeated bind, double unbind, middle backspace, selection replacement, undo, combining characters, emojis, empty input, and `deleteLater()`.

---

## 8. Real-Toolkit Verification Results vs Blocked Environments

| Toolkit / Integration | Implementation Target (`parsikit/gui.py`) | Simulated Verification | Real Toolkit Execution in This Container |
|---|---|---|---|
| `tkinter.Entry` / `ttk.Entry` & `tkinter.Text` | `_bind_tkinter_entry`, `_bind_tkinter_text` | **Passed** (`RealisticTkEntry`, `RealisticTkText` in `test_gui.py` & `test_gui_integration.py`) | **Environment-Blocked / Skipped** (`tkinter` and `DISPLAY` not available in container) |
| `customtkinter.CTkEntry` & `CTkTextbox` | `_unwrap_widget` (`_entry`, `_textbox`) | **Passed** (unwrap bind/unbind tests in `test_gui.py` & `test_gui_integration.py`) | **Environment-Blocked / Skipped** (`customtkinter` not installed) |
| Qt `QLineEdit`, `QTextEdit`, `QPlainTextEdit` (`PySide6`/`PyQt6`/`PySide2`/`PyQt5`) | `_bind_qt_line_edit`, `_bind_qt_text_edit`, `_attach_qt_zwnj_shortcut` | **Passed** (`RealisticQLineEdit`, `UndoableMockQLineEdit`, `MockQTextEdit`, `MockQPlainTextEdit`, `DeletedQtWidget`) | **Environment-Blocked / Skipped** (`PySide6`/`PyQt6`/`PySide2`/`PyQt5` not installed; offscreen `QT_QPA_PLATFORM=offscreen` harness ready) |
| Pydantic v2 Integration (`parsikit.models`) | `__get_pydantic_core_schema__` | Masked models & non-Pydantic `.masked` / exception paths **Passed** | **Environment-Blocked / Skipped** (`9` `test_pydantic` tests skipped because `pydantic` not installed) |

*No skipped real-toolkit or Pydantic test is counted as passed; real-toolkit execution must occur in a desktop/CI environment with `python3-tk` (plus `DISPLAY` or `xvfb-run`), `customtkinter`, `PySide6`/`PyQt6`, and `pydantic>=2.0` installed.*

---

## 9. Benchmark Design & Fresh JSON Results

Both `benchmarks/gui_benchmark.py` (`warmup=200`, `rounds=7`, `iterations=2,000`) and `benchmarks/masking_benchmark.py` (`warmup=300`, `rounds=7`, `iterations=5,000`) use `time.perf_counter_ns()` and emit machine-readable `--json` telemetry.

- **Environment:** `Python 3.11.2`, `Linux-4.19.0-gvisor-x86_64`, `x86_64`, `4 CPUs`.

### `benchmarks/gui_benchmark.py --json`
| Group & Case | Median (µs) | Min (µs) | Max (µs) | Stdev (µs) | Throughput (ops/s) |
|---|---:|---:|---:|---:|---:|
| Pure: `format_card_number` | 4.475 | 4.243 | 5.291 | 0.453 | 223,465 |
| Pure: `format_national_code` | 2.709 | 2.570 | 3.743 | 0.413 | 369,092 |
| Pure: `format_postal_code` | 2.802 | 2.589 | 3.809 | 0.431 | 356,881 |
| Pure: `format_sheba` | 9.273 | 8.703 | 12.238 | 1.246 | 107,843 |
| Pure: `cursor_structured` | 7.016 | 6.809 | 9.575 | 1.076 | 142,541 |
| Pure: `cursor_text_dual_edit` | 28.625 | 27.600 | 36.224 | 2.912 | 34,935 |
| Pure: `utf16_roundtrip_emoji` | 2.386 | 2.266 | 2.893 | 0.233 | 419,179 |
| Pure: `pipeline_text_default` | 34.015 | 31.198 | 41.351 | 3.314 | 29,399 |
| Pure: `pipeline_text_smart_snippets_digits` | 163.996 | 150.251 | 192.423 | 13.797 | 6,098 |
| Pure: `pipeline_card_number` | 17.807 | 16.597 | 22.874 | 2.404 | 56,158 |
| Pure: `pipeline_sheba_bare_digits` | 31.864 | 29.029 | 39.247 | 3.550 | 31,383 |
| Sim Widget: `sim_tk_ignored_nav_event` | 0.495 | 0.483 | 0.654 | 0.062 | 2,020,256 |
| Sim Widget: `sim_tk_entry_card_roundtrip` | 22.365 | 19.654 | 31.347 | 3.924 | 44,712 |
| Sim Widget: `sim_qt_line_edit_emoji_signal` | 20.012 | 19.342 | 25.004 | 2.025 | 49,971 |

### `benchmarks/masking_benchmark.py --json` (including new `mask_email_idn` & `mask_email_invalid_domain`)
| Case | Median (µs) | Min (µs) | Max (µs) | Stdev (µs) | Throughput (ops/s) |
|---|---:|---:|---:|---:|---:|
| `mask_mobile_valid` | 11.927 | 11.464 | 16.551 | 1.946 | 83,843 |
| `mask_mobile_persian_intl` | 13.654 | 13.035 | 19.019 | 2.025 | 73,240 |
| `mask_mobile_invalid_10_digit` | 14.354 | 13.704 | 17.136 | 1.251 | 69,666 |
| `mask_mobile_malformed` | 12.530 | 11.787 | 14.819 | 1.041 | 79,808 |
| `mask_card_valid` | 10.372 | 8.704 | 13.218 | 1.564 | 96,416 |
| `mask_card_malformed` | 7.765 | 7.456 | 9.357 | 0.720 | 128,779 |
| `mask_national_code_valid` | 7.046 | 6.809 | 8.953 | 0.808 | 141,924 |
| `mask_national_code_8_digits` | 6.589 | 6.322 | 7.771 | 0.562 | 151,767 |
| `mask_national_code_short` | 5.634 | 5.394 | 6.827 | 0.546 | 177,484 |
| `mask_email_standard` | 15.370 | 14.922 | 20.692 | 2.078 | 65,063 |
| `mask_email_idn` | 118.483 | 113.523 | 148.555 | 11.797 | 8,440 |
| `mask_email_invalid_domain` | 10.634 | 10.273 | 12.531 | 0.848 | 94,039 |
| `mask_email_malformed` | 4.565 | 4.358 | 6.425 | 0.788 | 219,070 |

---

## 10. Benchmark Comparison & Limitations

- **Unavailable Pre-Upgrade Baseline:** No `.git` commit history or standalone `v3.3.3` checkout exists inside this workspace snapshot, so `baseline_comparison["note"]` explicitly states: *"Comparable before-and-after performance data is unavailable."* No fabricated percentage deltas are claimed.
- **Expected Cost Profile:** Adding Unicode category control checks and multi-label/IDNA domain validation increases `mask_email` cost cleanly within microsecond budget (`15.37 µs` standard ASCII email, `10.63 µs` invalid-domain fallback, `118.48 µs` first-time IDNA encoding/validation on `"علی@مثال.ایران"`).
- **Virtualization & Simulation Caveats:** Numbers come from a `gVisor` container and simulated widget callbacks (`widget_simulation_results`) rather than live C-level Tk/Qt GUI event loops or bare-metal hardware.

---

## 11. Complete README Synchronization Across All 5 READMEs

| File | Updates Applied | Preserved Invariants |
|---|---|---|
| `README.md` (`en`) | Clarified `mask_email` malformed domain/control-char handling (`***@***`), non-cryptographic redaction scope, and optional external GUI dependencies. | `v3.3.3` badge & installation links intact |
| `README.fa.md` (`fa`) | Synchronized Iranian Persian notes on optional GUI toolkits, malformed `mask_email` (`***@***`), and display/log redaction scope. | `v3.3.3` badge & RTL selector intact |
| `README.fa-AF.md` (`fa-AF`) | Synchronized Afghan Dari notes on optional GUI toolkits, malformed `mask_email` (`***@***`), and display/log redaction scope. | `v3.3.3` badge & Dari terminology intact |
| `README.tg.md` (`tg`) | Added `bind_persian_input` Cross-Framework GUI Binding section + optional GUI & `mask_email` redaction notes in Cyrillic Tajik. | `v3.3.3` badge & Cyrillic script intact |
| `docs/README.md` (Hub) | Indexed `AUDIT_GUI_MASKING_3.3.4.md`, `DOCUMENTATION_AUDIT_3.3.4.md`, and `FINAL_REMEDIATION_REPORT_3.3.4.md`; added runtime & masking scope note linking all 4 root READMEs. | All 4-language matrix links preserved |

---

## 12. 4-Language Documentation Synchronization Inventory

`docs/development/DOCUMENTATION_AUDIT_3.3.4.md` provides a **100% per-file audit table** covering all `5` READMEs, `CHANGELOG.md`, `scripts/validate_docs.py`, `examples/*.py`, and every single one of the **100 canonical localized files** (`25` canonical pages × `4` languages `en`, `fa`, `fa-AF`, `tg`):
- **`44` localized pages updated** across `en`, `fa`, `fa-AF`, `tg`: `installation.md`, `troubleshooting.md`, `faq.md`, `api/dev_and_gui.md`, `api/text.md`, `api/models.md`, `api/extraction.md`, `api/reshaper.md`, `guides/forms_and_security.md`, `guides/gui_integration.md`, and `tutorials/text_processing.md`.
- **`56` localized pages verified unchanged**: zero stale `3.3.2` claims, zero conflicting GUI/masking contracts, and 100% valid internal links.
- **`CHANGELOG.md`**: Updated `[Unreleased]` with 3.3.4 masking (`mask_email`, `mask_mobile`, model/extraction hardening), GUI cursor/lifecycle, test, benchmark, and 5-README / 100-page documentation entries without bumping `parsikit/__init__.py:__version__`.

---

## 13. Documentation Audit & Link/Semantic Verification

`scripts/validate_docs.py` enforces automatically:
1. Presence, minimum size, cross-links, `bind_persian_input`, `mask_mobile`, official website URL, and `3.3.3` baseline reference on all 4 root READMEs.
2. Presence, size >= 1000 bytes, links to all 4 root READMEs, and references to `AUDIT_GUI_MASKING_3.3.4.md`, `DOCUMENTATION_AUDIT_3.3.4.md`, and `FINAL_REMEDIATION_REPORT_3.3.4.md` in `docs/README.md`.
3. Presence of `## [Unreleased]` in `CHANGELOG.md`.
4. `100` canonical pages (`25 × 4`), Perso-Arabic script check (`fa`, `fa-AF`), Cyrillic script check (`tg`), and zero draft placeholders (`TODO`, `FIXME`, `TBD`, `LOREM IPSUM`, etc.).
5. Zero stale `3.3.2` references in localized pages; zero banned GUI claims (`digit_style="auto"`, `input_type="card"`, `input_type="mobile"`, `enable_shortcuts: bool = True`); presence of all 5 supported `input_type` values + `CTkTextbox`.
6. Presence of `mask_email` (`***@***` + explicit non-RFC-5322 scope caveat) across all 4 `api/text.md` and `troubleshooting.md` files, absence of false Luhn/modulo-11/full-RFC-5322 claims, and absence of deprecated `"0912***678"` mobile leak examples.
7. Full internal Markdown link resolution (`0` broken links across every `*.md` file).

---

## 14. Files Added & Modified

- **Core Implementation:** `parsikit/text.py`, `parsikit/gui.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`
- **Tests:** `tests/unit/test_text.py`, `tests/unit/test_gui.py`, `tests/security/test_masking.py`, `tests/integration/test_gui_integration.py`, `tests/regression/test_gui_masking_regressions.py`, `tests/regression/test_v331_regressions.py`
- **Benchmarks & Scripts:** `benchmarks/gui_benchmark.py`, `benchmarks/masking_benchmark.py`, `scripts/validate_docs.py`
- **READMEs & Changelog:** `README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `docs/README.md`, `CHANGELOG.md`
- **4-Language Docs (`en`, `fa`, `fa-AF`, `tg`):** `installation.md`, `troubleshooting.md`, `faq.md`, `api/dev_and_gui.md`, `api/text.md`, `api/models.md`, `api/extraction.md`, `api/reshaper.md`, `guides/forms_and_security.md`, `guides/gui_integration.md`, `tutorials/text_processing.md`
- **Engineering Reports (`docs/development/`):** `AUDIT_GUI_MASKING_3.3.4.md`, `DOCUMENTATION_AUDIT_3.3.4.md`, `GUI_MASKING_UPGRADE_3.3.4.md`, `GUI_MASKING_HARDENING_3.3.4.md`, and `FINAL_REMEDIATION_REPORT_3.3.4.md` (this report)

---

## 15. Backward Compatibility & API Contract Impact

- **Public Exports & Signatures Preserved:** No functions or classes were removed or renamed; `parsikit/__init__.py` exports and `__version__ == "3.3.3"` remain unchanged.
- **Masking Backward Compatibility:** Valid 11-digit/normalized mobiles (`0912***6789`), valid 16-digit cards (`6037-99**-****-4455`), valid 8–10 digit national codes (`773-****45-2`, `001-****45-8`), standard/subdomain/`+tag`/Punycode/IDN emails (`ka********e@gmail.com`, `a*@example.com`, `عل***ی@مثال.ایران`), and control-free `@`-less non-email strings (`"not-an-email"`) retain exact expected outputs. Malformed inputs intentionally fall back to safer full masks (`**********`, `****`, `***@***`), and invalid `digit_style`/`mask_char` configurations raise explicit `ValueError`.

---

## 16. Security Boundary & Non-Goals

- **Display/Logging Redaction Only:** ParsiKit's `mask_*` helpers and `.masked` properties reduce casual PII leakage in application logs, error traces, and UI views; they do **not** provide cryptographic hashing, encryption, or irreversible anonymization.
- **Structural vs Full Validation:** `mask_card` checks 16-digit structure (not Luhn), `mask_national_code` checks 8–10 digit structure (not modulo-11), and `mask_email` checks structural local/domain/IDNA bounds (not full RFC 5322 quoted/comment syntax). Strict validation belongs in `parsikit.validators` and domain models.
- **Explicit Out-of-Scope Items Unchanged:** No NLP functionality, no Calendar module upgrade, no unrelated module redesigns, no PyPI publishing, and no package version bump.

---

## 17. Remaining Known Limitations / Environment Blockers

1. **Real GUI Frameworks & Display Absent in Container:** `tkinter`, `customtkinter`, `PySide6`/`PyQt6`/`PySide2`/`PyQt5`, and an X11/Wayland `DISPLAY` server are not installed inside the current container; real-widget tests cleanly skip via `@unittest.skipUnless`.
2. **Pydantic Absent in Container:** `pydantic>=2.0` is optional and absent inside this container (`9` `test_pydantic` tests cleanly skip).
3. **`/usr/bin/python3.10` OS Binary Issue in Container:** Starting `/usr/bin/python3.10` fails at dynamic link load (`libexpat` `XML_SetHashSalt16Bytes`); runtime verification executed on `Python 3.11.2`.
4. **Control-Free `@`-less Non-Emails (`mask_email("not-an-email")`):** Continues returning trimmed `"not-an-email"` per intentional existing contract (`test_text.py`, `test_security.py`).

---

## 18. Full Verification Commands & Exact Counts

Executed after all final code, test, benchmark, and documentation edits (`Python 3.11.2`):

| Command | Outcome | Passed | Failed | Skipped | Notes |
|---|---|---:|---:|---:|---|
| `python3 -m unittest discover -s tests -v` | `OK` | 298 | 0 | 11 | `309` tests total (`9` `test_pydantic`, `1` real Tk, `1` real Qt offscreen skipped) |
| `python3 test.py` | `OK` | 23 | 0 | 0 | Legacy root regression suite |
| `python3 scripts/validate_docs.py` | `Pass` | All | 0 | 0 | `4` root READMEs, `docs/README.md`, `CHANGELOG.md`, `100` pages, `255` internal links |
| `python3 -m compileall -q parsikit benchmarks tests` | `Pass` | All | 0 | 0 | Exit `0` |
| `for f in examples/*.py; do python3 "$f"; done` | `Pass` | 5 | 0 | 0 | All 5 standalone example scripts exited `0` |
| `python3 benchmarks/gui_benchmark.py --json` | `Pass` | 14 | 0 | 0 | 11 pure + 3 simulated widget cases |
| `python3 benchmarks/masking_benchmark.py --json` | `Pass` | 13 | 0 | 0 | Includes `mask_email_idn` & `mask_email_invalid_domain` |

*(Note: `pytest` CLI is not installed in the container; `unittest discover` runs the full suite equivalently, and `.github/workflows/ci.yml` targets `pytest` across Python `3.10`–`3.13`.)*

---

## 19. Reproduction Confirmation for Prior Defects

All four final-remediation defects were reproduced against `3.3.4` pre-fix code and subsequently eliminated in tests:
- `mask_email("alice@bad..com")`, `mask_email("alice@bad!domain.com")`, `mask_email("alice@-bad.com")`, `mask_email("alice@bad-.com")`, `mask_email("alice@localhost")`, `mask_email("alice@1.2.3.4")`, `mask_email("alice@example.c")`, `mask_email("alice\x00@example.com")`, `mask_email("alice@example.com\n")` -> **all return `"***@***"`** (confirmed via `tests/security/test_masking.py` & `tests/regression/test_gui_masking_regressions.py`).
- `mask_card("6037\n991122334455")` -> `"****************"`, `mask_mobile("09123456789\n")` -> `"***********"`, `mask_national_code("7730123452\x00")` -> `"**********"` -> **all reject control chars pre-strip** (confirmed in `tests/security/test_masking.py`).
- `_bind_qt_line_edit` pure insert on `"6037"` + `"9"` -> calls `setCursorPosition(4)` (not `setSelection(..., 0)`) before `insert("9")` -> **confirmed in `tests/regression/test_gui_masking_regressions.py`**.

---

## 20. Artifact Integrity Check

- `parsikit/__init__.py` `__version__ == "3.3.3"` verified unchanged.
- Zero broken internal Markdown links across root `*.md` and `docs/**/*.md` verified via `scripts/validate_docs.py`.
- Zero stale `"3.3.2"` references across `docs/{en,fa,fa-AF,tg}/*.md`.
- Every `examples/*.py` runs standalone with exit code `0`.
- Clean bytecode compilation (`compileall -q parsikit benchmarks tests`) with zero syntax or import errors.

---

## 21. Release-Readiness Verdict

**Conditional Go for `3.3.4` Release Candidate Review.**  
All Python library code, masking security hardening, simulated GUI adapters, unit/security/regression suites (`298` passing tests + `23` passing legacy tests = `321` active passing checks), JSON benchmarks, 5 READMEs, `CHANGELOG.md`, and 100 four-language documentation pages are synchronized and verified in `Python 3.11.2`. Before cutting a release tag or publishing to PyPI (both out of scope here), run the already-wired `tests/integration/test_gui_integration.py` (including `test_real_tkinter_entry_and_text_widgets` and `QT_QPA_PLATFORM=offscreen` `test_real_qt_offscreen_widgets`) plus Pydantic v2 tests on a CI/desktop runner with `tkinter`, `PySide6`/`PyQt6`, and `pydantic>=2.0` installed.

---

## 22. Final Summary Checklist

- [x] `mask_email()` hardened for local bounds, DNS/IDNA domain labels, TLD rules, length bounds, and pre-strip Unicode `"C*"` control/format chars (`MASK-R01`).
- [x] `mask_mobile()`, `mask_card()`, `mask_national_code()` reject `"C*"` control/format chars pre-strip, narrow `\s` to `" "`, and state structural-vs-checksum bounds (`MASK-R02`).
- [x] `_bind_qt_line_edit()` uses explicit `setCursorPosition()` on pure inserts; simulated and `skipUnless`-gated real Tk/Qt editing matrices expanded (`GUI-R01`).
- [x] All 5 READMEs (`README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `docs/README.md`), `CHANGELOG.md`, all 100 localized docs, `DOCUMENTATION_AUDIT_3.3.4.md`, and `scripts/validate_docs.py` synchronized (`DOC-R01`).
- [x] Benchmarks (`gui_benchmark.py`, `masking_benchmark.py`) and full verification suites executed cleanly with exact honest reporting.
- [x] Scope limits strictly respected (no NLP, no calendar upgrade, no version bump, no PyPI publish).
