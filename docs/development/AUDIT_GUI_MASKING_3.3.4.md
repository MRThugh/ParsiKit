# Engineering Audit Report: GUI & Masking Systems (ParsiKit 3.3.4)

**Target Release:** `3.3.4` (from `3.3.3`)  
**Audited Subsystems:** `parsikit/gui.py`, masking utilities in `parsikit/text.py`, model/extraction masking integration in `parsikit/models.py` & `parsikit/extraction/iranian.py`, and four-language documentation.  
**Python Baseline:** `>=3.10` (zero mandatory external dependencies)

---

## Executive Summary

A source-level inspection of `parsikit/gui.py`, `parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`, existing test suites, and localized documentation across `en`, `fa`, `fa-AF`, and `tg` identified **18 confirmed issues** (4 Critical, 8 High, 5 Medium, 1 Low) and **3 architectural/weakness observations**.

Key findings:
1. **GUI (`parsikit/gui.py`)**:
   - `_bind_tkinter` overwrites existing `<KeyRelease>` and `<Shift-space>` callbacks by omitting `add="+"`, intercepts `Ctrl+A`/`Ctrl+C`/`Tab`/`Return` shortcuts, destroys active selections and undo state by unconditionally running `delete(0, "end"); insert(0, new_val)`, and fails when `smart_spacing=True` because `smart_persian_spacing()` strips trailing spaces while the user is actively typing.
   - `_format_sheba()` erases manual typing of `"I"` / `"IR"` prefix, and `_compute_structured_cursor_pos()` misplaces the cursor when `"IR"` is auto-prepended or when invalid characters are stripped before the cursor.
   - `_compute_text_cursor_pos()` jumps the cursor when simultaneous changes occur before and after the cursor (e.g., Arabic letter normalization + snippet expansion), and `_bind_qt` uses `QString` UTF-16 `cursorPosition()` directly as Python code-point indices and unconditionally calls `setText()`, wiping Qt's undo stack and selection.
   - Documentation claims support for `tk.Text`, `QTextEdit`, `QPlainTextEdit`, `input_type="mobile"`, `input_type="card"`, `digit_style="auto"`, and `enable_shortcuts=True` default — none of which actually match `parsikit/gui.py`.
2. **Masking (`parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`)**:
   - `mask_mobile()`, `mask_card()`, and `mask_national_code()` contain fallback branches that **leak raw sensitive digits** on short/malformed/8–9-digit inputs (e.g., `mask_national_code("123456")` returns `"123456"` completely unmasked; `mask_card("6037")` returns `"6037******"`; `mask_mobile("0912345")` returns `"0912***345"` with zero hidden digits).
   - None of the four `mask_*` functions validate `mask_char` (passing `""`, whitespace, digits, or multi-character strings silently produces unmasked or misleading output).
   - `mask_email()` leaks malformed `@` structures (`"user@"` -> `"us***r@"`, `"a@b@c.com"` -> `"a*@b@c.com"`) and does not return `""` for whitespace-only inputs or `str` for non-string `None`.
   - `parsikit/models.py` bypasses masking for `< 6` digit invalid inputs (`if len(self._clean) >= 6 else self._raw`) in `NationalCode`, `MobileNumber`, `FixedLine`, and `BankCard` exceptions, and `Sheba.__init__` leaks all 8 chars for 8-char invalid inputs.

---

## Part 1 — Confirmed Defects: GUI System (`parsikit/gui.py`)

### GUI-001 — `_bind_tkinter` overwrites existing widget callbacks
- **Affected module & function:** `parsikit/gui.py` → `_bind_tkinter()`, `unbind_persian_input()`
- **Current behavior:** Lines 214 and 222 call `widget.bind("<KeyRelease>", on_key_release)` and `widget.bind("<Shift-space>", on_shift_space)` without `add="+"`.
- **Reproduction scenario:** Attach an application callback `entry.bind("<KeyRelease>", app_cb)` and then call `bind_persian_input(entry)`. `app_cb` is silently replaced and never fires again.
- **Expected behavior:** `bind_persian_input()` must preserve pre-existing application bindings (`add="+"`) and `unbind_persian_input()` must remove only ParsiKit-managed callbacks without disturbing other handlers or crashing on repeated unbinds / destroyed widgets.
- **Severity:** High
- **Backward compatibility:** Non-breaking (fixes broken application coexistence).
- **Proposed engineering solution:** Use `widget.bind(seq, wrapper, add="+")` where `wrapper` tracks an active flag or uses safe Tkinter binding removal (`unbind` with `funcid` or managed handler flag/cleanup that restores/preserves non-ParsiKit bindings even on mock or real `tk` widgets), and catch `(tk.TclError / RuntimeError / AttributeError)` explicitly instead of `except Exception`.
- **Required tests:** Test pre-existing `<KeyRelease>` callback continues firing after `bind_persian_input()` and after `unbind_persian_input()`; test repeated bind, repeated unbind, and destroyed-widget `unbind_persian_input()`.

### GUI-002 — `_bind_tkinter` interferes with Ctrl/Alt editing shortcuts, selection, and navigation keys
- **Affected module & function:** `parsikit/gui.py` → `_bind_tkinter()` (`on_key_release`, `on_shift_space`, `nav_or_mod_keys`)
- **Current behavior:** `nav_or_mod_keys` only checks a subset of keysyms (`Left`, `Right`, `Up`, `Down`, `Home`, `End`, `Prior`, `Next`, modifiers). Pressing `Ctrl+A`, `Ctrl+C`, `Tab`, `ISO_Left_Tab`, `Return`, `Escape`, `F1`–`F12`, or keypad navigation keys (`KP_Left`, etc.) triggers `on_key_release`. If `old_val != new_val`, `delete(0, "end"); insert(0, new_val)` runs and wipes out the selection (e.g., breaking `Ctrl+A` Select All). Also, `on_shift_space` calls `widget.insert("insert", "\u200C")` without replacing active selection.
- **Reproduction scenario:** Bind `text` with `digit_style="persian"`, put `"123"` in entry programmatically, press `Ctrl+A`. Selection is immediately destroyed.
- **Expected behavior:** Navigation, function, tab/enter/escape keys, and non-mutating Control/Alt/Command chords (`Ctrl+A`, `Ctrl+C`, `Ctrl+Z`, `Ctrl+Y`, etc.) must not trigger reformatting. Formatting should only run when text actually needs normalization, preserving selection when no text change occurs and minimizing edits when text changes. `Shift+Space` should replace any active selection before inserting `\u200C`.
- **Severity:** High
- **Backward compatibility:** Non-breaking.
- **Proposed engineering solution:** Expand non-mutating keysym ignore set (`Tab`, `ISO_Left_Tab`, `Return`, `KP_Enter`, `Escape`, `KP_*` nav, `F1`–`F24`, `Insert`, `Menu`, `Pause`, `Print`, `Meta_*`) and ignore events where Control/Alt/Command modifier bits are set except paste/cut (`v`, `V`, `x`, `X`). Add selection-aware replacement in `Shift+Space` and minimal-diff editing in Tkinter when `selection_present` / `delete`/`insert` are used.
- **Required tests:** Unit and integration tests for `Ctrl+A`, `Ctrl+C`, `Tab`, `Return`, `Left`/`Right`/`Home`/`End`, `Shift+Left`, and `Shift+Space` with active selection.

