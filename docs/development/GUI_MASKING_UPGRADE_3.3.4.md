# Engineering Upgrade Report: ParsiKit 3.3.4 — GUI & Masking Systems

**Scope:** Deep engineering audit, upgrade, and hardening of `parsikit/gui.py`, text masking (`parsikit/text.py`), domain model exception/masking integration (`parsikit/models.py`), extraction masking helpers (`parsikit/extraction/iranian.py`), test suites, benchmarks, and four-language documentation (`en`, `fa`, `fa-AF`, `tg`).  
**Baseline Package Version:** `3.3.3` (`parsikit/__init__.py:__version__`, kept unchanged per task scope); zero mandatory external dependencies; public exports in `parsikit/__init__.py` preserved unchanged.  
**Superseded / Final Metrics:** Final email domain/control-char hardening (`MASK-R01`, `MASK-R02`), Qt cursor refinement (`GUI-R01`), expanded `309`-test suite (`298` passed, `11` skipped), fresh benchmark medians, and full 5-README / 100-page documentation reconciliation (`DOC-R01`) are recorded in `docs/development/FINAL_REMEDIATION_REPORT_3.3.4.md`.

---

## 1. Executive Summary

All 18 initial issues (`GUI-001`–`GUI-009`, `MASK-001`–`MASK-007`, `DOC-001`) and all 6 verification-pass hardening issues (`MASK-H01`, `MASK-H02`, `GUI-H01`, `GUI-H02`, `DOC-H01`, `BENCH-H01`) documented in `docs/development/AUDIT_GUI_MASKING_3.3.4.md` have been resolved cleanly without introducing third-party dependencies.

- **GUI (`parsikit/gui.py`)**: Separated into internal responsibilities (widget/unwrapping & lifecycle detection, precomputed formatters, live-typing smart spacing, cursor & UTF-16 offset engine, config validation, and Tkinter/CustomTkinter/Qt adapters). Supports `tk.Entry`, `tk.Text`, `ctk.CTkEntry` (`_entry`), `ctk.CTkTextbox` (`_textbox`), `QLineEdit`, `QTextEdit`, and `QPlainTextEdit`, with Alt/IME/XF86 shortcut filtering and Qt `QShortcut` parent detachment on unbind.
- **Masking (`parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`)**: Centralized strict `mask_char` validation, eliminated partial/full-digit leaks on short/malformed/whitespace inputs, removed the legacy 10-digit invalid mobile partial-exposure exception (`mask_mobile("0912345678") == "**********"`), tightened `Sheba` edge-keeping to `>= 20` characters and `_mask_landline` edge-keeping to exact `11`-digit numbers, removed `< 6`-digit masking bypasses in domain model exceptions, and hardened `strict=False` `.masked` properties.
- **Documentation (`en`, `fa`, `fa-AF`, `tg`)**: Synchronized root `README*.md`, `CHANGELOG.md` (`[Unreleased]`), `docs/{en,fa,fa-AF,tg}/*` (100 localized pages), and semantic/anti-regression rules in `scripts/validate_docs.py`.

---

## 2. GUI System Engineering (`parsikit/gui.py`)

### 2.1 Architecture Separation
Without introducing heavy class hierarchies, `parsikit/gui.py` separates:
1. **Lifecycle & Widget Detection**: `_unwrap_widget`, `_is_tk_text_widget`, `_is_tk_entry_widget`, `_is_qt_line_edit`, `_is_qt_text_edit`, `_get_tk_lifecycle_errors`.
2. **Precomputed Tables & Formatters**: Module-level `_TO_ENGLISH`, `_ARABIC_CHAR_NORM`, `_format_national_code`, `_format_card_number`, `_format_postal_code`, `_format_sheba`, `_format_text_default`.
3. **Live-Typing Pipeline**: `_apply_live_smart_spacing` and `_build_pipeline_formatter`.
4. **Cursor, Selection & UTF-16 Engine**: `_py_to_utf16_index`, `_utf16_to_py_index`, `_compute_structured_cursor_pos`, `_compute_text_cursor_pos`, `_compute_minimal_diff`.
5. **Configuration Validation**: `_validate_bind_config` validates `input_type`, `digit_style` (`None, "persian", "english", "native", "none"`), `smart_spacing`, `enable_shortcuts`, and `snippets`.
6. **Toolkit Adapters & Cleanup**: `_bind_tkinter_entry`, `_bind_tkinter_text`, `_bind_qt_line_edit`, `_bind_qt_text_edit`, `_attach_qt_zwnj_shortcut`, `unbind_persian_input`.

