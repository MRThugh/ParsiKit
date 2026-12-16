"""Integration tests for parsikit.gui across Tkinter, CustomTkinter, and Qt widgets."""

import os
import unittest
from types import SimpleNamespace
from typing import Any, Callable

from parsikit.gui import bind_persian_input, unbind_persian_input

try:
    import tkinter as _tk
    _HAS_TK = True
except ImportError:
    _tk = None  # type: ignore[assignment]
    _HAS_TK = False


def _can_create_tk_root() -> bool:
    if not _HAS_TK:
        return False
    if os.name != "nt" and not os.environ.get("DISPLAY"):
        return False
    try:
        root = _tk.Tk()
        root.withdraw()
        root.destroy()
        return True
    except _tk.TclError:
        return False


_HAS_REAL_TK = _can_create_tk_root()


def _probe_real_qt() -> tuple[Any, Any, Any, Any] | None:
    """Detect available PySide/PyQt toolkit safely in offscreen mode."""
    if os.name != "nt" and not os.environ.get("QT_QPA_PLATFORM"):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    for mod_name in ("PySide6", "PyQt6", "PySide2", "PyQt5"):
        try:
            qtw = __import__(f"{mod_name}.QtWidgets", fromlist=[
                "QApplication", "QLineEdit", "QPlainTextEdit", "QTextEdit",
            ])
            return (
                getattr(qtw, "QApplication"),
                getattr(qtw, "QLineEdit"),
                getattr(qtw, "QTextEdit"),
                getattr(qtw, "QPlainTextEdit"),
            )
        except ImportError:
            continue
    return None


_REAL_QT = _probe_real_qt()


class RealisticTkEntry:
    """High-fidelity Tkinter Entry double supporting add='+', selection, and slice edits."""

    _parsikit_supports_slice_edit = True

    def __init__(self, initial_text: str = "") -> None:
        self._text = initial_text
        self._cursor = len(initial_text)
        self._sel: tuple[int, int] | None = None
        self._bindings: dict[str, list[tuple[str, Callable[..., Any]]]] = {}
        self._next_id = 0
        self.destroyed = False

    def _ensure_alive(self) -> None:
        if self.destroyed:
            raise RuntimeError("invalid command name \".!entry\"")

    def get(self) -> str:
        self._ensure_alive()
        return self._text

    def index(self, mark: str) -> int:
        self._ensure_alive()
        if mark == "insert":
            return self._cursor
        if mark == "end":
            return len(self._text)
        if mark == "sel.first" and self._sel:
            return self._sel[0]
        if mark == "sel.last" and self._sel:
            return self._sel[1]
        return int(mark)

    def icursor(self, pos: int) -> None:
        self._ensure_alive()
        self._cursor = max(0, min(len(self._text), pos))

    def selection_range(self, start: int, end: int | str) -> None:
        self._ensure_alive()
        end_idx = len(self._text) if end == "end" else int(end)
        self._sel = (max(0, start), min(len(self._text), end_idx))

    def selection_present(self) -> bool:
        return self._sel is not None and self._sel[0] < self._sel[1]

    def delete(self, start: int | str, end: int | str) -> None:
        self._ensure_alive()
        s = self.index(start) if isinstance(start, str) else start
        e = self.index(end) if isinstance(end, str) else end
        self._text = self._text[:s] + self._text[e:]
        if self._cursor > e:
            self._cursor -= e - s
        elif self._cursor > s:
            self._cursor = s
        self._sel = None

    def insert(self, pos: int | str, chars: str) -> None:
        self._ensure_alive()
        idx = self.index(pos) if isinstance(pos, str) else pos
        self._text = self._text[:idx] + chars + self._text[idx:]
        self._cursor = idx + len(chars)
        self._sel = None

    def bind(self, seq: str, func: Callable[..., Any], add: str | None = None) -> str:
        self._ensure_alive()
        self._next_id += 1
        fid = f"tkcb_{self._next_id}"
        if add == "+" and seq in self._bindings:
            self._bindings[seq].append((fid, func))
        else:
            self._bindings[seq] = [(fid, func)]
        return fid

    def unbind(self, seq: str, funcid: str | None = None) -> None:
        self._ensure_alive()
        if seq not in self._bindings:
            return
        if funcid is None:
            del self._bindings[seq]
        else:
            self._bindings[seq] = [(fid, fn) for fid, fn in self._bindings[seq] if fid != funcid]

    def emit_key(self, keysym: str, state: int = 0) -> None:
        ev = SimpleNamespace(keysym=keysym, state=state)
        for _fid, fn in list(self._bindings.get("<KeyRelease>", [])):
            fn(ev)

    def emit_shift_space(self) -> None:
        ev = SimpleNamespace(keysym="space", state=1)
        for _fid, fn in list(self._bindings.get("<Shift-space>", [])):
            res = fn(ev)
            if res == "break":
                break

    def type_char(self, ch: str, keysym: str = "a") -> None:
        if self.selection_present():
            self.delete("sel.first", "sel.last")
        self.insert("insert", ch)
        self.emit_key(keysym)

    def backspace(self) -> None:
        if self.selection_present():
            self.delete("sel.first", "sel.last")
        elif self._cursor > 0:
            self.delete(self._cursor - 1, self._cursor)
        self.emit_key("BackSpace")

    def paste(self, text: str) -> None:
        if self.selection_present():
            self.delete("sel.first", "sel.last")
        self.insert("insert", text)
        self.emit_key("v", state=0x0004)