### GUI-003 — `smart_spacing=True` deletes trailing spaces during live typing
- **Affected module & function:** `parsikit/gui.py` → `_build_pipeline_formatter()` (`pipeline`)
- **Current behavior:** Line 165 calls `smart_persian_spacing(current)`, which executes `_MULTI_SPACE_PATTERN.sub(" ", text).strip()` (`parsikit/text.py:483`).
- **Reproduction scenario:** Bind a widget with `bind_persian_input(w, input_type="text", smart_spacing=True)`. User types `"سلام "` (trailing space before typing next word) or `"می "` (prefix + space). `smart_persian_spacing("سلام ")` strips the trailing space and returns `"سلام"`.
- **Expected behavior:** Live GUI formatting must preserve intentional leading/trailing whitespace while typing (e.g., `"سلام "` stays `"سلام "`, and `"کتاب  "` collapses to `"کتاب "` without deleting the space).
- **Severity:** Critical
- **Backward compatibility:** Non-breaking (fixes unusable live typing with `smart_spacing=True`).
- **Proposed engineering solution:** In GUI's `smart_spacing` pipeline step, preserve trailing single space (and leading whitespace if present) while still applying `smart_persian_spacing` to the interior content, without modifying `smart_persian_spacing()`'s batch-text `.strip()` contract.
- **Required tests:** Test `"سلام "`, `"می "`, `"کتاب  ها "` with `smart_spacing=True` in `bind_persian_input` pipeline.

### GUI-004 — `_format_sheba()` erases manual `"I"` / `"IR"` typing
- **Affected module & function:** `parsikit/gui.py` → `_format_sheba()`
- **Current behavior:** Lines 50–57 strip `'I'` when `clean == "I"` because `clean.startswith("IR")` is `False`, falling into `clean = "".join(c for c in clean if c.isdigit())[:24]`, returning `""`.
- **Reproduction scenario:** User clicks an empty `sheba` field and types `'i'` or `'I'`. The field immediately clears to `""`.
- **Expected behavior:** Partial `"I"` and `"IR"` prefixes must be preserved so users can type `"I"` → `"IR"` → `"IR05..."` naturally, while invalid unrelated letters are ignored and bare digits still auto-prepend `"IR"`.
- **Severity:** High
- **Backward compatibility:** Non-breaking (existing full/digit inputs produce identical output).
- **Proposed engineering solution:** If `clean == "I"`, return `"I"`; if `clean.startswith("IR")`, format `"IR" + digits[:24]`; otherwise keep digits[:24] and prepend `"IR"` if non-empty.
- **Required tests:** Test `_format_sheba("i") == "I"`, `_format_sheba("I") == "I"`, `_format_sheba("ir") == "IR"`, `_format_sheba("ir05") == "IR05"`, and full 24-digit inputs.

### GUI-005 — `_compute_structured_cursor_pos()` misplaces cursor for `sheba` auto-prefix and stripped invalid characters
- **Affected module & function:** `parsikit/gui.py` → `_compute_structured_cursor_pos()`, `_build_pipeline_formatter()`
- **Current behavior:** Line 89 counts all characters in `old_val[:old_cursor]` not in `("-", " ")`.
  1. When invalid characters (e.g., `'a'`, `'!'`) before the cursor are stripped by `_format_card_number` / `_format_national_code`, `content_count` over-counts them and jumps the cursor forward past subsequent valid digits.
  2. When `_format_sheba` auto-prepends `"IR"` to bare digits (e.g. `"0"` → `"IR0"` at `old_cursor=1`), `content_count=1` places `new_cursor=1` (`"I|R0"`) instead of `3` (`"IR0|"`).
- **Reproduction scenario:**
  - `card_number`: `old_val="6037-a991"`, `old_cursor=6` → `new_val="6037-991"`, `new_cursor` becomes `6` (`"6037-9|91"`) instead of `5` (`"6037-|991"`).
  - `sheba`: `old_val="05"`, `old_cursor=2` → `new_val="IR05"`, `new_cursor` becomes `2` (`"IR|05"`) instead of `4` (`"IR05|"`).
- **Expected behavior:** Count only semantic content characters that survive formatting (or handle auto-inserted `"IR"` prefix offset for `sheba`), so stripped invalid characters do not advance the cursor and auto-prepended `"IR"` places the cursor after the typed digits.
- **Severity:** High
- **Backward compatibility:** Preserve existing signature and behavior on valid inputs (`_compute_structured_cursor_pos("6037", "6037-", 4) == 5`).
- **Proposed engineering solution:** Add optional `content_filter` / `sheba` prefix-aware cursor helper used by `_build_pipeline_formatter` while keeping `_compute_structured_cursor_pos(old_val, new_val, old_cursor, separators=...)` backward-compatible and fixing stripped-char / prefix counting.
- **Required tests:** Regression tests for stripped invalid chars before cursor in `card_number`/`national_code`/`postal_code` and bare-digit `"IR"` prefixing in `sheba`.

### GUI-006 — `_compute_text_cursor_pos()` jumps cursor when edits occur on both sides of the cursor
- **Affected module & function:** `parsikit/gui.py` → `_compute_text_cursor_pos()`
- **Current behavior:** Uses single longest common prefix (`prefix_len`) and single longest common suffix (`suffix_len`). When both the start (before cursor) and end (after cursor) of `old_val` change in the same pass (e.g., Arabic `ي` at index 0 → `ی` AND snippet `//salam` at end → `سلام و درود`), `prefix_len == 0` and `suffix_len == 0`, so line 137 applies total length `diff = len(new_val) - len(old_val)` to `old_cursor`, jumping the cursor forward by the length of an expansion that occurred *after* the cursor.
- **Reproduction scenario:** `old_val = "ي سلام //salam"`, `old_cursor = 6` (`"ي سلام| //salam"`), `new_val = "ی سلام سلام و درود"`. `_compute_text_cursor_pos` returns `6 + 4 = 10` (`"ی سلام سلا|م و درود"`) instead of `6` (`"ی سلام| سلام و درود"`).
- **Expected behavior:** Changes occurring strictly after the cursor must not shift the cursor position.
- **Severity:** High
- **Backward compatibility:** Non-breaking (improves accuracy while matching existing single-edit cases).
- **Proposed engineering solution:** Use `difflib.SequenceMatcher(None, old_val, new_val).get_opcodes()` (standard library) to map `old_cursor` across aligned unchanged blocks and replacement spans, or track cursor per pipeline stage.
- **Required tests:** Test simultaneous prefix normalization + suffix snippet expansion, combining diacritics (`ۀ` → `هٔ`), ZWNJ insertion, and multi-space collapsing with cursor in the middle.