### 2.2 Key Defects Resolved
- **`GUI-001` (Callback Coexistence & Cleanup)**: `_tk_safe_bind()` uses `add="+"` when supported so application `<KeyRelease>` and `<Shift-space>` callbacks remain active, falling back cleanly for minimal 2-arg mocks. `unbind_persian_input()` unwraps `CTkEntry`/`CTkTextbox`, marks widget binding state inactive first, and unbinds only ParsiKit-managed binding IDs, catching specific lifecycle exceptions (`AttributeError`, `RuntimeError`, `ValueError`, `tkinter.TclError`).
- **`GUI-002` & `GUI-H01` (Navigation, Alt/IME Shortcut Filtering, & `CTkTextbox`)**: `_should_ignore_tk_event()` ignores `Tab`, `ISO_Left_Tab`, `Return`, `KP_Enter`, `Escape`, `Insert`, `F1`–`F24`, keypad navigation, `XF86*`, OS IME/layout switches (`Multi_key`, `Mode_switch`, `ISO_Next_Group`, `ISO_Prev_Group`), Alt chords (`0x20008`), and Control chords except paste/cut (`v`, `V`, `x`, `X`), while keeping `Shift`, `CapsLock`, and `NumLock` typing working normally. `_unwrap_widget()` unwraps `_entry` (`CTkEntry`) and `_textbox` (`CTkTextbox`) in both bind and unbind paths.
- **`GUI-003` (Live `smart_spacing=True`)**: `_apply_live_smart_spacing()` processes line by line and preserves active leading/trailing single typing spaces so typing `"سلام "` or `"می "` never eats the user's spacebar input.
- **`GUI-004` & `GUI-005` (`_format_sheba` & Structured Cursor)**: `_format_sheba()` preserves partial `"I"` and `"IR"` typing while continuing to auto-prepend `"IR"` for bare digits. `_compute_structured_cursor_pos()` counts only surviving semantic characters (ignoring stripped junk letters before the cursor and accounting for auto-inserted `"IR"` prefixes).
- **`GUI-006` (`_compute_text_cursor_pos`)**: Uses `difflib.SequenceMatcher(..., autojunk=False).get_opcodes()` so edits occurring after the cursor never shift the cursor position even when simultaneous normalization occurs before the cursor.
- **`GUI-007` & `GUI-H02` (Qt UTF-16, Undo Stack, & Shortcut Cleanup)**: Translates Qt UTF-16 code-unit positions to/from Python Unicode code points (fixing surrogate-pair emoji offsets like `"😀"`), uses `setSelection()` + `insert()` (on `QLineEdit`) and `QTextCursor.beginEditBlock()` + minimal-diff `insertText()` (on `QTextEdit`/`QPlainTextEdit`) to preserve Qt undo history, detaches `QShortcut` C++ parent (`setParent(None)` / `deleteLater()`) in `unbind_persian_input()`, and catches deleted C++ wrapper `(TypeError, RuntimeError)`.

---

## 3. Masking Policy & Security Hardening

