"""
parsikit.gui
~~~~~~~~~~~~
Cross-platform, GUI-agnostic dynamic typing helpers for Persian interfaces.
Integrates with Tkinter (Entry, Text), CustomTkinter (CTkEntry, CTkTextbox), and
PySide/PyQt (QLineEdit, QTextEdit, QPlainTextEdit).
"""

from __future__ import annotations

from collections.abc import Mapping
from difflib import SequenceMatcher
from typing import Any, Callable, Literal

from parsikit.number import english_to_persian, persian_to_english
from parsikit.text import expand_snippets, normalize_digits, smart_persian_spacing

# Precomputed translation tables hoisted to module scope to avoid per-keystroke allocations
_TO_ENGLISH = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ARABIC_CHAR_NORM = str.maketrans({
    "\u064A": "\u06CC",  # ي -> ی
    "\u0649": "\u06CC",  # ى -> ی
    "\u0643": "\u06A9",  # ك -> ک
    "\u0629": "\u0647",  # ة -> ه
    "\u06C0": "\u0647\u0654",  # ۀ -> هٔ
})

_VALID_DIGIT_STYLES: tuple[str | None, ...] = (None, "persian", "english", "native", "none")
_STRUCTURED_TYPES: frozenset[str] = frozenset({"national_code", "card_number", "postal_code", "sheba"})

# Keys that move focus/cursor or perform non-editing actions and must never trigger reformatting
_TK_NON_EDIT_KEYSYMS: frozenset[str] = frozenset({
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
    "Meta_L", "Meta_R", "Super_L", "Super_R", "Hyper_L", "Hyper_R",
    "Caps_Lock", "Num_Lock", "Scroll_Lock",
    "Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next",
    "Page_Up", "Page_Down",
    "KP_Left", "KP_Right", "KP_Up", "KP_Down", "KP_Home", "KP_End",
    "KP_Prior", "KP_Next", "KP_Enter",
    "Tab", "ISO_Left_Tab", "Return", "Escape", "Insert", "Menu", "Pause", "Print", "Break",
    "Multi_key", "Mode_switch", "ISO_Next_Group", "ISO_Prev_Group", "Execute", "Help", "Select",
    *(f"F{i}" for i in range(1, 25)),
})

# Modifier bitmasks in Tkinter event.state:
# - ControlMask = 0x0004
# - Alt/Mod1 (X11 0x0008, Windows Alt 0x20000); leaves Shift (0x0001), Lock (0x0002), NumLock (0x0010) active
_TK_CTRL_MASK = 0x0004
_TK_ALT_MASK = 0x20008
_TK_MOD_MUTATING_KEYSYMS: frozenset[str] = frozenset({"v", "V", "x", "X", "Insert"})


def _unwrap_widget(widget: Any) -> Any:
    """Unwrap CustomTkinter wrapper widgets (CTkEntry._entry, CTkTextbox._textbox)."""
    if hasattr(widget, "_entry"):
        return widget._entry
    if hasattr(widget, "_textbox"):
        return widget._textbox
    return widget


# ---------------------------------------------------------------------------
# Internal Widget & Lifecycle Error Helpers
# ---------------------------------------------------------------------------

def _get_tk_lifecycle_errors() -> tuple[type[BaseException], ...]:
    """Return Tkinter/widget lifecycle exception classes without eagerly importing tkinter."""
    errors: list[type[BaseException]] = [AttributeError, RuntimeError, ValueError]
    try:
        import tkinter
        errors.append(tkinter.TclError)
    except ImportError:
        pass
    return tuple(errors)


def _is_tk_text_widget(widget: Any) -> bool:
    """Detect multiline Tkinter Text widgets vs single-line Entry widgets."""
    return hasattr(widget, "mark_set") and not hasattr(widget, "icursor")


def _is_tk_entry_widget(widget: Any) -> bool:
    """Detect single-line Tkinter/CustomTkinter Entry widgets."""
    return (
        hasattr(widget, "bind")
        and hasattr(widget, "insert")
        and hasattr(widget, "delete")
        and hasattr(widget, "get")
        and hasattr(widget, "index")
        and hasattr(widget, "icursor")
        and not _is_tk_text_widget(widget)
    )