### GUI-007 — Qt integration uses Python string indices instead of UTF-16 code units and wipes undo history via `setText()`
- **Affected module & function:** `parsikit/gui.py` → `_bind_qt()`, `unbind_persian_input()`
- **Current behavior:**
  1. `widget.cursorPosition()` and `widget.setCursorPosition()` in Qt operate on UTF-16 code units, whereas `pipeline()` operates on Python Unicode code points. Any supplementary-plane character (e.g. emoji `😀`, U+1F600) before the cursor causes a +1 offset mismatch per emoji.
  2. Unconditionally calling `widget.setText(new_val)` clears Qt's undo/redo history and selection on every formatting pass.
  3. `unbind_persian_input()` uses `except Exception: pass` which can hide unrelated errors, and `_bind_qt()` does not guard against deleted Qt C++ wrapper objects (`RuntimeError`) when `textEdited` fires or unbinds.
  4. `enable_shortcuts` is silently ignored on Qt widgets.
- **Reproduction scenario:** Put `"😀 ی"` or `"😀123"` in `QLineEdit` with `digit_style="persian"`, cursor after `123` (Qt UTF-16 pos = 6, Python index = 5). `pipeline` treats cursor as 6 and misaligns cursor calculations. Calling `setText()` makes `widget.isUndoAvailable() == False`.
- **Expected behavior:** Convert UTF-16 offsets ↔ Python indices at the Qt boundary; apply minimal edits (`setSelection` + `insert` when supported by `QLineEdit`, falling back to `setText` for minimal mock objects) so undo history is preserved; catch `(TypeError, RuntimeError)` cleanly.
- **Severity:** High
- **Backward compatibility:** Fully compatible with `MockQLineEdit` and real `QLineEdit`.
- **Proposed engineering solution:** Add pure-Python `_py_to_utf16_index()` and `_utf16_to_py_index()` helpers, implement minimal-diff edit on Qt widgets exposing `setSelection`/`insert` (preserving undo stack), and support `QTextEdit` / `QPlainTextEdit` or explicitly scope and document supported widgets.
- **Required tests:** Unit tests for UTF-16 surrogate pairs (`😀`), minimal-edit undo preservation mock, deleted Qt object `RuntimeError` handling, and repeated bind/unbind.

### GUI-008 — Configuration options (`digit_style`, `snippets`, boolean flags) are unvalidated, and documented widget/parameter claims diverge from code
- **Affected module & function:** `parsikit/gui.py` → `bind_persian_input()`, plus `docs/*/api/dev_and_gui.md`, `docs/*/guides/gui_integration.md`
- **Current behavior:**
  1. `digit_style="auto"` (documented in all 4 languages!), or any invalid string like `digit_style="invalid"`, is silently accepted and ignored without error.
  2. `docs/*/api/dev_and_gui.md` documents `input_type` values `"mobile"` and `"card"` (actual code: `"card_number"`, `"postal_code"`, `"national_code"`, `"sheba"`, `"text"`), default `enable_shortcuts: bool = True` (actual code: `False`), and support for `tk.Text`, `QTextEdit`, and `QPlainTextEdit` (actual code crashes with `TclError`/`AttributeError` on `tk.Text` and raises `TypeError` on `QTextEdit`/`QPlainTextEdit`).