class RealisticTkText:
    """High-fidelity multiline Tkinter Text double supporting line.col / +Nc indexing."""

    def __init__(self, initial_text: str = "") -> None:
        self._text = initial_text
        self._cursor = len(initial_text)
        self._sel: tuple[int, int] | None = None
        self._bindings: dict[str, list[tuple[str, Callable[..., Any]]]] = {}
        self._next_id = 0

    def _resolve_index(self, idx: str) -> int:
        if idx == "1.0":
            return 0
        if idx == "end":
            return len(self._text)
        if idx == "end-1c":
            return len(self._text)
        if idx == "insert":
            return self._cursor
        if idx == "sel.first" and self._sel:
            return self._sel[0]
        if idx == "sel.last" and self._sel:
            return self._sel[1]
        if idx.startswith("1.0+") and idx.endswith("c"):
            return max(0, min(len(self._text), int(idx[4:-1])))
        return 0

    def get(self, start: str, end: str) -> str:
        s = self._resolve_index(start)
        e = self._resolve_index(end)
        return self._text[s:e]

    def delete(self, start: str, end: str) -> None:
        s = self._resolve_index(start)
        e = self._resolve_index(end)
        self._text = self._text[:s] + self._text[e:]
        self._cursor = s
        self._sel = None

    def insert(self, pos: str, chars: str) -> None:
        idx = self._resolve_index(pos)
        self._text = self._text[:idx] + chars + self._text[idx:]
        self._cursor = idx + len(chars)

    def mark_set(self, mark: str, pos: str) -> None:
        if mark == "insert":
            self._cursor = self._resolve_index(pos)

    def tag_ranges(self, tag: str) -> tuple[str, ...]:
        if tag == "sel" and self._sel and self._sel[0] < self._sel[1]:
            return (f"1.0+{self._sel[0]}c", f"1.0+{self._sel[1]}c")
        return ()

    def bind(self, seq: str, func: Callable[..., Any], add: str | None = None) -> str:
        self._next_id += 1
        fid = f"txtcb_{self._next_id}"
        if add == "+" and seq in self._bindings:
            self._bindings[seq].append((fid, func))
        else:
            self._bindings[seq] = [(fid, func)]
        return fid

    def unbind(self, seq: str, funcid: str | None = None) -> None:
        if seq in self._bindings:
            if funcid is None:
                del self._bindings[seq]
            else:
                self._bindings[seq] = [(fid, fn) for fid, fn in self._bindings[seq] if fid != funcid]

    def emit_key(self, keysym: str = "a", state: int = 0) -> None:
        ev = SimpleNamespace(keysym=keysym, state=state)
        for _fid, fn in list(self._bindings.get("<KeyRelease>", [])):
            fn(ev)


class RealisticQSignal:
    def __init__(self, alive_fn: Callable[[], bool]) -> None:
        self._slots: list[Callable[..., Any]] = []
        self._alive_fn = alive_fn

    def connect(self, slot: Callable[..., Any]) -> None:
        if not self._alive_fn():
            raise RuntimeError("Internal C++ object already deleted")
        if slot not in self._slots:
            self._slots.append(slot)

    def disconnect(self, slot: Callable[..., Any]) -> None:
        if not self._alive_fn():
            raise RuntimeError("Internal C++ object already deleted")
        if slot in self._slots:
            self._slots.remove(slot)

    def emit(self, *args: Any) -> None:
        for slot in list(self._slots):
            slot(*args)