def _is_qt_line_edit(widget: Any) -> bool:
    """Detect PyQt/PySide QLineEdit-compatible widgets."""
    return (
        hasattr(widget, "textEdited")
        and hasattr(widget, "setText")
        and hasattr(widget, "setCursorPosition")
        and hasattr(widget, "cursorPosition")
    )


def _is_qt_text_edit(widget: Any) -> bool:
    """Detect PyQt/PySide QTextEdit or QPlainTextEdit-compatible widgets."""
    return (
        hasattr(widget, "textChanged")
        and hasattr(widget, "toPlainText")
        and hasattr(widget, "setPlainText")
        and hasattr(widget, "textCursor")
        and hasattr(widget, "setTextCursor")
    )


# ---------------------------------------------------------------------------
# Input Normalization & Structured Formatters
# ---------------------------------------------------------------------------

def _format_national_code(val: str) -> str:
    clean = "".join(c for c in str(val).translate(_TO_ENGLISH) if c.isdigit())[:10]
    if len(clean) <= 3:
        return clean
    if len(clean) <= 9:
        return f"{clean[:3]}-{clean[3:]}"
    return f"{clean[:3]}-{clean[3:9]}-{clean[9]}"


def _format_card_number(val: str) -> str:
    clean = "".join(c for c in str(val).translate(_TO_ENGLISH) if c.isdigit())[:16]
    chunks = [clean[i:i + 4] for i in range(0, len(clean), 4)]
    return "-".join(chunks)


def _format_postal_code(val: str) -> str:
    clean = "".join(c for c in str(val).translate(_TO_ENGLISH) if c.isdigit())[:10]
    if len(clean) <= 5:
        return clean
    return f"{clean[:5]}-{clean[5:]}"


def _format_sheba(val: str) -> str:
    clean = "".join(
        c for c in str(val).translate(_TO_ENGLISH).upper()
        if c.isdigit() or ("A" <= c <= "Z")
    )
    if clean == "I":
        return "I"
    if clean.startswith("IR"):
        clean_digits = "".join(c for c in clean[2:] if c.isdigit())[:24]
        clean = "IR" + clean_digits
    else:
        clean_digits = "".join(c for c in clean if c.isdigit())[:24]
        clean = f"IR{clean_digits}" if clean_digits else ""
    chunks = [clean[i:i + 4] for i in range(0, len(clean), 4)]
    return " ".join(chunks)


def _format_text_default(val: str) -> str:
    """Standard character normalization without disrupting active typing spaces."""
    return val.translate(_ARABIC_CHAR_NORM)


_FORMATTERS: dict[str, Callable[[str], str]] = {
    "text": _format_text_default,
    "national_code": _format_national_code,
    "card_number": _format_card_number,
    "postal_code": _format_postal_code,
    "sheba": _format_sheba,
}


def _apply_live_smart_spacing(text: str) -> str:
    """Apply smart_persian_spacing while preserving line breaks and live typing trailing spaces."""
    if not text:
        return text

    result_lines: list[str] = []
    for line in text.split("\n"):
        if not line:
            result_lines.append("")
            continue
        if not line.strip():
            # Preserve an active space the user just typed instead of erasing it
            result_lines.append(" ")
            continue

        has_leading = line[0] in (" ", "\t")
        has_trailing = line[-1] in (" ", "\t")
        formatted = smart_persian_spacing(line)
        if has_leading and formatted and not formatted.startswith(" "):
            formatted = " " + formatted
        if has_trailing and formatted and not formatted.endswith(" "):
            formatted = formatted + " "
        result_lines.append(formatted)

    return "\n".join(result_lines)


# ---------------------------------------------------------------------------
# Cursor, Selection & UTF-16 Offset Engine
# ---------------------------------------------------------------------------

def _py_to_utf16_index(text: str, py_index: int) -> int:
    """Convert Python Unicode code-point index into Qt UTF-16 code-unit offset."""
    if py_index <= 0 or not text:
        return 0
    clamped = min(len(text), py_index)
    return len(text[:clamped].encode("utf-16-le")) // 2


