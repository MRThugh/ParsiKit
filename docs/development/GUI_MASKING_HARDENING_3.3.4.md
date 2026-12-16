# Engineering Hardening & Verification Report: ParsiKit 3.3.4 — GUI, Masking & 4-Language Docs

**Scope:** Completion, security hardening, real-widget harness expansion, benchmark improvement, and full four-language documentation synchronization (`en`, `fa`, `fa-AF`, `tg`) for ParsiKit `3.3.4` work on baseline `3.3.3`.  
**Package Version:** `3.3.3` (`parsikit/__init__.py:__version__`, kept unchanged).  
**Python Compatibility Target:** `>=3.10`, zero mandatory external dependencies, MIT License.  
**Final Remediation Status:** Updated metrics (`309` tests: `298` passed, `11` skipped), Part 5 remediation issues (`MASK-R01`, `MASK-R02`, `GUI-R01`, `DOC-R01`), `mask_email()` domain/IDN/control-char hardening, and complete 5-README reconciliation are documented in `docs/development/FINAL_REMEDIATION_REPORT_3.3.4.md`.

---

## 1. Executive Summary

This hardening pass resolved every remaining security, GUI lifecycle, verification-harness, benchmark, and cross-language documentation gap discovered after the initial 3.3.4 upgrade:

- **Mobile & Domain Masking Security (`MASK-H01`, `MASK-H02`):** Eliminated the 10-digit invalid mobile partial-exposure leak (`mask_mobile("0912345678") -> "**********"` instead of `"0912***678"`), tightened `Sheba` exception and extraction edge-keeping thresholds from `12` to `20` characters, restricted `_mask_landline` edge-keeping strictly to exact `11`-digit numbers, and updated `tests/regression/test_v331_regressions.py` with explicit security rationale.
- **GUI Lifecycle & Framework Hardening (`GUI-H01`, `GUI-H02`):** Extended `_should_ignore_tk_event` for `Alt` chords (`0x20008`), `XF86*`, and OS IME/layout switch keys without interfering with `Shift`/`CapsLock`/`NumLock`; added shared `_unwrap_widget` covering both `CTkEntry` (`_entry`) and `CTkTextbox` (`_textbox`) in `bind_persian_input` and `unbind_persian_input`; added Qt `QShortcut` parent detachment (`setParent(None)` + `deleteLater()`) on unbind; and added a `QT_QPA_PLATFORM=offscreen` real-Qt test alongside the real-Tkinter test in `tests/integration/test_gui_integration.py`.
- **Full 4-Language Synchronization & Validation (`DOC-H01`):** Audited every markdown doc (`docs/development/DOCUMENTATION_AUDIT_3.3.4.md`), synchronized all affected files across `en`, `fa`, `fa-AF`, `tg`, root `README*.md`, and `CHANGELOG.md` (`[Unreleased]`), and added semantic/anti-regression assertions to `scripts/validate_docs.py`.
- **Verification Honesty:** `305` unit/integration/security/regression/docs tests (`294` passed, `11` skipped cleanly where optional `pydantic`, Tkinter/display, or PyQt/PySide are absent from the container), `23` legacy tests in `test.py` passed, all `5` runnable scripts in `examples/` passed, and `100` localized documentation pages + `243` internal links validated with zero errors.

---

## 2. Updated Issue List & Resolution Status

Full root-cause, reproduction, and test entries are recorded in `docs/development/AUDIT_GUI_MASKING_3.3.4.md` (Part 4):