### 3.1 Text Masking (`parsikit/text.py`)
- **`_validate_mask_char()`**: Rejects non-string values, empty or multi-character strings, whitespace, control/invisible Unicode format characters (category `"C*"`), and digits (`0-9`, `۰-۹`, `٠-٩`) with `ValueError`.
- **Empty & Whitespace Inputs**: Whitespace-only inputs normalize to `""` across `mask_mobile`, `mask_card`, `mask_national_code`, and `mask_email`. Non-string falsy `mask_email(None)` returns `""` instead of `None`.
- **`mask_mobile()` (`MASK-001` & `MASK-H01`)**: Masks only officially valid Iranian mobile formats accepted by `normalize_mobile` (`09XXXXXXXXX`, `+989XXXXXXXXX`, `00989XXXXXXXXX`, `989XXXXXXXXX`, `9XXXXXXXXX`) to `"0912***6789"`. Removed the legacy 10-digit `09...` partial-masking branch (`"0912345678"` -> `"**********"`), so all invalid, short, overlong, or malformed inputs receive bounded full masks (`_bounded_full_mask`).
- **`mask_card()`**: Requires strict digit/separator (`-`, space) characters and exact length `16` for `"XXXX-XX**-****-XXXX"` formatting; all other inputs return bounded full masks (`"6037"` → `"****"`, `"6037991122334455xyz"` → `"****************"`).
- **`mask_national_code()`**: Requires strict digit/separator characters and length `8..10` (zero-padding 8–9 digit valid regional codes, e.g. `"10123458"` → `"001-****45-8"`); `< 8`, `> 10`, or junk inputs return bounded full masks (`"123456"` → `"******"` instead of leaking plaintext).
- **`mask_email()`**: Parses strictly for a single `@` with non-empty, whitespace-free username and valid domain labels (supporting subdomains and Unicode/IDN domains). Malformed `@` structures (`"user@"`, `"@domain.com"`, `"a@b@c.com"`, `"ali @ gmail.com"`, `"a@b..c"`) return `"***@***"` without `except Exception`. Plain `@`-less strings remain trimmed for backward compatibility (`"not-an-email"`), and all masking utilities are explicitly documented as display/logging redaction rather than cryptographic anonymization.

### 3.2 Domain Models & Extraction (`parsikit/models.py`, `parsikit/extraction/iranian.py`)
- Removed `if len(self._clean) >= 6 else self._raw` exception bypasses in `NationalCode`, `MobileNumber`, `FixedLine`, and `BankCard`.
- Prevented `NationalCode("123", strict=False).masked`, `MobileNumber("12345", strict=False).masked`, and `BankCard("abc", strict=False).masked` from leaking short/unmasked inputs.
- Raised `Sheba.__init__` and `_mask_sheba` edge-keeping threshold to `>= 20` (with bounded full masks for shorter invalid inputs), restricted `_mask_landline` edge-keeping to exact `11`-digit numbers, masked invalid `VehiclePlate` structures in `InvalidPlateError`, and improved masking ratio for 6-digit bill IDs.

---

## 4. Verification & Benchmark Results

### 4.1 Test & Validation Runs (`Python 3.11.2`)
- **`python3 -m unittest discover -s tests -v`**: **305 tests ran, OK** (`294` passed, `11` skipped due to optional extras/display not installed in container: `9` Pydantic v2 schema tests, `1` real Tkinter test, `1` real Qt offscreen test).
- **`python3 test.py`**: **23 tests ran, OK**.
- **`python3 scripts/validate_docs.py`**: **Passed** (4 root READMEs, 4 languages, 100 localized pages, 243 internal links verified, semantic/anti-regression rules enforced, 0 errors).
- **`python3 -m compileall -q parsikit benchmarks tests`**: Passed with exit code `0`.

*(Environment note: `/usr/bin/python3.10` in this container image fails at dynamic link startup with an OS `expat` `XML_SetHashSalt16Bytes` symbol mismatch unrelated to ParsiKit; all source code adheres strictly to Python 3.10+ stdlib and syntax. See `docs/development/GUI_MASKING_HARDENING_3.3.4.md` for full environment breakdown.)*

### 4.2 Benchmark Measurements (`Python 3.11.2`, `Linux-4.19.0-gvisor-x86_64`, `4 CPUs`)

**`benchmarks/gui_benchmark.py`** (`warmup=200`, `rounds=7`, `iterations=2,000`, `time.perf_counter_ns()`):

