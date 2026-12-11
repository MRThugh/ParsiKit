"""
Regression tests for defects fixed in ParsiKit v3.3.2.
Each test verifies a concrete bug reproduction and its resolution.
"""
from __future__ import annotations

import datetime
import io
import typing
import unittest
from contextlib import redirect_stdout

import parsikit
from parsikit.currency import add_tax_and_toll, calculate_installments
from parsikit.datetime import gregorian_to_jalali, humanize_relative_time, jalali_to_gregorian
from parsikit.dev import debug_text, pretty_print
from parsikit.exceptions import (
    InvalidCardNumberError,
    InvalidNationalCodeError,
    InvalidShebaError,
    ValidationError,
)
from parsikit.gui import _format_postal_code
from parsikit.models import BankCard, FixedLine, NationalCode, PersianText, Sheba
from parsikit.text import standardize_persian, words_to_number
from parsikit.validators import detect, parse_plate


class TestV332Regressions(unittest.TestCase):
    def test_regression_model_validation_parity_with_validators(self):
        """
        Bug: NationalCode, BankCard, and Sheba stripped non-digits/letters before
             calling is_valid_*, allowing '27', '0010123458abc', '6037991122334455xyz',
             and 'IR050170000000123456789012!' to pass model validation.
        """
        with self.assertRaises(InvalidNationalCodeError):
            NationalCode("27")
        with self.assertRaises(InvalidNationalCodeError):
            NationalCode("0010123458abc")
        self.assertFalse(NationalCode("27", strict=False).is_valid)
        self.assertFalse(NationalCode("0010123458abc", strict=False).is_valid)

        with self.assertRaises(InvalidCardNumberError):
            BankCard("6037991122334455xyz")
        self.assertFalse(BankCard("6037991122334455xyz", strict=False).is_valid)

        with self.assertRaises(InvalidShebaError):
            Sheba("IR050170000000123456789012!")
        self.assertFalse(Sheba("IR050170000000123456789012!", strict=False).is_valid)

    def test_regression_fixed_line_exception_masks_phone(self):
        """
        Bug: FixedLine raised ValidationError containing the unmasked phone string.
        """
        with self.assertRaises(ValidationError) as ctx:
            FixedLine("09123456789")
        self.assertNotIn("09123456789", str(ctx.exception))
        self.assertIn("***", str(ctx.exception))

    def test_regression_string_like_mixin_type_safe_equality_and_ordering(self):
        """
        Bug: StringLikeMixin.__eq__ coerced arbitrary objects via str(other), causing
             PersianText('None') == None to return True.
        """
        self.assertFalse(PersianText("None") == None)  # noqa: E711
        self.assertFalse(NationalCode("7730123452") == 7730123452)
        self.assertTrue(NationalCode("7730123452") == "7730123452")
        with self.assertRaises(TypeError):
            _ = NationalCode("7730123452") < 9999999999  # type: ignore[operator]

    def test_regression_gui_format_postal_code_arabic_digits(self):
        """
        Bug: parsikit.gui._format_postal_code had ASCII '89' instead of Arabic-Indic '٨٩'
             in its translation table, leaving '٨' and '٩' unconverted.
        """
        self.assertEqual(_format_postal_code("١٢٣٤٥٦٧٨٩٠"), "12345-67890")
        self.assertEqual(_format_postal_code("۱۲۳۴۵۶۷۸۹۰"), "12345-67890")

    def test_regression_pretty_print_dict_brace_and_debug_text_persian_digits(self):
        """
        Bug: pretty_print printed '{}' instead of '{' to open non-empty dicts,
             and debug_text omitted 'Has Persian Digits'.
        """
        buf = io.StringIO()
        with redirect_stdout(buf):
            pretty_print({"کاربر": "علی"}, color=False)
        output = buf.getvalue()
        lines = [line.strip() for line in output.strip().splitlines()]
        self.assertEqual(lines[0], "{")
        self.assertEqual(lines[-1], "}")

        buf_empty = io.StringIO()
        with redirect_stdout(buf_empty):
            pretty_print({}, color=False)
        self.assertEqual(buf_empty.getvalue().strip(), "{}")

        buf_dbg = io.StringIO()
        with redirect_stdout(buf_dbg):
            debug_text("شماره ۱۲۳")
        self.assertIn("Has Persian Digits", buf_dbg.getvalue())

    def test_regression_words_to_number_arabic_variants(self):
        """
        Bug: words_to_number did not normalize Arabic Yeh/Kaf, failing on inputs
             such as 'يك ميليون و دويست هزار'.
        """
        self.assertEqual(words_to_number("يك ميليون و دويست هزار"), 1200000)
        self.assertEqual(words_to_number("یک‌صد و بیست"), 120)

    def test_regression_standardize_persian_preserves_newlines(self):
        """
        Bug: _PREFIX_PATTERNS and _SUFFIX_PATTERNS matched '\\s', converting
             line breaks before suffixes or after prefixes into ZWNJ.
        """
        self.assertEqual(standardize_persian("کتاب\nها"), "کتاب\nها")
        self.assertEqual(standardize_persian("می\nرود"), "می\nرود")

    def test_regression_humanize_relative_time_timezone_aware(self):
        """
        Bug: humanize_relative_time raised TypeError when given a timezone-aware
             datetime with reference=None.
        """
        past_utc = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2)
        res = humanize_relative_time(past_utc)
        self.assertEqual(res, "۲ ساعت پیش")

    def test_regression_calendar_month_day_bounds(self):
        """
        Bug: gregorian_to_jalali and jalali_to_gregorian allowed impossible month/day
             pairs such as Feb 30 or Esfand 30 in a non-leap year.
        """
        with self.assertRaises(ValueError):
            gregorian_to_jalali(2026, 2, 29)  # 2026 is not a Gregorian leap year
        with self.assertRaises(ValueError):
            gregorian_to_jalali(2026, 4, 31)
        self.assertEqual(gregorian_to_jalali(2024, 2, 29), (1402, 12, 10))

        with self.assertRaises(ValueError):
            jalali_to_gregorian(1404, 12, 30)  # 1404 is not a Jalali leap year
        with self.assertRaises(ValueError):
            jalali_to_gregorian(1404, 7, 31)
        self.assertEqual(jalali_to_gregorian(1403, 12, 30), (2025, 3, 20))

    def test_regression_parse_plate_arabic_letters_and_detect_non_str(self):
        """
        Bug: parse_plate did not normalize Arabic Yeh/Kaf, and detect raised
             AttributeError for non-string inputs.
        """
        parsed = parse_plate("۱۲ ي ۳۴۵ ۶۸")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["letter"], "ی")  # type: ignore[index]
        self.assertIsNone(detect(None))  # type: ignore[arg-type]
        self.assertIsNone(detect(12345))  # type: ignore[arg-type]

    def test_regression_currency_typing_hints_and_rate_validation(self):
        """
        Bug: typing.get_type_hints(add_tax_and_toll) failed with NameError ('Any'),
             and negative tax/interest rates were not rejected.
        """
        hints = typing.get_type_hints(add_tax_and_toll)
        self.assertIn("return", hints)
        with self.assertRaises(ValueError):
            add_tax_and_toll(10000, tax_rate=-0.1)
        with self.assertRaises(ValueError):
            calculate_installments(100000, -5.0, 12)


if __name__ == "__main__":
    unittest.main()