| Issue ID | Severity | Affected Files & Functions | Resolution Status | Verification |
|---|---|---|---|---|
| `MASK-H01` | High | `parsikit/text.py` (`mask_mobile`), `tests/regression/test_v331_regressions.py` | **Resolved** — removed 10-digit `09...` partial-exposure exception; invalid mobiles always full-mask. | `tests/security/test_masking.py`, `tests/regression/test_v331_regressions.py`, `tests/regression/test_gui_masking_regressions.py` |
| `MASK-H02` | Medium | `parsikit/models.py` (`Sheba.__init__`), `parsikit/extraction/iranian.py` (`_mask_sheba`, `_mask_landline`) | **Resolved** — raised IBAN edge threshold to `>= 20`; restricted `_mask_landline` edge-keeping to exact `11` digits. | `tests/security/test_masking.py`, `tests/regression/test_gui_masking_regressions.py` |
| `GUI-H01` | Medium | `parsikit/gui.py` (`_should_ignore_tk_event`, `_unwrap_widget`, `bind_persian_input`, `unbind_persian_input`) | **Resolved** — added Alt/IME/XF86 filtering and `CTkTextbox` (`_textbox`) unwrapping. | `tests/unit/test_gui.py`, `tests/integration/test_gui_integration.py`, `tests/regression/test_gui_masking_regressions.py` |
| `GUI-H02` | Medium | `parsikit/gui.py` (`unbind_persian_input`), `tests/integration/test_gui_integration.py` | **Resolved** — detaches `QShortcut` parent & schedules `deleteLater()`; added `QT_QPA_PLATFORM=offscreen` real-Qt harness (`skipUnless`). | Mock verified in `tests/unit/test_gui.py`; real Qt skipped in container (toolkit absent) |
| `DOC-H01` | Medium | `README*.md`, `CHANGELOG.md`, `docs/{en,fa,fa-AF,tg}/*`, `scripts/validate_docs.py` | **Resolved** — 4-language parity + automated semantic/version validation rules. | `scripts/validate_docs.py`, `tests/unit/test_docs.py` |
| `BENCH-H01` | Low | `benchmarks/gui_benchmark.py`, `benchmarks/masking_benchmark.py` | **Resolved** — separated pure vs simulated widget-dispatch benchmarks, added 10-digit invalid mobile case, and explicit baseline metadata. | `python3 benchmarks/*.py --json` |

---

## 3. Mobile Masking Security Policy & Rationale

1. **Official Accepted Formats (`parsikit/validators.py`):** `is_valid_mobile()` and `normalize_mobile()` enforce `^(?:\+98|0098|98|0)?9\d{9}$` (national `09XXXXXXXXX`, `+989XXXXXXXXX`, `00989XXXXXXXXX`, `989XXXXXXXXX`, or bare `9XXXXXXXXX`). All valid variants normalize to 11 digits (`09XXXXXXXXX`) before operator detection.
2. **Prior Weak Behavior (`"0912345678"` -> `"0912***678"`):** Preserved previously only to satisfy a legacy assertion in `tests/regression/test_v331_regressions.py`. Exposing 7 of 10 characters on an invalid/truncated candidate leaked excessive prefix+suffix information (70% exposure).
3. **Final Hardened Policy:**
   - **Valid mobile inputs** (normalized by `normalize_mobile()`): masked consistently as `XXXX***XXXX` (e.g., `"0912***6789"`).
   - **All invalid, truncated, overlong, or malformed inputs** (including 10-digit `"0912345678"` and 9-digit `"912345678"`): rejected by `normalize_mobile()` and uniformly handled by `_bounded_full_mask(raw_compact, mask_char, max_len=11)` -> `"**********"`, exposing **zero** digits.
   - **Test Update:** `tests/regression/test_v331_regressions.py` (`test_regression_exception_privacy_masking`) was intentionally updated to assert `"**********"` and absence of `"0912***678"` / `"0912"` in `MobileNumber("0912345678")` error messages.
   - **Scope Caveat:** Explicitly documented across all 4 languages that `mask_*` utilities provide log/UI redaction and are **not** cryptographic anonymization; `mask_email("not-an-email")` intentionally preserves `@`-less non-email strings while malformed `@` strings mask to `"***@***"`.

---

## 4. GUI Toolkit Compatibility Matrix