- **Reproduction scenario:** Calling `bind_persian_input(entry, digit_style="auto")` silently does nothing. Calling `bind_persian_input(tk_text, ...)` fails at runtime on `<KeyRelease>`. Calling `bind_persian_input(q_text_edit, ...)` raises `TypeError`.
- **Expected behavior:** Validate `digit_style` (raise `ValueError` on unknown values) and `snippets` (validate mapping/str types); either implement clean adapters for `tk.Text`, `QTextEdit`, and `QPlainTextEdit` or explicitly document only verified widgets. Wait: implementing lightweight, tested adapters for `tk.Text`, `QTextEdit`, and `QPlainTextEdit` makes the library actually fulfill its documented contract safely, while removing nonexistent `"mobile"`/`"card"`/"`auto"` doc inaccuracies (or supporting documented `"auto"`/`"card"`? Wait: `"card"` is not in `_FORMATTERS`; `"card_number"` is, and `"auto"`/`"mobile"` were doc typos from v3.3.1 — synchronize docs accurately to actual supported `input_type`s and defaults, and verify every advertised widget!).
- **Severity:** High
- **Backward compatibility:** Preserves all existing `bind_persian_input` signatures and defaults (`enable_shortcuts=False`, `digit_style=None`). Raising `ValueError` on invalid `digit_style` catches silent misconfiguration early.
- **Proposed engineering solution:** Validate `digit_style` against `(None, "persian", "english", "native", "none")` and validate `snippets`; add clean multiline adapters for `tk.Text` (`"1.0"`, `"end-1c"`, `mark_set("insert", ...)`) and Qt `QTextEdit`/`QPlainTextEdit` (`textChanged`, `toPlainText()`, `textCursor()`), and synchronize all 4 language docs to exact signatures, defaults, and supported widgets.
- **Required tests:** Validation tests for invalid `digit_style`, invalid `snippets`, `tk.Text` mock & real tests, `QTextEdit`/`QPlainTextEdit` mock & real tests.

### GUI-009 — Unused imports and duplicated translation tables in `parsikit/gui.py`
- **Affected module & function:** `parsikit/gui.py`
- **Current behavior:** `re`, `standardize_persian`, `beautify_persian_spacing` are imported but unused; `_TO_ENGLISH` translation table is reconstructed inside every call to `_format_national_code`, `_format_card_number`, `_format_postal_code`, `_format_sheba`, and `_format_text_default` rebuilds `str.maketrans(...)` on every keystroke.
- **Severity:** Low
- **Backward compatibility:** Non-breaking.
- **Proposed engineering solution:** Hoist precomputed translation tables to module constants and remove unused imports.
- **Required tests:** Existing formatter tests + benchmark throughput check.

---

## Part 2 — Confirmed Defects: Masking System (`parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`)

### MASK-001 — `mask_mobile()` fallback leaks full/nearly-full digits on short and malformed inputs
- **Affected module & function:** `parsikit/text.py` → `mask_mobile()` (lines 937–956)
- **Current behavior:**
  - `mask_mobile("0912345")` (7 chars) hits `cleaned.startswith("09") and len(cleaned) >= 7` → returns `"0912***345"` (**all 7 digits exposed!**).
  - `mask_mobile("09123456")` (8 chars) → `"0912***456"` (**7 of 8 digits exposed**).
  - `mask_mobile("0912")` (4 chars, documented in `docs/fa/troubleshooting.md` as `"****"`) → `"0***"` (leaks `'0'`, only 3 asterisks).
  - `mask_mobile("0")` (1 char) → `"0***"` (**leaks entire input**).
  - `mask_mobile("   ")` (whitespace) → `"***"` instead of `""`.
- **Reproduction scenario:** `mask_mobile("0912345") == "0912***345"`.
- **Expected behavior:** Valid mobiles mask to `0912***6789`. Invalid 10-digit `09...` numbers (for backward-compatible exception masking of 1-digit-short typos like `"0912345678"`) mask middle 3 digits (`"0912***678"`). Any shorter (`< 10` digits), overlong, or unclassifiable input must be fully masked without exposing prefix/suffix digits (e.g., `"0912"` → `"****"`). Whitespace-only returns `""`.
- **Severity:** Critical
- **Backward compatibility:** Preserves `"0912***6789"` for valid mobiles and `"0912***678"` for 10-digit `"0912345678"` (`test_v331_regressions.py`); fixes unsafe leaks on short/malformed inputs and aligns with `docs/fa/troubleshooting.md`.
- **Proposed engineering solution:** Validate `mask_char`; strip whitespace returning `""` if empty; use `normalize_mobile` for valid mobiles; allow 10-digit `09...` typo masking only when all chars are digits/separators and `len(digits) == 10`; fully mask all other non-empty inputs.
- **Required tests:** Matrix tests for valid (09, +98, 0098, 98, Persian/Arabic digits, formatted), 10-digit invalid `09...`, `<10` digits (`0912`, `0912345`, `09`, `0`), overlong (`09123456789012`), non-digit junk, whitespace, repeated masking.

### MASK-002 — `mask_card()` fallback exposes all digits of short inputs and trailing digits of overlong/malformed inputs
- **Affected module & function:** `parsikit/text.py` → `mask_card()` (lines 959–976)
- **Current behavior:**
  - `mask_card("6037")` returns `"6037******"` (**exposes all 4 digits**; docs claim `'****'`).
  - `mask_card("60379911")` returns `"6037******1"` (exposes 5 of 8 digits).
  - `mask_card("603799112233445566")` (18 digits) returns `"603799******445566"` (**exposes 12 digits, including 6 trailing digits**).
  - `mask_card("6037991122334455xyz")` strips `"xyz"` and formats as `"6037-99**-****-4455"` (pretending malformed alphanumeric input is a 16-digit card).
  - `mask_card("   ")` returns `"******"` instead of `""`.
- **Reproduction scenario:** `mask_card("6037") == "6037******"`.
- **Expected behavior:** Only inputs consisting solely of digits (ASCII/Persian/Arabic) and standard card separators (`-`, space) with exactly 16 digits mask to `XXXX-XX**-****-XXXX`. All other non-empty inputs (short, overlong, or containing unexpected characters) must be fully masked without leaking prefix/suffix digits. Whitespace-only returns `""`.
- **Severity:** Critical
- **Backward compatibility:** Preserves `"6037-99**-****-4455"` for valid 16-digit cards (and Luhn-invalid 16-digit cards like `"6037991122334456"` in `test_security.py`).
- **Proposed engineering solution:** Validate `mask_char`; reject non-digit/non-separator characters into full-mask fallback; check `len(digits) == 16`; return bounded full-mask (`mask_char * max(4, min(len, 16))`, so `"6037"` → `"****"`) on fallback.
- **Required tests:** Matrix tests for 16-digit English/Persian/Arabic/formatted/Luhn-invalid, `<16` digits, `>16` digits, junk letters, already-masked, whitespace.

### MASK-003 — `mask_national_code()` returns short inputs (`<= 6` chars) completely unmasked and leaks 8–9-digit codes
- **Affected module & function:** `parsikit/text.py` → `mask_national_code()` (lines 979–996)
- **Current behavior:**
  - `mask_national_code("123456")` returns `"123456"` (**0% masked — complete plaintext exposure!**).
  - `mask_national_code("1234567")` returns `"123****567"` (6 of 7 chars exposed).
  - `mask_national_code("10123458")` (valid 8-digit national code with omitted leading zeros) hits fallback and returns `"101****458"` instead of standard layout.
  - `mask_national_code("7730123452abc")` strips `"abc"` and formats as `"773-****45-2"`.
- **Reproduction scenario:** `mask_national_code("123456") == "123456"`.
- **Expected behavior:** Only clean 10-digit (or 8–9 digit with leading-zero padding? Wait: let's document exact policy — padding 8–9 digit codes or requiring 10 digits? Wait: if 8 digits `"10123458"` is padded to `"0010123458"`, `"001-****45-8"` exposes `1`, `4`, `5`, `8` and hides `0,1,2,3` (4 of 8 digits hidden), matching `format_national_code("10123458") == "001-012345-8"`! Whereas `< 8` digits or `> 10` digits or junk characters must be **fully masked**, never returned unmasked!).
- **Severity:** Critical
- **Backward compatibility:** Preserves `"773-****45-2"` for all 10-digit inputs; fixes plaintext exposure on `<= 6` chars and 7-char leaks.
- **Proposed engineering solution:** Validate `mask_char`; reject strings with non-digit/non-separator characters into full-mask fallback; accept 8–10 clean digits (zfill to 10) for `XXX-****XX-X` masking; return bounded full-mask (`mask_char * max(4, min(len, 10))`) for `< 8` or `> 10` digits or malformed inputs.
- **Required tests:** Test `10`-digit, `8`-digit, `9`-digit, `<=6`-digit (`"123"`, `"123456"`), `7`-digit, `11+`-digit, Persian/Arabic digits, formatted, junk chars, whitespace.

### MASK-004 — `mask_email()` mishandles malformed `@` inputs, whitespace, and non-str inputs
- **Affected module & function:** `parsikit/text.py` → `mask_email()` (lines 999–1019)
- **Current behavior:**
  - `mask_email("user@")` returns `"us***r@"` (leaks 3 chars of local part despite missing domain).
  - `mask_email("@example.com")` returns `"*@example.com"`.
  - `mask_email("a@b@c.com")` splits on first `@` and returns `"a*@b@c.com"`.
  - `mask_email("ali @ example.com")` masks whitespace into `"al*** @ example.com"`.
  - `mask_email("   ")` returns `"   "` instead of `""`.
  - `mask_email(None)` returns `None` instead of `""`.
  - Uses broad `except Exception: return cleaned`.
- **Reproduction scenario:** `mask_email("secretuser@") == "se*******r@"`.
- **Expected behavior:** Empty/whitespace-only returns `""`. Valid single-`@` emails with non-empty local part, non-empty domain (no whitespace in local or domain) mask the local part while preserving domain (supporting subdomains and Unicode/IDN domains). Malformed `@` inputs (missing local, missing domain, multiple `@`, internal whitespace) must be safely masked (e.g., `mask_char * 4` or `***@***` — fully masking local part and avoiding broken `@` leakage) without exposing partial characters. Inputs with no `@` (e.g. `"not-an-email"`) preserve backward-compatible behavior or wait — if `"not-an-email"` is tested in `test_text.py:138`, preserve `"not-an-email"` for `@`-less strings while clearly documenting this behavior!
- **Severity:** High
- **Backward compatibility:** Preserves all existing `test_text.py` assertions (`ali@example.com`, `kamrani.exe@gmail.com`, `ax@example.com`, `a@example.com`, `""`, `"not-an-email"`).
- **Proposed engineering solution:** Validate `mask_char`; handle `None` / empty / whitespace cleanly; parse strictly for single `@` with non-empty, whitespace-free `username` and `domain`; fully mask malformed `@` addresses (e.g. `f"{mask_char * 3}@{mask_char * 3}"` or `mask_char * 4`); remove broad `except Exception`.
- **Required tests:** Test 1-char, 2-char, 3-char, long usernames, subdomains, Unicode/IDN emails, `"user@"`, `"@domain.com"`, `"a@b@c.com"`, `"ali @ gmail.com"`, `"   "`, `"not-an-email"`.

### MASK-005 — Lack of `mask_char` validation across all masking functions
- **Affected module & function:** `parsikit/text.py` → `mask_mobile()`, `mask_card()`, `mask_national_code()`, `mask_email()`
- **Current behavior:** Passing `mask_char=""`, `mask_char=" "`, `mask_char="0"`, or `mask_char="***"` succeeds silently, producing unmasked outputs (`"09126789"`), digit-ambiguous outputs (`"09120006789"`), or distorted chunk widths.
- **Reproduction scenario:** `mask_card("6037991122334455", mask_char="")` → `"6037-99-4455"`; `mask_mobile("09123456789", mask_char="0")` → `"09120006789"`.
- **Expected behavior:** Raise `ValueError` if `mask_char` is not a `str` of length `1`, is whitespace, is a digit (`0-9`, `۰-۹`, `٠-٩`), or is a control character.
- **Severity:** High
- **Backward compatibility:** Non-breaking for valid mask characters (`"*"`, `"X"`, `"#"`, `"•"`, etc.); prevents insecure/ambiguous configurations.
- **Proposed engineering solution:** Centralize `_validate_mask_char(mask_char: str) -> str` in `parsikit/text.py`.
- **Required tests:** Test `ValueError` for `""`, `"**"`, `" "`, `"\n"`, `"0"`, `"۵"`, `"٥"`, non-string `mask_char`; test valid chars `"*"`, `"X"`, `"#"`, `"•"`.

### MASK-006 — Domain models bypass masking for `< 6` digit inputs in exceptions and have inconsistent `.masked` fallbacks
- **Affected module & function:** `parsikit/models.py` → `NationalCode.__init__`, `NationalCode.masked`, `MobileNumber.__init__`, `MobileNumber.masked`, `FixedLine.__init__`, `BankCard.__init__`, `BankCard.masked`, `Sheba.__init__`, `VehiclePlate.__init__`
- **Current behavior:**
  - Lines 167, 229, 289, 350 use `if len(self._clean) >= 6 else self._raw`, exposing up to 5 raw digits unmasked in exception messages.
  - `NationalCode("123", strict=False).masked` calls `mask_national_code("0000000123")` → `"000-****12-3"`, exposing all 3 input digits due to `.zfill(10)`.
  - `MobileNumber("12345", strict=False).masked` calls `mask_mobile("012345")`.
  - `BankCard("abc", strict=False).masked` returns `self._raw` (`"abc"`) unmasked.
  - `Sheba("IR123456").__init__` (`len == 8`) formats `f"{self._clean[:4]}****{self._clean[-4:]}"` → `"IR12****3456"`, exposing all 8 characters.
  - `VehiclePlate.__init__` includes raw `self._raw` in `InvalidPlateError`.
- **Reproduction scenario:** `NationalCode("12345")` raises `InvalidNationalCodeError("The national code '12345' is invalid.")`. `Sheba("IR123456")` raises `InvalidShebaError("The Sheba code 'IR12****3456' is invalid.")`.
- **Expected behavior:** Exception messages and `.masked` properties must never leak raw values when invalid/short; `NationalCode.masked` should not `zfill` invalid `< 8` digit codes before masking; `Sheba` exception masking should require `len >= 12` before keeping 4+4 edges; `VehiclePlate` should mask plate digits/text in `InvalidPlateError`.
- **Severity:** High
- **Backward compatibility:** Preserves all existing valid/invalid model behaviors and `test_v331_regressions.py` / `test_security.py` / `test_v332_regressions.py` assertions.
- **Proposed engineering solution:** Remove the `>= 6` bypass in model `__init__` methods (always use `mask_*`), guard `.masked` on invalid short inputs, update `Sheba` exception masking threshold to `>= 12`, and mask `VehiclePlate` in `InvalidPlateError`.
- **Required tests:** Security tests checking no raw PII appears in exceptions for short/malformed `NationalCode`, `MobileNumber`, `FixedLine`, `BankCard`, `Sheba`, `VehiclePlate`, and `.masked` under `strict=False`.

### MASK-007 — Extraction masking edge cases (`parsikit/extraction/iranian.py`)
- **Affected module & function:** `parsikit/extraction/iranian.py` → `_mask_sheba()`, `_mask_landline()`, `_mask_digits_keep_edges()`
- **Current behavior:**
  - `_mask_sheba` slices `clean[:4]` + `****` + `clean[-4:]` without checking `len(clean) >= 12` (safe for regex-matched 26-char Shebas, unsafe if called directly on short values).
  - `_mask_landline` slices `norm_phone[:3] + "****" + norm_phone[-4:]` without short-length guard.
  - `_mask_digits_keep_edges(bill_id, 3, 2)` on a 6-digit bill ID reveals 5 of 6 digits (`left + right = 5`), masking only 1 digit.
- **Severity:** Medium
- **Backward compatibility:** Preserves 26-char Sheba, 11-digit landline, 10-digit postal, 11-digit corporate ID masking formats; hardens short-length guards and minimum masked-digit ratio for 6-digit bill IDs.
- **Proposed engineering solution:** Guard `_mask_sheba` and `_mask_landline` against short strings, and in `_mask_digits_keep_edges` ensure at least 2 (or `>= len // 3`) digits are masked for short 6-digit bill IDs.
- **Required tests:** Unit and security tests for `extract_iranian_data(..., mask=True, include_invalid=True)` across all 9 entity types including short bill IDs.