| Category & Benchmark | Median (µs) | Min (µs) | Max (µs) | Stdev (µs) | Throughput (ops/s) |
|---|---:|---:|---:|---:|---:|
| Pure: `format_card_number` | 4.65 | 4.06 | 5.71 | 0.75 | 215,012 |
| Pure: `format_national_code` | 2.80 | 2.52 | 3.88 | 0.48 | 357,833 |
| Pure: `format_postal_code` | 3.07 | 2.66 | 3.81 | 0.38 | 325,576 |
| Pure: `format_sheba` | 9.84 | 8.60 | 11.08 | 0.86 | 101,673 |
| Pure: `cursor_structured` | 7.85 | 7.26 | 9.10 | 0.66 | 127,358 |
| Pure: `cursor_text_dual_edit` | 29.57 | 28.85 | 34.26 | 2.09 | 33,815 |
| Pure: `utf16_roundtrip_emoji` | 2.35 | 2.32 | 2.39 | 0.03 | 425,818 |
| Pure: `pipeline_text_default` | 34.90 | 31.21 | 41.76 | 3.84 | 28,655 |
| Pure: `pipeline_text_smart_snippets_digits` | 158.01 | 153.20 | 175.21 | 9.42 | 6,329 |
| Pure: `pipeline_card_number` | 18.36 | 17.69 | 22.40 | 1.60 | 54,464 |
| Pure: `pipeline_sheba_bare_digits` | 29.72 | 29.56 | 30.66 | 0.47 | 33,643 |
| Sim Widget: `sim_tk_ignored_nav_event` | 0.50 | 0.49 | 0.55 | 0.02 | 2,005,513 |
| Sim Widget: `sim_tk_entry_card_roundtrip` | 19.86 | 19.55 | 20.42 | 0.33 | 50,348 |
| Sim Widget: `sim_qt_line_edit_emoji_signal` | 20.18 | 19.72 | 21.67 | 0.65 | 49,549 |

**`benchmarks/masking_benchmark.py`** (`warmup=300`, `rounds=7`, `iterations=5,000`, `time.perf_counter_ns()`):

| Benchmark | Median (µs) | Min (µs) | Max (µs) | Stdev (µs) | Throughput (ops/s) |
|---|---:|---:|---:|---:|---:|
| `mask_mobile_valid` | 9.19 | 9.00 | 10.24 | 0.45 | 108,814 |
| `mask_mobile_persian_intl` | 9.66 | 9.56 | 10.06 | 0.20 | 103,501 |
| `mask_mobile_invalid_10_digit` | 11.65 | 11.48 | 15.32 | 1.40 | 85,811 |
| `mask_mobile_malformed` | 10.05 | 9.67 | 14.53 | 1.85 | 99,486 |
| `mask_card_valid` | 5.61 | 5.48 | 6.14 | 0.23 | 178,372 |
| `mask_card_malformed` | 3.48 | 3.11 | 3.71 | 0.20 | 287,436 |
| `mask_national_code_valid` | 4.57 | 4.18 | 7.09 | 1.02 | 219,071 |
| `mask_national_code_8_digits` | 4.09 | 3.99 | 4.25 | 0.09 | 244,395 |
| `mask_national_code_short` | 3.85 | 3.73 | 5.13 | 0.51 | 259,622 |
| `mask_email_standard` | 3.96 | 3.89 | 4.08 | 0.07 | 252,461 |
| `mask_email_malformed` | 1.14 | 1.11 | 1.17 | 0.02 | 873,801 |

---

## 5. Modified & Added Files

- **Core Implementation:** `parsikit/gui.py`, `parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`
- **Tests:** `tests/unit/test_gui.py`, `tests/unit/test_text.py`, `tests/security/test_masking.py`, `tests/integration/test_gui_integration.py`, `tests/regression/test_gui_masking_regressions.py`, `tests/regression/test_v331_regressions.py`
- **Benchmarks & Validation:** `benchmarks/gui_benchmark.py`, `benchmarks/masking_benchmark.py`, `scripts/validate_docs.py`
- **Documentation & Reports:** `README*.md`, `CHANGELOG.md`, `docs/{en,fa,fa-AF,tg}/*`, `docs/development/AUDIT_GUI_MASKING_3.3.4.md`, `docs/development/DOCUMENTATION_AUDIT_3.3.4.md`, `docs/development/GUI_MASKING_UPGRADE_3.3.4.md`, `docs/development/GUI_MASKING_HARDENING_3.3.4.md`