| Toolkit / Widget | Code Path (`parsikit/gui.py`) | Mock / Simulated Verification | Real Toolkit Verification | Environment Notes |
|---|---|---|---|---|
| `tkinter.Entry` / `ttk.Entry` | `_bind_tkinter_entry` | **Verified** (`RealisticTkEntry`, minimal `MockTkEntry` in `test_gui.py`, `test_gui_integration.py`) | **Environment-blocked** (`test_real_tkinter_entry_and_text_widgets` skipped) | Container lacks `tkinter` & X11 `DISPLAY`. |
| `tkinter.Text` | `_bind_tkinter_text` | **Verified** (`RealisticTkText` multiline index & ZWNJ selection replacement tests) | **Environment-blocked** (`test_real_tkinter_entry_and_text_widgets` skipped) | Container lacks `tkinter` & X11 `DISPLAY`. |
| `customtkinter.CTkEntry` | `_unwrap_widget` (`_entry`) -> `_bind_tkinter_entry` | **Verified** (`MockCTkEntry` unwrapping, bind & unbind) | **Environment-blocked** | `customtkinter` not installed in container. |
| `customtkinter.CTkTextbox` | `_unwrap_widget` (`_textbox`) -> `_bind_tkinter_text` | **Verified** (`test_customtkinter_textbox_unwrap_and_unbind`) | **Environment-blocked** | `customtkinter` not installed in container. |
| Qt `QLineEdit` (`PyQt5/6`, `PySide2/6`) | `_bind_qt_line_edit` (`textEdited`, UTF-16 <-> Python indices, `setSelection`+`insert`) | **Verified** (`UndoableMockQLineEdit`, `MockQLineEdit`, `DeletedQtWidget`, `MockQShortcut`) | **Environment-blocked** (`test_real_qt_offscreen_widgets` skipped) | `PySide6`/`PyQt6`/`PySide2`/`PyQt5` not installed; offscreen harness ready (`QT_QPA_PLATFORM=offscreen`). |
| Qt `QTextEdit` | `_bind_qt_text_edit` (`textChanged`, `toPlainText`, `QTextCursor.beginEditBlock`) | **Verified** (`MockQTextEdit` UTF-16 emoji & undo-block tests) | **Environment-blocked** (`test_real_qt_offscreen_widgets` skipped) | `PySide6`/`PyQt6`/`PySide2`/`PyQt5` not installed in container. |
| Qt `QPlainTextEdit` | `_bind_qt_text_edit` (`textChanged`, `toPlainText`, `QTextCursor.beginEditBlock`) | **Verified** (`MockQPlainTextEdit` roundtrip & unbind tests) | **Environment-blocked** (`test_real_qt_offscreen_widgets` skipped) | `PySide6`/`PyQt6`/`PySide2`/`PyQt5` not installed in container. |

---

## 5. Lifecycle, Shortcut, Cursor & Selection Hardening

- **Tkinter Event Filtering (`_should_ignore_tk_event`):** Ignores non-mutating keys (`Tab`, `ISO_Left_Tab`, `Return`, `KP_Enter`, `Escape`, `Insert`, `F1`–`F24`, keypad navigation, `XF86*` multimedia/system keys) and OS IME/layout switches (`Multi_key`, `Mode_switch`, `ISO_Next_Group`, `ISO_Prev_Group`, `Execute`, `Help`, `Select`). Ignores `Alt`/`Meta` (`state & 0x20008`) and `Control` (`state & 0x0004`) except paste/cut (`v`, `V`, `x`, `X`), while keeping `Shift`, `CapsLock` (`0x0002`), and `NumLock` (`0x0010`) active.
- **CustomTkinter Unwrapping (`_unwrap_widget`):** Shared across `bind_persian_input()` and `unbind_persian_input()` for both `_entry` (`CTkEntry`) and `_textbox` (`CTkTextbox`) with visited-set loop safety.
- **Selection Preservation:** No-op events leave selections intact; when formatting mutates text on real widgets, Tkinter applies minimal common-prefix/suffix span replacement and `QLineEdit`/`QTextEdit`/`QPlainTextEdit` apply minimal diffs with undo-block grouping (`setSelection`+`insert` / `beginEditBlock`+`endEditBlock`). `Shift+Space` replaces any active selection with ZWNJ (`\u200C`).
- **Qt Shortcut Lifecycle:** `unbind_persian_input()` disables and disconnects `_parsikit_qt_shortcut`, calls `setParent(None)` and `deleteLater()` when exposed by Qt bindings, and wraps C++ teardown calls in `(TypeError, RuntimeError)` guards so destroyed widgets never crash repeated unbinds.

---

## 6. Security & Regression Test Summary

- **`tests/security/test_masking.py`:** Covers `_validate_mask_char` rejections, short/overlong/junk non-exposure across `mask_mobile`, `mask_card`, `mask_national_code`, `mask_email`, `"0912345678"` / `"912345678"` full-masking (`MASK-H01`), 12–19 char `Sheba` non-leakage (`MASK-H02`), `_mask_landline` 10-digit vs 11-digit rules, `strict=False` `.masked` non-leakage, and domain-model exception redaction.
- **`tests/regression/test_v331_regressions.py`:** Updated `test_regression_exception_privacy_masking` to align with `MASK-H01` (`"**********"` instead of `"0912***678"`).
- **`tests/regression/test_gui_masking_regressions.py`:** Regressions for `GUI-001`–`GUI-007`, `GUI-H01` (Alt/IME preservation of selection), `MASK-001`–`MASK-007`, and `MASK-H01`–`MASK-H02`.
- **`tests/unit/test_gui.py` & `tests/integration/test_gui_integration.py`:** Covers config validation, cursor dual-edit and structured `sheba` prefixing, UTF-16 emoji offsets, undo preservation, `CTkEntry`/`CTkTextbox` bind/unbind, Alt/CapsLock/NumLock filtering, `QShortcut` cleanup, and gated real-Tkinter + `QT_QPA_PLATFORM=offscreen` real-Qt tests.