---

## Part 3 — Documentation Discrepancies

### DOC-001 — `docs/{en,fa,fa-AF,tg}/api/dev_and_gui.md` and `guides/gui_integration.md` document non-existent parameters, defaults, and unverified widgets
- **Affected files:** `docs/en/api/dev_and_gui.md`, `docs/fa/api/dev_and_gui.md`, `docs/fa-AF/api/dev_and_gui.md`, `docs/tg/api/dev_and_gui.md`, `docs/*/guides/gui_integration.md`, `docs/fa/troubleshooting.md`
- **Discrepancies found:**
  1. `digit_style: str = "auto"` documented; code has `digit_style: Literal["persian", "english", "native", "none"] | None = None` (`"auto"` does not exist).
  2. `enable_shortcuts: bool = True` documented; code has `enable_shortcuts: bool = False`.
  3. `input_type` documented as `"text"`, `"national_code"`, `"mobile"`, `"card"`, `"sheba"`; code supports `"text"`, `"national_code"`, `"card_number"`, `"postal_code"`, `"sheba"` (`"mobile"` and `"card"` do not exist).
  4. `tk.Text`, `QTextEdit`, `QPlainTextEdit` documented as supported, but fail at runtime in v3.3.3.
  5. `docs/fa/troubleshooting.md:124-125` documents `mask_mobile("0912") == "****"` and `mask_card("6037") == "****"`, which actual v3.3.3 code failed to return.