def _utf16_to_py_index(text: str, utf16_index: int) -> int:
    """Convert Qt UTF-16 code-unit offset into Python Unicode code-point index."""
    if utf16_index <= 0 or not text:
        return 0
    units = 0
    for idx, ch in enumerate(text):
        char_units = 2 if ord(ch) > 0xFFFF else 1
        if units + char_units > utf16_index:
            return idx
        units += char_units
        if units == utf16_index:
            return idx + 1
    return len(text)


def _compute_structured_cursor_pos(
    old_val: str,
    new_val: str,
    old_cursor: int,
    separators: tuple[str, ...] = ("-", " "),
    *,
    input_type: str | None = None,
) -> int:
    """Calculate the cursor position in new_val by tracking semantic surviving characters."""
    clamped_old = max(0, min(len(old_val), old_cursor))
    if clamped_old <= 0 or not new_val:
        return 0

    prefix_slice = old_val[:clamped_old]
    new_non_sep = [c for c in new_val if c not in separators]
    new_is_sheba = input_type == "sheba" or (
        new_val.upper().startswith("IR") and any(c.isdigit() for c in new_val[2:].translate(_TO_ENGLISH))
    )

    if new_is_sheba or input_type == "sheba":
        # Count semantic digits and user-typed 'I'/'IR' prefix before cursor
        norm_full = "".join(
            c for c in old_val.translate(_TO_ENGLISH).upper()
            if c.isdigit() or ("A" <= c <= "Z")
        )
        prefix_clean = "".join(
            c for c in prefix_slice.translate(_TO_ENGLISH).upper()
            if c.isdigit() or ("A" <= c <= "Z")
        )
        # Count digits + up to 2 valid IR prefix chars actually before cursor
        content_count = 0
        ir_idx = 0
        for ch in prefix_clean:
            if ch.isdigit():
                content_count += 1
            elif ir_idx == 0 and ch == "I":
                content_count += 1
                ir_idx = 1
            elif ir_idx == 1 and ch == "R" and norm_full.startswith("IR"):
                content_count += 1
                ir_idx = 2

        # Adjust if _format_sheba auto-inserted "IR" or missing "R" before digits
        if new_val.upper().startswith("IR"):
            digits_before = sum(1 for c in prefix_clean if c.isdigit())
            if not norm_full.startswith("IR"):
                if norm_full.startswith("I") and digits_before > 0:
                    content_count += 1
                elif not norm_full.startswith("I") and digits_before > 0:
                    content_count += 2
    elif all(c.translate(_TO_ENGLISH).isdigit() for c in new_non_sep):
        # Count only valid numeric digits before cursor so stripped invalid characters don't shift cursor
        content_count = sum(1 for c in prefix_slice.translate(_TO_ENGLISH) if c.isdigit())
    else:
        content_count = sum(1 for c in prefix_slice if c not in separators)

    if content_count <= 0:
        return 0

    cur_count = 0
    new_cursor = len(new_val)
    for idx, ch in enumerate(new_val):
        if ch not in separators:
            cur_count += 1
            if cur_count == content_count:
                new_cursor = idx + 1
                if new_cursor < len(new_val) and new_val[new_cursor] in separators:
                    new_cursor += 1
                break

    return max(0, min(len(new_val), new_cursor))