---

## 7. Benchmark Methodology, Results & Baseline Notes

- **Methodology:** High-resolution `time.perf_counter_ns()` timing after deterministic warmups (`gui_benchmark.py`: `warmup=200`, `rounds=7`, `iterations=2,000`; `masking_benchmark.py`: `warmup=300`, `rounds=7`, `iterations=5,000`). Both scripts emit deterministic `--json` output and human-readable tables.
- **Baseline Notes (`BENCH-H01`):** No standalone `3.3.3` git history exists in this workspace snapshot (`.git` absent), so no fabricated before/after percentage deltas are reported. Instead, `benchmarks/gui_benchmark.py` clearly separates **pure helper microbenchmarks** (`results`: `2.35 µs`–`158.01 µs`) from **simulated widget-adapter dispatch overhead** (`widget_simulation_results`: `sim_tk_ignored_nav_event=0.50 µs`, `sim_tk_entry_card_roundtrip=19.86 µs`, `sim_qt_line_edit_emoji_signal=20.18 µs`), and `benchmarks/masking_benchmark.py` explicitly benchmarks `mask_mobile_invalid_10_digit` (`11.65 µs`). Exact tables are recorded in `docs/development/GUI_MASKING_UPGRADE_3.3.4.md` (Section 4.2).

---

## 8. Benchmark & Verification Limitations

1. **Simulated Widget Dispatch:** Because `tkinter`, `customtkinter`, and Qt (`PySide6`/`PyQt6`/`PySide2`/`PyQt5`) are absent in the container, `widget_simulation_results` measure Python adapter dispatch overhead on realistic in-memory mock widgets rather than C/Tk/Qt event-loop IPC latency.
2. **gVisor Container Environment:** Measurements reflect `Linux-4.19.0-gvisor-x86_64` virtualization and are self-consistent within the snapshot rather than directly comparable to bare-metal hardware.
3. **Python 3.10 Binary in Container:** `/usr/bin/python3.10` in this container fails at process startup due to an OS `libexpat` symbol mismatch (`XML_SetHashSalt16Bytes`), whereas `python3` (`3.11.2`) runs normally; CI runs across `["3.10", "3.11", "3.12", "3.13"]`.

---

## 9. Four-Language Documentation Synchronization Summary

Full inventory is captured in `docs/development/DOCUMENTATION_AUDIT_3.3.4.md`:
- **Root READMEs (`README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`):** Added missing `bind_persian_input` GUI section to `README.tg.md`; synchronized optional external GUI toolkit notes and conservative invalid-input masking notes across all four editions while preserving `__version__ = "3.3.3"`.
- **`CHANGELOG.md`:** Added `## [Unreleased]` summarizing GUI hardening, conservative masking, tests, benchmarks, and 4-language documentation sync without changing `parsikit/__init__.py` version.
- **Canonical Docs (`docs/{en,fa,fa-AF,tg}/`):** Synchronized `installation.md`, `troubleshooting.md`, `faq.md`, `api/dev_and_gui.md`, `api/text.md`, `api/models.md`, `api/extraction.md`, `api/reshaper.md`, `guides/gui_integration.md`, `guides/forms_and_security.md`, and `tutorials/text_processing.md` across all four languages.

---

## 10. Documentation Audit & Consistency Check Results

`python3 scripts/validate_docs.py` verified:
- **4** root READMEs (`en`, `fa`, `fa-AF`, `tg`) with cross-links, `bind_persian_input`, `mask_mobile`, and `3.3.3` badge.
- **100** localized pages (`25` canonical pages × `4` languages) with script checks (Cyrillic for `tg`, Perso-Arabic for `fa`/`fa-AF`) and zero draft placeholders.
- **243** internal Markdown links resolved with **0 broken links**.
- **Anti-regression semantic rules:** Zero stale `3.3.2` claims in `installation.md`, `troubleshooting.md`, `faq.md`, `guides/forms_and_security.md`, and `api/reshaper.md`; zero banned GUI claims (`digit_style="auto"`, `input_type="card"`, `input_type="mobile"`, `enable_shortcuts: bool = True`); all 5 supported `input_type` values + `CTkTextbox` documented; no deprecated `"0912***678"` leak claim; masking tutorial parity across all 4 languages.

---

## 11. Files Modified & Added