- **Severity:** Medium
- **Proposed engineering solution:** Align code & docs: implement verified `tk.Text`, `QTextEdit`, `QPlainTextEdit` support (with tests) AND fix all 4 language docs to accurately reflect `bind_persian_input()` parameters, defaults, supported `input_type`s, known limitations, and masking behavior.

---

## Prioritized Implementation Plan for ParsiKit 3.3.4

1. **P0 — Masking Security & Policy Consistency (`parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`)**:
   - Implement centralized `_validate_mask_char()` and consistent empty/whitespace/malformed fallback policies across `mask_mobile`, `mask_card`, `mask_national_code`, `mask_email`.
   - Fix short/invalid leaks in `models.py` (`__init__` exceptions and `strict=False` `.masked`) and `extraction/iranian.py` edge helpers.
2. **P1 — GUI Core Architecture, Formatters & Cursor Engine (`parsikit/gui.py`)**:
   - Separate internal responsibilities cleanly: config validation, input formatting (fixing `_format_sheba` `"I"`/`"IR"` typing and live-typing `smart_spacing`), cursor/selection engine (`difflib.SequenceMatcher`-based text cursor mapping, semantic-token structured cursor mapping, UTF-16 <-> Python index helpers).
3. **P1 — Tkinter & Qt Widget Adapters (`parsikit/gui.py`)**:
   - Fix Tkinter callback coexistence (`add="+"`), safe unbinding, shortcut/navigation key filtering, selection preservation, and `tk.Text` multiline adapter.
   - Fix Qt UTF-16 indexing, minimal-edit undo preservation (`setSelection`+`insert` with `setText` fallback), deleted-widget `RuntimeError` safety, and `QTextEdit`/`QPlainTextEdit` adapters.
4. **P2 — Comprehensive Tests & Benchmarks**:
   - Expand `tests/unit/test_gui.py`, `tests/unit/test_text.py`, add `tests/security/test_masking.py`, `tests/integration/test_gui_integration.py`, `tests/regression/test_gui_masking_regressions.py`.
   - Create `benchmarks/gui_benchmark.py` and `benchmarks/masking_benchmark.py` using `time.perf_counter_ns()`.
5. **P2 — Four-Language Documentation & Final Engineering Report**:
   - Synchronize `en`, `fa`, `fa-AF`, and `tg` API/guide/troubleshooting docs and produce `docs/development/GUI_MASKING_UPGRADE_3.3.4.md`.

---

## Part 4 — Updated Hardening Issue List (Verification Pass)

Verification against the updated source code (`parsikit/gui.py`, `parsikit/text.py`, `parsikit/models.py`, `parsikit/extraction/iranian.py`), regression suites, benchmarks, and all 100+ documentation files identified **6 remaining issues** requiring resolution before `3.3.4` completion:

### MASK-H01 — 10-digit invalid mobile numbers still leak 7 of 10 digits (`"0912345678"` → `"0912***678"`)
- **Affected file & function:** `parsikit/text.py` → `mask_mobile()` (lines 976–980); `tests/regression/test_v331_regressions.py` → `test_regression_exception_privacy_masking` (lines 219–222)
- **Actual root cause:** `parsikit.validators.is_valid_mobile` / `normalize_mobile` (`parsikit/validators.py:266–289`) strictly enforce `^(?:\+98|0098|98|0)?9\d{9}$` (exact 10 digits after optional trunk/country prefix, i.e., 11-digit national format `09XXXXXXXXX`). However, `mask_mobile()` kept a compatibility branch `if digits.startswith("09") and len(digits) == 10:` solely to satisfy the legacy `"0912***678"` assertion in `tests/regression/test_v331_regressions.py`.
- **Reproduction case:** `mask_mobile("0912345678")` returns `"0912***678"`, and `MobileNumber("0912345678")` raises `InvalidMobileError("The mobile number '0912***678' is invalid.")`, revealing 70% of an invalid candidate.
- **Expected behavior:** Only inputs accepted by ParsiKit's official mobile rules (`is_valid_mobile` / `normalize_mobile`) may use partial `"0912***6789"` masking. Any invalid mobile-like input — including 10-digit `"0912345678"` — must be conservatively full-masked (`"**********"`).
- **Severity:** High
- **Required fix:** Remove the 10-digit `09...` partial-masking branch from `mask_mobile()` so all non-valid inputs fall into `_bounded_full_mask(...)`; replace the `"0912***678"` assertion in `tests/regression/test_v331_regressions.py` with non-exposure assertions (`"**********"`, `notIn("0912345678")`, `notIn("0912")`) and document the security rationale.
- **Required regression test:** Security & regression tests asserting `mask_mobile("0912345678") == "**********"` and `MobileNumber("0912345678")` exception message neither contains `"0912345678"` nor `"0912***678"`.

### MASK-H02 — Domain model and extraction edge-keeping thresholds are too permissive for short invalid IBAN/landline inputs
- **Affected file & function:** `parsikit/models.py` → `Sheba.__init__` (lines 421–427), `FixedLine.__init__` (lines 293–295); `parsikit/extraction/iranian.py` → `_mask_sheba()` (lines 108–116), `_mask_landline()` (lines 119–127)
- **Actual root cause:** `Sheba.__init__` and `_mask_sheba()` keep 4 leading and 4 trailing characters whenever `len >= 12` (exposing 8 of 12 characters = 67% on malformed 12-char inputs like `"IR1234567890"`). Similarly `_mask_landline()` keeps 3+3=6 of 10 digits for 10-digit inputs, and `FixedLine.__init__` delegates to `mask_mobile()`.
- **Reproduction case:** `Sheba("IR1234567890")` raises `InvalidShebaError("The Sheba code 'IR12****7890' is invalid.")` exposing 8 of 12 chars; `_mask_landline("2188888888")` returns `"218****888"`.
- **Expected behavior:** Require `len >= 20` (near full 26-char IBAN length) before preserving `IRxx...xxxx` edges in `Sheba` exceptions and `_mask_sheba()`, and require full 11-digit normalized landline length before preserving 3+4 edges in `_mask_landline()`, using conservative full masking for shorter invalid lengths. Also document `mask_email("not-an-email")` `@`-less contract explicitly as display-safe redaction scope.
- **Severity:** Medium
- **Required fix:** Raise edge-keeping threshold to `>= 20` in `Sheba.__init__` and `_mask_sheba()`, tighten `_mask_landline()` to keep edges only for `len(clean) == 11`, and verify `FixedLine` non-leakage on all invalid inputs.
- **Required regression test:** Security tests for 12–19 char `Sheba` values (while verifying 26-char invalid `Sheba` still yields `IR00****...`) and 10-digit invalid `_mask_landline`.