def _compute_text_cursor_pos(old_val: str, new_val: str, old_cursor: int) -> int:
    """Calculate cursor position across general text transforms using SequenceMatcher opcodes."""
    clamped = max(0, min(len(old_val), old_cursor))
    if old_val == new_val:
        return clamped
    if not new_val:
        return 0
    if clamped == 0:
        return 0

    matcher = SequenceMatcher(None, old_val, new_val, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if clamped < i1:
            return j1
        if i1 <= clamped <= i2:
            if tag == "equal":
                return j1 + (clamped - i1)
            if tag == "delete":
                return j1
            # replace or insert
            if clamped == i1:
                return j1
            if clamped == i2:
                return j2
            old_span = i2 - i1
            new_span = j2 - j1
            if old_span == new_span:
                return j1 + (clamped - i1)
            return max(j1, min(j2, j1 + (clamped - i1)))

    return len(new_val)


def _compute_minimal_diff(old_val: str, new_val: str) -> tuple[int, int, int]:
    """Return (prefix_len, old_end, new_end) for minimal in-place text replacement."""
    prefix_len = 0
    min_len = min(len(old_val), len(new_val))
    while prefix_len < min_len and old_val[prefix_len] == new_val[prefix_len]:
        prefix_len += 1

    old_end = len(old_val)
    new_end = len(new_val)
    while old_end > prefix_len and new_end > prefix_len and old_val[old_end - 1] == new_val[new_end - 1]:
        old_end -= 1
        new_end -= 1

    return prefix_len, old_end, new_end


# ---------------------------------------------------------------------------
# Pipeline Construction & Validation
# ---------------------------------------------------------------------------

def _validate_bind_config(
    input_type: str,
    digit_style: str | None,
    smart_spacing: bool,
    snippets: Mapping[str, str] | None,
    enable_shortcuts: bool,
) -> dict[str, str] | None:
    """Validate all configuration arguments before touching any widget."""
    if input_type not in _FORMATTERS:
        raise ValueError(
            f"Unknown input_type '{input_type}'. Supported types: {list(_FORMATTERS.keys())}"
        )
    if digit_style not in _VALID_DIGIT_STYLES:
        raise ValueError(
            f"Unknown digit_style '{digit_style}'. Supported styles: None, 'persian', 'english', 'native', 'none'."
        )
    if not isinstance(smart_spacing, bool):
        raise TypeError("smart_spacing must be a bool.")
    if not isinstance(enable_shortcuts, bool):
        raise TypeError("enable_shortcuts must be a bool.")

    validated_snippets: dict[str, str] | None = None
    if snippets is not None:
        if not isinstance(snippets, Mapping):
            raise TypeError("snippets must be a dict mapping trigger strings to replacement strings.")
        validated_snippets = {}
        for trigger, replacement in snippets.items():
            if not isinstance(trigger, str) or not isinstance(replacement, str):
                raise TypeError("All snippet keys and values must be strings.")
            if trigger:
                validated_snippets[trigger] = replacement
    return validated_snippets


def _build_pipeline_formatter(
    input_type: str,
    *,
    digit_style: Literal["persian", "english", "native", "none"] | None = None,
    smart_spacing: bool = False,
    snippets: dict[str, str] | None = None,
) -> Callable[[str, int], tuple[str, int]]:
    """Build a composite formatting and cursor-tracking pipeline."""
    base_formatter = _FORMATTERS[input_type]
    is_structured = input_type in _STRUCTURED_TYPES

    def pipeline(old_text: str, cursor_pos: int) -> tuple[str, int]:
        current = old_text

        # 1. Snippet expansions if configured
        if snippets:
            current = expand_snippets(current, snippets)

        # 2. Base formatter (character normalization or structural separators)
        current = base_formatter(current)

        # 3. Optional smart Persian spacing (live-typing safe)
        if smart_spacing and input_type == "text":
            current = _apply_live_smart_spacing(current)

        # 4. Opt-in digit normalization
        if digit_style and digit_style != "none":
            if digit_style == "persian":
                current = english_to_persian(current)
            elif digit_style == "english":
                current = persian_to_english(current)
            elif digit_style == "native":
                current = normalize_digits(current, to="persian")

        # 5. Cursor preservation
        if is_structured:
            new_cursor = _compute_structured_cursor_pos(
                old_text, current, cursor_pos, input_type=input_type
            )
        else:
            new_cursor = _compute_text_cursor_pos(old_text, current, cursor_pos)

        return current, new_cursor

    return pipeline


# ---------------------------------------------------------------------------
# Framework-Specific Adapters (Tkinter & Qt)
# ---------------------------------------------------------------------------

def _tk_safe_bind(widget: Any, sequence: str, func: Callable[..., Any]) -> str:
    """Bind using add='+' when supported so existing application callbacks stay intact."""
    try:
        return widget.bind(sequence, func, add="+")
    except TypeError:
        return widget.bind(sequence, func)


def _should_ignore_tk_event(event: Any) -> bool:
    """Return True if a Tkinter key event is navigation, IME switch, or a non-mutating shortcut."""
    keysym = getattr(event, "keysym", "")
    if keysym in _TK_NON_EDIT_KEYSYMS or (isinstance(keysym, str) and keysym.startswith("XF86")):
        return True
    state = getattr(event, "state", 0)
    if isinstance(state, int):
        if state & _TK_ALT_MASK:
            return True
        if (state & _TK_CTRL_MASK) and keysym not in _TK_MOD_MUTATING_KEYSYMS:
            return True
    return False


def _replace_tk_entry_text(widget: Any, old_val: str, new_val: str, new_pos: int) -> None:
    """Update a Tkinter Entry widget, preferring minimal-diff edits on real Tk widgets."""
    supports_slice = getattr(widget, "tk", None) is not None or getattr(
        widget, "_parsikit_supports_slice_edit", False
    )
    if supports_slice:
        prefix, old_end, new_end = _compute_minimal_diff(old_val, new_val)
        if old_end > prefix:
            widget.delete(prefix, old_end)
        if new_end > prefix:
            widget.insert(prefix, new_val[prefix:new_end])
    else:
        widget.delete(0, "end")
        widget.insert(0, new_val)
    widget.icursor(new_pos)


def _bind_tkinter_entry(
    widget: Any,
    pipeline: Callable[[str, int], tuple[str, int]],
    enable_shortcuts: bool = False,
) -> None:
    unbind_persian_input(widget)
    state: dict[str, Any] = {"active": True}

    def on_key_release(event: Any) -> None:
        if not state["active"] or _should_ignore_tk_event(event):
            return
        try:
            cursor_pos = widget.index("insert")
            old_val = widget.get()
        except _get_tk_lifecycle_errors():
            return

        new_val, new_pos = pipeline(old_val, cursor_pos)
        if old_val != new_val:
            try:
                _replace_tk_entry_text(widget, old_val, new_val, new_pos)
            except _get_tk_lifecycle_errors():
                return

    handler_id = _tk_safe_bind(widget, "<KeyRelease>", on_key_release)
    widget._parsikit_tkinter_handler = (handler_id, on_key_release)
    widget._parsikit_tk_state = state

    if enable_shortcuts:
        def on_shift_space(event: Any) -> str | None:
            if not state["active"]:
                return None
            try:
                if hasattr(widget, "selection_present") and widget.selection_present():
                    widget.delete("sel.first", "sel.last")
                widget.insert("insert", "\u200C")
            except _get_tk_lifecycle_errors():
                return None
            return "break"

        shortcut_id = _tk_safe_bind(widget, "<Shift-space>", on_shift_space)
        widget._parsikit_shortcut_id = shortcut_id


def _bind_tkinter_text(
    widget: Any,
    pipeline: Callable[[str, int], tuple[str, int]],
    enable_shortcuts: bool = False,
) -> None:
    """Bind ParsiKit formatting to a multiline tk.Text-compatible widget."""
    unbind_persian_input(widget)
    state: dict[str, Any] = {"active": True}

    def on_key_release(event: Any) -> None:
        if not state["active"] or _should_ignore_tk_event(event):
            return
        try:
            old_val = widget.get("1.0", "end-1c")
            cursor_pos = len(widget.get("1.0", "insert"))
        except _get_tk_lifecycle_errors():
            return

        new_val, new_pos = pipeline(old_val, cursor_pos)
        if old_val != new_val:
            try:
                prefix, old_end, new_end = _compute_minimal_diff(old_val, new_val)
                if old_end > prefix:
                    widget.delete(f"1.0+{prefix}c", f"1.0+{old_end}c")
                if new_end > prefix:
                    widget.insert(f"1.0+{prefix}c", new_val[prefix:new_end])
                widget.mark_set("insert", f"1.0+{new_pos}c")
            except _get_tk_lifecycle_errors():
                return

    handler_id = _tk_safe_bind(widget, "<KeyRelease>", on_key_release)
    widget._parsikit_tkinter_handler = (handler_id, on_key_release)
    widget._parsikit_tk_state = state

    if enable_shortcuts:
        def on_shift_space(event: Any) -> str | None:
            if not state["active"]:
                return None
            try:
                if hasattr(widget, "tag_ranges") and widget.tag_ranges("sel"):
                    widget.delete("sel.first", "sel.last")
                widget.insert("insert", "\u200C")
            except _get_tk_lifecycle_errors():
                return None
            return "break"

        shortcut_id = _tk_safe_bind(widget, "<Shift-space>", on_shift_space)
        widget._parsikit_shortcut_id = shortcut_id


def _bind_qt_line_edit(
    widget: Any,
    pipeline: Callable[[str, int], tuple[str, int]],
) -> None:
    unbind_persian_input(widget)
    state = {"active": True, "updating": False}

    def on_text_edited(text: str) -> None:
        if not state["active"] or state["updating"]:
            return
        state["updating"] = True
        try:
            widget.textEdited.disconnect(on_text_edited)
        except (TypeError, RuntimeError):
            pass

        try:
            utf16_old = widget.cursorPosition()
            py_old = _utf16_to_py_index(text, utf16_old)
            new_val, py_new = pipeline(text, py_old)
            if new_val != text:
                if hasattr(widget, "setSelection") and hasattr(widget, "insert"):
                    prefix, old_end, new_end = _compute_minimal_diff(text, new_val)
                    utf16_start = _py_to_utf16_index(text, prefix)
                    utf16_del_len = _py_to_utf16_index(text, old_end) - utf16_start
                    if utf16_del_len > 0:
                        widget.setSelection(utf16_start, utf16_del_len)
                    else:
                        widget.setCursorPosition(utf16_start)
                    widget.insert(new_val[prefix:new_end])
                else:
                    widget.setText(new_val)
                widget.setCursorPosition(_py_to_utf16_index(new_val, py_new))
        except (TypeError, RuntimeError):
            # Deleted underlying Qt C++ wrapper
            state["active"] = False
        finally:
            state["updating"] = False
            if state["active"]:
                try:
                    widget.textEdited.connect(on_text_edited)
                except (TypeError, RuntimeError):
                    pass

    widget.textEdited.connect(on_text_edited)
    widget._parsikit_qt_handler = on_text_edited
    widget._parsikit_qt_state = state


def _bind_qt_text_edit(
    widget: Any,
    pipeline: Callable[[str, int], tuple[str, int]],
) -> None:
    """Bind ParsiKit formatting to QTextEdit / QPlainTextEdit-compatible widgets."""
    unbind_persian_input(widget)
    state = {"active": True, "updating": False}

    def on_text_changed() -> None:
        if not state["active"] or state["updating"]:
            return
        state["updating"] = True
        try:
            text = widget.toPlainText()
            tc = widget.textCursor()
            utf16_old = tc.position()
            py_old = _utf16_to_py_index(text, utf16_old)
            new_val, py_new = pipeline(text, py_old)
            if new_val != text:
                if hasattr(tc, "setPosition") and hasattr(tc, "insertText"):
                    prefix, old_end, new_end = _compute_minimal_diff(text, new_val)
                    utf16_start = _py_to_utf16_index(text, prefix)
                    utf16_old_end = _py_to_utf16_index(text, old_end)
                    if hasattr(tc, "beginEditBlock"):
                        tc.beginEditBlock()
                    tc.setPosition(utf16_start)
                    # QTextCursor.KeepAnchor == 1 in PyQt/PySide; keep compatible with mocks
                    if old_end > prefix:
                        try:
                            move_mode = getattr(getattr(tc, "MoveMode", None), "KeepAnchor", 1)
                            tc.setPosition(utf16_old_end, move_mode)
                        except TypeError:
                            tc.setPosition(utf16_old_end, 1)
                    tc.insertText(new_val[prefix:new_end])
                    if hasattr(tc, "endEditBlock"):
                        tc.endEditBlock()
                    tc.setPosition(_py_to_utf16_index(new_val, py_new))
                    widget.setTextCursor(tc)
                else:
                    widget.setPlainText(new_val)
                    tc.setPosition(_py_to_utf16_index(new_val, py_new))
                    widget.setTextCursor(tc)
        except (TypeError, RuntimeError):
            state["active"] = False
        finally:
            state["updating"] = False

    widget.textChanged.connect(on_text_changed)
    widget._parsikit_qt_text_handler = on_text_changed
    widget._parsikit_qt_state = state


def _attach_qt_zwnj_shortcut(widget: Any) -> None:
    """Attach optional Shift+Space ZWNJ shortcut to Qt widgets when Qt modules are present."""
    for mod_name in ("PySide6", "PyQt6", "PySide2", "PyQt5"):
        try:
            qt_gui = __import__(f"{mod_name}.QtGui", fromlist=["QKeySequence"])
            qshortcut_cls = getattr(qt_gui, "QShortcut", None)
            if qshortcut_cls is None:
                qt_widgets = __import__(f"{mod_name}.QtWidgets", fromlist=["QShortcut"])
                qshortcut_cls = getattr(qt_widgets, "QShortcut", None)
            qkeyseq_cls = getattr(qt_gui, "QKeySequence", None)
            if qshortcut_cls and qkeyseq_cls:
                shortcut = qshortcut_cls(qkeyseq_cls("Shift+Space"), widget)

                def _insert_zwnj() -> None:
                    try:
                        if hasattr(widget, "insert"):
                            widget.insert("\u200C")
                        elif hasattr(widget, "textCursor"):
                            tc = widget.textCursor()
                            tc.insertText("\u200C")
                            widget.setTextCursor(tc)
                    except (TypeError, RuntimeError):
                        pass

                shortcut.activated.connect(_insert_zwnj)
                widget._parsikit_qt_shortcut = (shortcut, _insert_zwnj)
                return
        except ImportError:
            continue


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def unbind_persian_input(widget: Any) -> None:
    """Safely disconnect and unbind all ParsiKit dynamic typing helpers from a widget."""
    if widget is None:
        return
    target_widget = _unwrap_widget(widget)

    # Mark Tkinter state inactive before attempting Tcl/mock unbind
    tk_state = getattr(target_widget, "_parsikit_tk_state", None)
    if isinstance(tk_state, dict):
        tk_state["active"] = False
        try:
            delattr(target_widget, "_parsikit_tk_state")
        except AttributeError:
            pass

    tk_errors = _get_tk_lifecycle_errors()

    if hasattr(target_widget, "_parsikit_tkinter_handler"):
        if hasattr(target_widget, "unbind"):
            try:
                handler_id = target_widget._parsikit_tkinter_handler[0]
                target_widget.unbind("<KeyRelease>", handler_id)
            except tk_errors:
                pass
        try:
            delattr(target_widget, "_parsikit_tkinter_handler")
        except AttributeError:
            pass

    if hasattr(target_widget, "_parsikit_shortcut_id"):
        if hasattr(target_widget, "unbind"):
            try:
                target_widget.unbind("<Shift-space>", target_widget._parsikit_shortcut_id)
            except tk_errors:
                pass
        try:
            delattr(target_widget, "_parsikit_shortcut_id")
        except AttributeError:
            pass

    # Qt cleanup
    qt_state = getattr(target_widget, "_parsikit_qt_state", None)
    if isinstance(qt_state, dict):
        qt_state["active"] = False
        try:
            delattr(target_widget, "_parsikit_qt_state")
        except AttributeError:
            pass

    if hasattr(target_widget, "_parsikit_qt_handler") and hasattr(target_widget, "textEdited"):
        try:
            target_widget.textEdited.disconnect(target_widget._parsikit_qt_handler)
        except (TypeError, RuntimeError, AttributeError):
            pass
        try:
            delattr(target_widget, "_parsikit_qt_handler")
        except AttributeError:
            pass

    if hasattr(target_widget, "_parsikit_qt_text_handler") and hasattr(target_widget, "textChanged"):
        try:
            target_widget.textChanged.disconnect(target_widget._parsikit_qt_text_handler)
        except (TypeError, RuntimeError, AttributeError):
            pass
        try:
            delattr(target_widget, "_parsikit_qt_text_handler")
        except AttributeError:
            pass

    if hasattr(target_widget, "_parsikit_qt_shortcut"):
        shortcut, slot = target_widget._parsikit_qt_shortcut
        try:
            shortcut.activated.disconnect(slot)
        except (TypeError, RuntimeError, AttributeError):
            pass
        try:
            if hasattr(shortcut, "setEnabled"):
                shortcut.setEnabled(False)
            if hasattr(shortcut, "setParent"):
                shortcut.setParent(None)
            if hasattr(shortcut, "deleteLater"):
                shortcut.deleteLater()
        except (TypeError, RuntimeError, AttributeError):
            pass
        try:
            delattr(target_widget, "_parsikit_qt_shortcut")
        except AttributeError:
            pass


def bind_persian_input(
    widget: Any,
    input_type: Literal["text", "national_code", "card_number", "postal_code", "sheba"] = "text",
    *,
    digit_style: Literal["persian", "english", "native", "none"] | None = None,
    smart_spacing: bool = False,
    snippets: dict[str, str] | None = None,
    enable_shortcuts: bool = False,
) -> None:
    """Binds reliable, cursor-preserving real-time typing assistance and formatting to a GUI widget.

    Supports:
    - Insertion and deletion with exact cursor preservation across separators and emojis.
    - Zero signal loops and safe exception-reconnection in Qt.
    - Opt-in digit normalization ('persian', 'english', 'native', 'none').
    - Optional smart Persian spacing and punctuation assistance while typing.
    - User-configured snippet expansion (e.g. {'//salam': 'سلام و درود'}).
    - Optional Shift+Space ZWNJ shortcut in Tkinter and Qt.

    :param widget: Tkinter Entry/Text, CustomTkinter CTkEntry/CTkTextbox, or PyQt/PySide QLineEdit/QTextEdit/QPlainTextEdit.
    :param input_type: Type of data to format ('text', 'national_code', 'card_number', 'postal_code', 'sheba').
    :param digit_style: Desired digit script output ('persian', 'english', 'native', 'none', or None).
    :param smart_spacing: When True, applies smart punctuation and ZWNJ spacing corrections.
    :param snippets: Dictionary mapping trigger strings to expansion phrases.
    :param enable_shortcuts: When True, enables typing shortcuts like Shift+Space for ZWNJ.
    """
    validated_snippets = _validate_bind_config(
        input_type, digit_style, smart_spacing, snippets, enable_shortcuts
    )

    pipeline = _build_pipeline_formatter(
        input_type,
        digit_style=digit_style,
        smart_spacing=smart_spacing,
        snippets=validated_snippets,
    )

    target_widget = _unwrap_widget(widget)

    if _is_tk_text_widget(target_widget):
        _bind_tkinter_text(target_widget, pipeline, enable_shortcuts=enable_shortcuts)
    elif _is_tk_entry_widget(target_widget):
        _bind_tkinter_entry(target_widget, pipeline, enable_shortcuts=enable_shortcuts)
    elif _is_qt_line_edit(target_widget):
        _bind_qt_line_edit(target_widget, pipeline)
        if enable_shortcuts:
            _attach_qt_zwnj_shortcut(target_widget)
    elif _is_qt_text_edit(target_widget):
        _bind_qt_text_edit(target_widget, pipeline)
        if enable_shortcuts:
            _attach_qt_zwnj_shortcut(target_widget)
    else:
        raise TypeError(
            "Unsupported widget. Must be a Tkinter Entry/Text, CustomTkinter CTkEntry/CTkTextbox, "
            "or PyQt/PySide QLineEdit/QTextEdit/QPlainTextEdit."
        )