- **Core Code:** `parsikit/gui.py`, `parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`
- **Tests:** `tests/unit/test_gui.py`, `tests/unit/test_text.py`, `tests/security/test_masking.py`, `tests/integration/test_gui_integration.py`, `tests/regression/test_gui_masking_regressions.py`, `tests/regression/test_v331_regressions.py`
- **Benchmarks & Scripts:** `benchmarks/gui_benchmark.py`, `benchmarks/masking_benchmark.py`, `scripts/validate_docs.py`
- **Documentation (`4` Languages + Root):** `README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `CHANGELOG.md`, and under `docs/{en,fa,fa-AF,tg}/`: `installation.md`, `troubleshooting.md`, `faq.md`, `api/dev_and_gui.md`, `api/text.md`, `api/models.md`, `api/extraction.md`, `api/reshaper.md`, `guides/gui_integration.md`, `guides/forms_and_security.md`, `tutorials/text_processing.md`
- **Engineering Reports:** `docs/development/AUDIT_GUI_MASKING_3.3.4.md`, `docs/development/DOCUMENTATION_AUDIT_3.3.4.md`, `docs/development/GUI_MASKING_UPGRADE_3.3.4.md`, `docs/development/GUI_MASKING_HARDENING_3.3.4.md`

---

## 12. Remaining Known Limitations / Out-of-Scope Items

- **Not Modified (Per Scope):** NLP features, Calendar engine upgrade (`parsikit/calendar/`), PyPI publishing, and `parsikit/__init__.py` `__version__` (`"3.3.3"`).
- **Non-Email `@`-less Strings (`mask_email`):** `"not-an-email"` intentionally returns trimmed `"not-an-email"` per existing unit/security contracts (`test_text.py`, `test_security.py`), explicitly documented as display/log redaction rather than cryptographic anonymization.
- **Unverified in Live OS GUI Event Loop Inside Container:** Live C-level Tkinter/CustomTkinter and Qt (`PySide6`/`PyQt6`/`PySide2`/`PyQt5`) widget rendering and OS IME hardware loops require a local desktop or CI matrix with those optional packages installed.

---

## 13. Verification Commands & Exact Environment Breakdown

| Command / Suite | Passed | Failed | Skipped | Environment-Blocked / Not Executed | Notes |
|---|---:|---:|---:|---|---|
| `python3 -m unittest discover -s tests -v` | 294 | 0 | 11 | `9` `test_pydantic` (`pydantic` absent), `1` `test_real_tkinter_entry_and_text_widgets` (`tkinter`/`DISPLAY` absent), `1` `test_real_qt_offscreen_widgets` (`PySide6`/`PyQt6`/`PySide2`/`PyQt5` absent) | Total `305` tests discovered (`0.50s`–`0.58s`). |
| `python3 test.py` | 23 | 0 | 0 | — | Legacy regression suite (`0.007s`). |
| `python3 scripts/validate_docs.py` | Pass | 0 | 0 | — | `4` READMEs, `100` localized pages, `243` links, semantic checks. |
| `python3 -m compileall -q parsikit benchmarks tests` | Pass | 0 | 0 | — | Exit code `0`. |
| `python3 examples/*.py` (`5` scripts) | 5 | 0 | 0 | — | All 5 demos exited `0`. |
| `python3 benchmarks/gui_benchmark.py --json` | Pass | 0 | 0 | — | Pure + simulated dispatch suites completed. |
| `python3 benchmarks/masking_benchmark.py --json` | Pass | 0 | 0 | — | All 11 masking cases completed. |
| `pytest` CLI | — | — | — | Not installed in container | Covered equivalently via `unittest discover` (and configured in `.github/workflows/ci.yml`). |
| `/usr/bin/python3.10` | — | — | — | Environment-blocked | OS `libexpat` symbol mismatch (`XML_SetHashSalt16Bytes`) prevents Python 3.10 binary startup in this container. |

---

## 14. Release-Readiness Verdict

**Conditional Go for 3.3.4 Code & Documentation Merge; Desktop GUI Toolkit Smoke Check Recommended Pre-Tag.**  
All core Python 3.10+ logic, masking security policies, mock-simulated widget adapter harnesses, unit/security/regression suites (`294` active + `23` legacy = `317` passing checks), benchmarks, and four-language documentation (`100` pages, `243` links) pass cleanly in `Python 3.11.2`. Before tagging `3.3.4` on PyPI, run the existing `tests/integration/test_gui_integration.py` (including `test_real_tkinter_entry_and_text_widgets` and `QT_QPA_PLATFORM=offscreen` `test_real_qt_offscreen_widgets`) plus Pydantic v2 tests in an environment with `pydantic>=2.0`, `tkinter`, and `PySide6`/`PyQt6` installed, and bump `__version__` only when ready to cut the release.
