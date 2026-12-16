"""Regression tests for all confirmed GUI and masking defects fixed in ParsiKit 3.3.4."""

import unittest

from parsikit.gui import (
    _compute_structured_cursor_pos,
    _compute_text_cursor_pos,
    _format_sheba,
    bind_persian_input,
    unbind_persian_input,
)
from parsikit.text import mask_card, mask_email, mask_mobile, mask_national_code
from tests.integration.test_gui_integration import (
    RealisticQLineEdit,
    RealisticTkEntry,
)


class TestGuiMaskingRegressions334(unittest.TestCase):
    def test_gui_001_existing_tkinter_callbacks_preserved_and_destroyed_unbind_safe(self):
        entry = RealisticTkEntry("123")
        called: list[str] = []
        entry.bind("<KeyRelease>", lambda e: called.append(e.keysym))

        bind_persian_input(entry, input_type="text", digit_style="persian")
        entry.emit_key("3")
        self.assertEqual(called, ["3"])
        self.assertEqual(entry.get(), "۱۲۳")

        unbind_persian_input(entry)
        entry.emit_key("4")
        self.assertEqual(called, ["3", "4"])

        # Destroyed widget unbind must not raise
        entry.destroyed = True
        unbind_persian_input(entry)

    def test_gui_002_ctrl_shortcuts_and_tab_do_not_wipe_selection(self):
        entry = RealisticTkEntry("123")
        bind_persian_input(entry, input_type="text", digit_style="persian")
        entry.selection_range(0, 3)

        for key, state in (("a", 0x0004), ("c", 0x0004), ("z", 0x0004), ("Tab", 0), ("Return", 0), ("Escape", 0)):
            entry.emit_key(key, state=state)
            self.assertTrue(entry.selection_present(), f"Selection cleared on key={key!r}")

    def test_gui_003_smart_spacing_does_not_delete_trailing_space_while_typing(self):
        entry = RealisticTkEntry("می ")
        bind_persian_input(entry, input_type="text", smart_spacing=True)
        entry.emit_key("space")
        self.assertEqual(entry.get(), "می ")

    def test_gui_004_format_sheba_preserves_partial_i_and_ir_typing(self):
        self.assertEqual(_format_sheba("i"), "I")
        self.assertEqual(_format_sheba("I"), "I")
        self.assertEqual(_format_sheba("ir"), "IR")
        self.assertEqual(_format_sheba("I1"), "IR1")

    def test_gui_005_structured_cursor_handles_junk_and_sheba_ir_prefix(self):
        self.assertEqual(_compute_structured_cursor_pos("6037-a991", "6037-991", 6), 5)
        self.assertEqual(_compute_structured_cursor_pos("0", "IR0", 1, input_type="sheba"), 3)

    def test_gui_006_text_cursor_stable_across_dual_edits(self):
        old_val = "ي سلام //salam"
        new_val = "ی سلام سلام و درود"
        self.assertEqual(_compute_text_cursor_pos(old_val, new_val, 6), 6)

    def test_gui_007_qt_utf16_surrogate_and_undo_preservation(self):
        q = RealisticQLineEdit("😀123")
        bind_persian_input(q, input_type="text", digit_style="persian")
        q.simulate_user_edit("😀123", utf16_cursor=5)
        self.assertEqual(q._text, "😀۱۲۳")
        self.assertEqual(q.cursorPosition(), 5)
        self.assertTrue(q.isUndoAvailable())

    def test_mask_001_002_003_004_short_malformed_and_whitespace_no_leaks(self):
        self.assertEqual(mask_mobile("0912345"), "*******")
        self.assertEqual(mask_mobile("0912"), "****")
        self.assertEqual(mask_mobile("   "), "")

        self.assertEqual(mask_card("6037"), "****")
        self.assertEqual(mask_card("603799112233445566"), "*" * 16)
        self.assertEqual(mask_card("6037991122334455xyz"), "*" * 16)
        self.assertEqual(mask_card("   "), "")

        self.assertEqual(mask_national_code("123456"), "******")
        self.assertEqual(mask_national_code("1234567"), "*******")
        self.assertEqual(mask_national_code("7730123452abc"), "*" * 10)

        self.assertEqual(mask_email("user@"), "***@***")
        self.assertEqual(mask_email("a@b@c.com"), "***@***")
        self.assertEqual(mask_email("ali @ gmail.com"), "***@***")
        self.assertEqual(mask_email("   "), "")

    def test_mask_h01_h02_invalid_10_digit_mobile_and_short_sheba(self):
        import parsikit
        from parsikit.exceptions import InvalidMobileError, InvalidShebaError

        # 10-digit invalid mobile must NOT partially expose '0912***678'
        self.assertEqual(mask_mobile("0912345678"), "*" * 10)
        with self.assertRaises(InvalidMobileError) as ctx:
            parsikit.MobileNumber("0912345678")
        self.assertNotIn("0912", str(ctx.exception))
        self.assertNotIn("678", str(ctx.exception))

        # 12-19 char invalid Sheba must NOT expose 8 edge chars
        with self.assertRaises(InvalidShebaError) as sctx:
            parsikit.Sheba("IR1234567890")
        self.assertNotIn("IR12", str(sctx.exception))
        self.assertNotIn("7890", str(sctx.exception))

    def test_gui_h01_alt_and_layout_switch_preserve_selection(self):
        entry = RealisticTkEntry("123")
        bind_persian_input(entry, input_type="text", digit_style="persian")
        entry.selection_range(0, 3)

        for key, state in (("a", 0x0008), ("a", 0x20000), ("ISO_Next_Group", 0), ("XF86AudioMute", 0)):
            entry.emit_key(key, state=state)
            self.assertTrue(entry.selection_present(), f"Selection cleared on {key!r} / state={state:#x}")

    def test_mask_r01_r02_email_domains_and_control_chars(self):
        for bad in (
            "alice@bad..com",
            "alice@bad!domain.com",
            "alice@-bad.com",
            "alice@bad-.com",
            "alice@localhost",
            "alice@example.com\n",
            "alice\x00@example.com",
        ):
            self.assertEqual(mask_email(bad), "***@***", f"Failed on {bad!r}")

        self.assertEqual(mask_email("alice@sub.example.com"), "al***e@sub.example.com")
        self.assertEqual(mask_email("علی@مثال.ایران"), "عل***ی@مثال.ایران")
        self.assertEqual(mask_mobile("09123456789\n"), "*" * 11)
        self.assertEqual(mask_card("6037\n991122334455"), "*" * 16)
        self.assertEqual(mask_national_code("7730123452\x00"), "*" * 10)

    def test_gui_r01_qt_pure_insert_uses_cursor_position_not_zero_selection(self):
        class _StrictQLineEdit(RealisticQLineEdit):
            def setSelection(self, start: int, length: int) -> None:
                if length == 0:
                    raise AssertionError("setSelection should not be called with length 0")
                super().setSelection(start, length)

        q = _StrictQLineEdit("60379")
        bind_persian_input(q, input_type="card_number")
        q.simulate_user_edit("60379", utf16_cursor=5)
        self.assertEqual(q._text, "6037-9")
        self.assertEqual(q.cursorPosition(), 6)


if __name__ == "__main__":
    unittest.main()