### GUI-H01 — Tkinter event filtering omits Alt/Command chords & OS IME layout keys, and misses `CTkTextbox` unwrapping
- **Affected file & function:** `parsikit/gui.py` → `_should_ignore_tk_event()` (lines 32–46, 433–442), `bind_persian_input()` (line 808), `unbind_persian_input()` (line 693)
- **Actual root cause:** `_should_ignore_tk_event` checks `_TK_CTRL_MASK` (`0x0004`) only, so `Alt+A`, `Alt+Left`, or OS keyboard-layout switching keys (`ISO_Next_Group`, `ISO_Prev_Group`, `Mode_switch`, `Multi_key`, `XF86*`) can trigger `on_key_release` and clear active selection or run formatting unexpectedly. Additionally, widget unwrapping checks `_entry` (`CTkEntry`) but not `_textbox` (`CTkTextbox`).
- **Reproduction case:** Bind a `RealisticTkEntry`, select text, emit `Alt+a` (`state=0x0008` on X11 or `0x20000` on Windows) or `ISO_Next_Group`; formatting fires unnecessarily when `old_val != new_val` and clears selection. Bind a mock `CTkTextbox` (`_textbox=...`); raises `TypeError` instead of attaching to `_textbox`.
- **Expected behavior:** Ignore `Alt` modifier chords (`state & 0x20008`) and IME/layout/XF86 keysyms without interfering with `Shift`, `CapsLock`, or `NumLock` typing; unwrap `CTkTextbox` (`_textbox`) alongside `CTkEntry` (`_entry`).
- **Severity:** Medium
- **Required fix:** Update `_should_ignore_tk_event` and `_TK_NON_EDIT_KEYSYMS`, and add shared `_unwrap_widget()` helper used by both `bind_persian_input` and `unbind_persian_input`.
- **Required regression test:** Tests for `Alt+a` (`0x0008` and `0x20000`), `Shift+A` / `CapsLock` (`0x0002`) / `NumLock` (`0x0010`) still formatting, `ISO_Next_Group`, and `CTkTextbox` (`_textbox`) bind/unbind.

### GUI-H02 — Qt `QShortcut` cleanup does not detach C++ parent and real-toolkit offscreen tests are absent
- **Affected file & function:** `parsikit/gui.py` → `unbind_persian_input()` (lines 758–768); `tests/integration/test_gui_integration.py`
- **Actual root cause:** On repeated `bind_persian_input(..., enable_shortcuts=True)` / `unbind_persian_input()`, `_parsikit_qt_shortcut` disables and disconnects the `QShortcut`, but does not call `setParent(None)` / `deleteLater()` when available. Moreover, `tests/integration/test_gui_integration.py` defines a real Tkinter test but has no `QT_QPA_PLATFORM=offscreen` real `PySide6`/`PyQt6`/`PySide2`/`PyQt5` test harness.
- **Reproduction case:** Repeatedly bind/unbind a real Qt widget with `enable_shortcuts=True`; disabled `QShortcut` children stay parented to the widget until widget destruction. Running the suite with `PySide6` or `PyQt6` installed exercises mocks rather than real Qt widgets.
- **Expected behavior:** Detach/schedule deletion on `QShortcut` during `unbind_persian_input()` when methods exist, and include clean `skipUnless`-gated real Qt offscreen integration tests across `QLineEdit`, `QTextEdit`, and `QPlainTextEdit`.
- **Severity:** Medium
- **Required fix:** Call `setParent(None)` / `deleteLater()` safely inside `unbind_persian_input()`, and add real Qt offscreen tests gated on Qt availability in `tests/integration/test_gui_integration.py`.
- **Required regression test:** Mock test confirming shortcut `setParent(None)` / `deleteLater()` invocation on unbind, plus gated real-Qt offscreen tests.

### DOC-H01 — Four-language documentation synchronization gaps and missing automated semantic checks
- **Affected files:** `README.tg.md`, `README*.md`, `CHANGELOG.md`, `docs/{en,fa,fa-AF,tg}/{installation.md,troubleshooting.md,faq.md,api/text.md,api/dev_and_gui.md,api/models.md,api/extraction.md,api/reshaper.md,guides/forms_and_security.md,guides/gui_integration.md,tutorials/text_processing.md}`, `scripts/validate_docs.py`
- **Actual root cause:** Previous doc edits touched only 3 pages (`dev_and_gui.md`, `text.md`, `gui_integration.md`), leaving stale `3.3.2` references in `installation.md` (`fa`, `fa-AF`, `tg`), `troubleshooting.md`, `forms_and_security.md`, `faq.md`, and `reshaper.md`; missing GUI binding section in `README.tg.md`; missing masking section in `en`/`fa-AF`/`tg` `tutorials/text_processing.md`; missing sections #5/#6 in `en`/`fa-AF`/`tg` `troubleshooting.md`; and missing automated signature/value consistency validation in `scripts/validate_docs.py`.
- **Severity:** Medium
- **Required fix:** Perform full four-language documentation audit (`docs/development/DOCUMENTATION_AUDIT_3.3.4.md`), synchronize all affected pages in natural English, Iranian Persian, Afghan Dari, and Tajik Cyrillic, and add semantic/signature assertions to `scripts/validate_docs.py`.
- **Required regression test:** `python3 scripts/validate_docs.py` and `tests/unit/test_docs.py` enforcing 0 broken links, 4-language parity, and no stale API claims.

### BENCH-H01 — Benchmark suite omits adapter-dispatch comparison, malformed 10-digit mobile case, and baseline provenance note
- **Affected files:** `benchmarks/gui_benchmark.py`, `benchmarks/masking_benchmark.py`
- **Actual root cause:** `benchmarks/gui_benchmark.py` measures formatting/cursor helpers accurately, but does not separate pure formatter/pipeline microbenchmarks from simulated widget dispatch overhead or document the absence of an inline `3.3.3` git history commit in this workspace. `benchmarks/masking_benchmark.py` also does not benchmark the newly hardened 10-digit invalid mobile fallback (`"0912345678"`).
- **Severity:** Low
- **Required fix:** Keep pure microbenchmarks clearly grouped, add simulated widget-handler benchmark cases and `"0912345678"` masking case, and include explicit JSON metadata recording why no live `3.3.3` baseline commit comparison is fabricated.
- **Required regression test:** Executing both benchmark scripts with `--json` succeeds and produces deterministic structured telemetry.

---

## Part 5 — Final Remediation Issue Inventory

Independent verification against the codebase, test suites, benchmarks, and documentation identified **4 remaining issues** addressed in this final remediation phase:

### MASK-R01 — `mask_email()` lacks domain-label validation, length bounds, and pre-strip control-character rejection
- **Affected file & function:** `parsikit/text.py` → `mask_email()` (lines 1028–1064)
- **Reproduction case:**
  - `mask_email("alice@bad!domain.com")` → `'al***e@bad!domain.com'`
  - `mask_email("alice@-bad.com")` → `'al***e@-bad.com'`
  - `mask_email("alice@bad-.com")` → `'al***e@bad-.com'`
  - `mask_email("alice@localhost")` → `'al***e@localhost'`
  - `mask_email("alice\x00@example.com")` → `'al***\x00@example.com'`
  - `mask_email("alice@example.com\n")` → `'al***e@example.com'` (control character stripped instead of rejected)
- **Actual root cause:** `mask_email()` only checks for whitespace, leading/trailing dots, and `".."`, relying on none of DNS hostname label rules (`[L/N]` boundaries, no leading/trailing `-`, valid characters, `>= 2` labels with alphabetic TLD, valid IDNA Punycode), omits length bounds (`<= 254` total, `<= 64` local, `<= 253` domain, `<= 63` label), and calls `.strip()` before scanning for Unicode category `"C"` control/format characters.
- **Expected behavior:** Any control/format character anywhere in input, malformed local parts, invalid/single-label/numeric-only/overlong domains, or failed IDNA conversion must conservatively return `f"{mask_char * 3}@{mask_char * 3}"` (or bounded full mask for `@`-less strings with control chars), while preserving standard emails, subdomains, `+` tags, valid Unicode/IDN domains (e.g., `"علی@مثال.ایران"`), and backward-compatible trimmed `@`-less non-email strings (`"not-an-email"`).
- **Severity:** High
- **Implementation plan:** Add `_has_control_or_format_char()`, `_is_valid_email_local()`, and `_is_valid_email_domain()` (combining strict Unicode/ASCII label validation with `idna` encoding validation for non-ASCII domains) and enforce pre-strip control checks and length bounds in `mask_email()`.
- **Regression test:** Exhaustive matrix in `tests/security/test_masking.py`, `tests/unit/test_text.py`, and `tests/regression/test_gui_masking_regressions.py`.

### MASK-R02 — Control/newline handling in `mask_mobile`/`mask_card`/`mask_national_code` and docstring/doc precision on structural vs checksum validation
- **Affected file & function:** `parsikit/text.py` → `mask_mobile()`, `mask_card()`, `mask_national_code()` (lines 956–1026)
- **Reproduction case:**
  - `mask_card("6037\n991122334455")` → `'6037-99**-****-4455'` (matches `\s` in `[\d\s\-]+` instead of treating `\n` as malformed)
  - `mask_mobile("09123456789\n")` → `'0912***6789'` (trailing newline stripped by `.strip()`)
- **Actual root cause:** `.strip()` runs without checking raw input for control/format characters (`\n`, `\r`, `\x00`, etc.), and regexes use `\s` (which includes `\n`, `\r`, `\t`, `\v`, `\f`) instead of horizontal space `" "`. Additionally, docstrings should explicitly clarify that `mask_card()` checks 16-digit structure (not Luhn), `mask_national_code()` checks 8–10 digit structure (not national-code checksum), and `mask_email()` checks structural syntax (not full RFC 5322).
- **Expected behavior:** Reject control/invisible format characters (`Cc`/`Cf`/`Cs`) before trimming, accept only space `" "` and `"-"` (plus `"()"` in mobile fallback) as formatting separators, fall back to conservative full masking on control-char inputs, and document exact validation boundaries accurately.
- **Severity:** Medium
- **Implementation plan:** Check raw input control/format characters in `mask_mobile`, `mask_card`, `mask_national_code`, restrict separator regexes to horizontal spaces, and refine docstrings.
- **Regression test:** Security tests verifying newline/null-byte inputs to `mask_mobile`, `mask_card`, and `mask_national_code` produce conservative full masks without exposing digits or injecting newlines.

### GUI-R01 — Qt zero-length selection guard & incomplete real-toolkit integration test matrix
- **Affected file & function:** `parsikit/gui.py` → `_bind_qt_line_edit()` (lines 592–600); `tests/integration/test_gui_integration.py` (lines 450–507)
- **Reproduction case:** On `QLineEdit` pure insertions (`utf16_del_len == 0`), calling `setSelection(utf16_start, 0)` relies on Qt's implicit 0-length clear behavior instead of explicitly positioning cursor with `setCursorPosition(utf16_start)` before `insert()`. Meanwhile, `_REAL_QT` / `_HAS_REAL_TK` integration tests only exercise simple forward typing instead of the full editing matrix (backspace/delete, paste, undo/redo, selection replacement, combining characters, repeated bind/unbind, destroyed cleanup).
- **Actual root cause:** Early real-widget hooks only covered smoke checks rather than full editing lifecycles.
- **Expected behavior:** Explicitly call `setCursorPosition(utf16_start)` when `utf16_del_len == 0` in `_bind_qt_line_edit()`, and expand both simulated and `skipUnless`-gated real Tkinter/Qt integration tests across typing, middle edits, backspace/delete, selection replacement, paste, undo/redo, emojis, combining chars, smart spacing, ZWNJ, empty input, and repeated bind/unbind.
- **Severity:** Medium
- **Implementation plan:** Refine `_bind_qt_line_edit` zero-delete branch cleanly, and expand `tests/integration/test_gui_integration.py` (keeping real-toolkit tests strictly gated so environment blocks are reported honestly as skipped).
- **Regression test:** Expanded `TestGuiIntegration` simulated and `skipUnless`-gated real widget test methods.

### DOC-R01 — Complete README coverage (`docs/README.md`), masking policy precision, and automated doc validation gaps
- **Affected files:** `docs/README.md`, `README*.md`, `CHANGELOG.md`, `docs/{en,fa,fa-AF,tg}/*`, `docs/development/DOCUMENTATION_AUDIT_3.3.4.md`, `scripts/validate_docs.py`
- **Reproduction case:** `docs/README.md` does not index the `3.3.4` audit/remediation reports; localized API docs (`api/text.md`, `troubleshooting.md`, `guides/forms_and_security.md`) do not yet detail the hardened `mask_email()` domain/control rules or explicitly clarify structural-vs-checksum boundaries (`mask_card` != Luhn, `mask_national_code` != checksum, `mask_email` != full RFC 5322); and `scripts/validate_docs.py` omits checks on `docs/README.md` and email/redaction semantic checks.
- **Expected behavior:** Every README (including `docs/README.md`) and all 4-language pages accurately document the real implemented behavior, optional external GUI toolkit requirement, non-cryptographic redaction scope, and verification boundaries, with `validate_docs.py` enforcing them automatically.
- **Severity:** Medium
- **Implementation plan:** Synchronize `docs/README.md`, `README*.md`, `CHANGELOG.md`, and affected `docs/{en,fa,fa-AF,tg}/*` pages, update `DOCUMENTATION_AUDIT_3.3.4.md` with complete per-file inventory, and strengthen `scripts/validate_docs.py`.
- **Regression test:** `python3 scripts/validate_docs.py` and `tests/unit/test_docs.py`.