class RealisticQLineEdit:
    """High-fidelity QLineEdit double modeling UTF-16 indexing, undo stack, and selection replacement."""

    def __init__(self, text: str = "") -> None:
        self._text = text
        self._cursor_u16 = len(text.encode("utf-16-le")) // 2
        self._sel: tuple[int, int] | None = None
        self._undo_stack: list[str] = []
        self.alive = True
        self.textEdited = RealisticQSignal(lambda: self.alive)

    def _u16_to_py(self, u16: int) -> int:
        from parsikit.gui import _utf16_to_py_index
        return _utf16_to_py_index(self._text, u16)

    def cursorPosition(self) -> int:
        return self._cursor_u16

    def setCursorPosition(self, pos: int) -> None:
        self._cursor_u16 = max(0, min(len(self._text.encode("utf-16-le")) // 2, pos))

    def setSelection(self, start: int, length: int) -> None:
        self._sel = (start, start + length)

    def insert(self, new_text: str) -> None:
        self._undo_stack.append(self._text)
        if self._sel is not None:
            s_py = self._u16_to_py(self._sel[0])
            e_py = self._u16_to_py(self._sel[1])
            self._text = self._text[:s_py] + new_text + self._text[e_py:]
            self._cursor_u16 = len((self._text[:s_py] + new_text).encode("utf-16-le")) // 2
            self._sel = None
        else:
            pos_py = self._u16_to_py(self._cursor_u16)
            self._text = self._text[:pos_py] + new_text + self._text[pos_py:]
            self._cursor_u16 = len((self._text[:pos_py] + new_text).encode("utf-16-le")) // 2

    def setText(self, text: str) -> None:
        # Qt's setText clears the undo stack
        self._undo_stack.clear()
        self._text = text
        self._sel = None

    def isUndoAvailable(self) -> bool:
        return len(self._undo_stack) > 0

    def undo(self) -> None:
        if self._undo_stack:
            self._text = self._undo_stack.pop()
            self._cursor_u16 = len(self._text.encode("utf-16-le")) // 2

    def simulate_user_edit(self, new_text: str, utf16_cursor: int) -> None:
        self._undo_stack.append(self._text)
        self._text = new_text
        self._cursor_u16 = utf16_cursor
        self.textEdited.emit(new_text)


class _RealisticQTextCursor:
    def __init__(self, doc: "RealisticQTextEdit", pos_u16: int) -> None:
        self._doc = doc
        self._pos = pos_u16
        self._anchor = pos_u16

    def position(self) -> int:
        return self._pos

    def beginEditBlock(self) -> None:
        pass

    def endEditBlock(self) -> None:
        pass

    def setPosition(self, pos: int, mode: int = 0) -> None:
        self._pos = pos
        if mode == 0:
            self._anchor = pos

    def insertText(self, chars: str) -> None:
        from parsikit.gui import _utf16_to_py_index

        s = _utf16_to_py_index(self._doc._text, min(self._anchor, self._pos))
        e = _utf16_to_py_index(self._doc._text, max(self._anchor, self._pos))
        self._doc._text = self._doc._text[:s] + chars + self._doc._text[e:]
        new_u16 = len((self._doc._text[:s] + chars).encode("utf-16-le")) // 2
        self._pos = new_u16
        self._anchor = new_u16
        self._doc.textChanged.emit()


class RealisticQTextEdit:
    """High-fidelity QTextEdit/QPlainTextEdit double supporting textChanged and textCursor."""

    def __init__(self, text: str = "") -> None:
        self._text = text
        self._cursor_u16 = len(text.encode("utf-16-le")) // 2
        self.alive = True
        self.textChanged = RealisticQSignal(lambda: self.alive)

    def toPlainText(self) -> str:
        return self._text

    def setPlainText(self, text: str) -> None:
        self._text = text
        self.textChanged.emit()

    def textCursor(self) -> _RealisticQTextCursor:
        return _RealisticQTextCursor(self, self._cursor_u16)

    def setTextCursor(self, tc: _RealisticQTextCursor) -> None:
        self._cursor_u16 = tc.position()

    def simulate_typing(self, new_text: str, utf16_cursor: int) -> None:
        self._text = new_text
        self._cursor_u16 = utf16_cursor
        self.textChanged.emit()


class TestGuiIntegration(unittest.TestCase):
    def test_tkinter_entry_sequential_typing_with_user_callback_and_selection(self):
        entry = RealisticTkEntry()
        user_events: list[str] = []
        entry.bind("<KeyRelease>", lambda ev: user_events.append(ev.keysym))

        bind_persian_input(entry, input_type="card_number")
        for ch in "60379911":
            entry.type_char(ch, keysym=ch)

        self.assertEqual(entry.get(), "6037-9911")
        self.assertEqual(entry.index("insert"), 9)
        self.assertEqual(len(user_events), 8)

        # Ctrl+A selects all without destroying selection
        entry.selection_range(0, "end")
        entry.emit_key("a", state=0x0004)
        self.assertTrue(entry.selection_present())

        # Unbind removes only ParsiKit binding, user callback keeps firing
        entry._sel = None
        entry._cursor = len(entry.get())
        unbind_persian_input(entry)
        entry.type_char("2", keysym="2")
        self.assertEqual(len(user_events), 10)
        self.assertEqual(entry.get(), "6037-99112")

    def test_customtkinter_entry_wrapper_and_shift_space_selection_replacement(self):
        inner = RealisticTkEntry("سلامدنیا")
        wrapper = SimpleNamespace(_entry=inner)

        bind_persian_input(wrapper, input_type="text", enable_shortcuts=True)
        # Select middle character 'م' or insert ZWNJ replacing selection
        inner.selection_range(4, 4)  # cursor between سلام and دنیا
        inner._cursor = 4
        inner.emit_shift_space()
        self.assertEqual(inner.get(), "سلام\u200Cدنیا")

        # Selection replacement via Shift+Space
        inner.selection_range(4, 5)
        inner.emit_shift_space()
        self.assertEqual(inner.get(), "سلام\u200Cدنیا")

        unbind_persian_input(wrapper)
        self.assertFalse(hasattr(inner, "_parsikit_tkinter_handler"))

    def test_tkinter_multiline_text_widget_binding_and_editing(self):
        txt = RealisticTkText()
        bind_persian_input(txt, input_type="text", smart_spacing=True, snippets={"//hi": "سلام"})

        txt._text = "خط اول: //hi\nکتاب ها "
        txt._cursor = len(txt._text)
        txt.emit_key("space")

        self.assertEqual(txt.get("1.0", "end-1c"), "خط اول: سلام\nکتاب\u200Cها ")
        self.assertEqual(txt._cursor, len(txt.get("1.0", "end-1c")))
        unbind_persian_input(txt)

    def test_qt_line_edit_minimal_diff_preserves_undo_and_emoji_offsets(self):
        q = RealisticQLineEdit("😀")
        bind_persian_input(q, input_type="text", digit_style="persian")

        q.simulate_user_edit("😀 123", utf16_cursor=6)
        self.assertEqual(q._text, "😀 ۱۲۳")
        self.assertEqual(q.cursorPosition(), 6)
        self.assertTrue(q.isUndoAvailable())

        # Deleted C++ object must fail safely during signal emission and unbind
        q.alive = False
        q.textEdited.emit("😀 1234")
        unbind_persian_input(q)

    def test_qt_text_edit_multiline_reentrancy_safe(self):
        qte = RealisticQTextEdit("")
        bind_persian_input(qte, input_type="text", smart_spacing=True)

        qte.simulate_typing("ي سلام\nمی رود ", utf16_cursor=14)
        self.assertEqual(qte.toPlainText(), "ی سلام\nمی\u200Cرود ")
        self.assertEqual(qte.textCursor().position(), 14)
        unbind_persian_input(qte)

    @unittest.skipUnless(_HAS_REAL_TK, "Real Tkinter display environment is not available in this container")
    def test_real_tkinter_entry_and_text_widgets(self):
        root = _tk.Tk()
        try:
            entry = _tk.Entry(root)
            text = _tk.Text(root)
            bind_persian_input(entry, input_type="national_code")
            # Repeated bind must re-bind cleanly without duplicating callbacks
            bind_persian_input(entry, input_type="national_code")
            bind_persian_input(text, input_type="text", smart_spacing=True, digit_style="persian", enable_shortcuts=True)

            # Programmatic vs KeyRelease edit
            entry.insert(0, "7730123452")
            entry.icursor(10)
            entry.event_generate("<KeyRelease>", keysym="2")
            self.assertEqual(entry.get(), "773-012345-2")
            self.assertEqual(entry.index("insert"), 12)

            # Middle deletion / backspace re-formats without losing cursor tracking
            entry.delete(4, 5)
            entry.icursor(4)
            entry.event_generate("<KeyRelease>", keysym="BackSpace")
            self.assertEqual(entry.get(), "773-123452")

            # Empty input & unbind + double-unbind safety
            entry.delete(0, "end")
            entry.event_generate("<KeyRelease>", keysym="BackSpace")
            self.assertEqual(entry.get(), "")
            unbind_persian_input(entry)
            unbind_persian_input(entry)

            text.insert("1.0", "می رود 123 ")
            text.event_generate("<KeyRelease>", keysym="space")
            self.assertEqual(text.get("1.0", "end-1c"), "می\u200Cرود ۱۲۳ ")
            unbind_persian_input(text)
            unbind_persian_input(text)
        finally:
            root.destroy()

    def test_customtkinter_textbox_unwrap_and_unbind(self):
        inner_txt = RealisticTkText()
        ctk_textbox = SimpleNamespace(_textbox=inner_txt)
        bind_persian_input(ctk_textbox, input_type="text", smart_spacing=True)
        inner_txt._text = "کتاب ها "
        inner_txt._cursor = len(inner_txt._text)
        inner_txt.emit_key("space")
        self.assertEqual(inner_txt.get("1.0", "end-1c"), "کتاب\u200Cها ")
        unbind_persian_input(ctk_textbox)
        unbind_persian_input(ctk_textbox)
        self.assertFalse(hasattr(inner_txt, "_parsikit_tkinter_handler"))

    def test_simulated_editing_backspace_paste_undo_and_combining_chars(self):
        # Backspace, paste (Ctrl+V), empty input, repeated bind/unbind on Tk Entry
        entry = RealisticTkEntry("")
        bind_persian_input(entry, input_type="card_number")
        bind_persian_input(entry, input_type="card_number")
        entry.paste("۶۰۳۷٩٩١١٢٢٣٣۴۴۵۵")
        self.assertEqual(entry.get(), "6037-9911-2233-4455")
        entry.icursor(4)
        entry.backspace()
        self.assertEqual(entry.get(), "6039-9112-2334-455")
        self.assertEqual(entry.index("insert"), 3)
        entry.selection_range(0, "end")
        entry.backspace()
        self.assertEqual(entry.get(), "")
        unbind_persian_input(entry)
        unbind_persian_input(entry)

        # Qt undo/redo stack + combining character normalization (ۀ -> هٔ) + empty input
        q = RealisticQLineEdit("")
        bind_persian_input(q, input_type="text", digit_style="persian", smart_spacing=True)
        raw_input = "نامۀ کتاب ها 12 "
        q.simulate_user_edit(raw_input, utf16_cursor=len(raw_input))
        self.assertEqual(q._text, "نامهٔ کتاب\u200Cها ۱۲ ")
        self.assertTrue(q.isUndoAvailable())
        q.undo()
        self.assertEqual(q._text, raw_input)
        q.simulate_user_edit("", utf16_cursor=0)
        self.assertEqual(q._text, "")
        unbind_persian_input(q)
        unbind_persian_input(q)

    @unittest.skipUnless(_REAL_QT is not None, "PySide6/PyQt6/PySide2/PyQt5 is not installed in this environment")
    def test_real_qt_offscreen_widgets(self):
        assert _REAL_QT is not None
        QApplication, QLineEdit, QTextEdit, QPlainTextEdit = _REAL_QT
        app = QApplication.instance() or QApplication([])

        line = QLineEdit()
        bind_persian_input(line, input_type="card_number", enable_shortcuts=True)
        bind_persian_input(line, input_type="card_number", enable_shortcuts=True)
        # Programmatic setText should NOT trigger textEdited; user-edit signal triggers formatting
        line.setText("60379911")
        line.setCursorPosition(8)
        line.textEdited.emit("60379911")
        self.assertEqual(line.text(), "6037-9911")
        self.assertEqual(line.cursorPosition(), 9)
        # Undo step remains available after minimal diff edit
        self.assertTrue(line.isUndoAvailable())
        line.undo()
        line.setText("")
        line.textEdited.emit("")
        self.assertEqual(line.text(), "")
        unbind_persian_input(line)
        unbind_persian_input(line)

        te = QTextEdit()
        bind_persian_input(te, input_type="text", smart_spacing=True, digit_style="persian", enable_shortcuts=True)
        te.setPlainText("😀 نامۀ کتاب ها 12 ")
        self.assertEqual(te.toPlainText(), "😀 نامهٔ کتاب\u200Cها ۱۲ ")
        te.undo()
        unbind_persian_input(te)
        unbind_persian_input(te)

        pte = QPlainTextEdit()
        bind_persian_input(pte, input_type="text", digit_style="persian", enable_shortcuts=True)
        pte.setPlainText("کد 123\nخط دوم 45")
        self.assertEqual(pte.toPlainText(), "کد ۱۲۳\nخط دوم ۴۵")
        unbind_persian_input(pte)
        pte.deleteLater()
        app.processEvents()


if __name__ == "__main__":
    unittest.main()
