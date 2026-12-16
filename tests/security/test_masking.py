"""Security tests for ParsiKit masking APIs, model exceptions, and extraction redaction."""

import unittest

import parsikit
from parsikit.exceptions import (
    InvalidCardNumberError,
    InvalidMobileError,
    InvalidNationalCodeError,
    InvalidPlateError,
    InvalidShebaError,
    ValidationError,
)
from parsikit.extraction import extract_iranian_data
from parsikit.text import mask_card, mask_email, mask_mobile, mask_national_code


class TestMaskingSecurity(unittest.TestCase):
    def test_no_digit_leakage_on_short_or_malformed_mobile(self):
        for raw in (
            "0", "09", "0912", "0912345", "09123456", "091234567",
            "0912345678", "912345678", "0912abc6789", "09123456789012",
        ):
            masked = mask_mobile(raw)
            digits = "".join(c for c in raw if c.isdigit())
            self.assertTrue(len(masked) >= 4)
            self.assertEqual(set(masked), {"*"}, f"Mobile leaked data for {raw!r}: {masked!r}")
            if digits:
                self.assertNotIn(digits, masked)

    def test_no_digit_leakage_on_short_overlong_or_malformed_card(self):
        for raw in ("123", "6037", "60379911", "603799112233445", "603799112233445566", "6037991122334455xyz"):
            masked = mask_card(raw)
            self.assertEqual(set(masked), {"*"}, f"Card leaked data for {raw!r}: {masked!r}")

        # Boundary: overlong strings are length-bounded to prevent output amplification
        huge = "6037" * 50
        self.assertEqual(mask_card(huge), "*" * 16)

    def test_no_digit_leakage_on_short_overlong_or_malformed_national_code(self):
        for raw in ("1", "123", "123456", "1234567", "77301234521", "7730123452abc"):
            masked = mask_national_code(raw)
            self.assertEqual(set(masked), {"*"}, f"National code leaked data for {raw!r}: {masked!r}")

    def test_malformed_emails_never_expose_local_part(self):
        malformed_emails = (
            "secretuser@",
            "@company.com",
            "secret@a@company.com",
            "ali @ gmail.com",
            "ali@bad..domain.com",
            "alice@bad..com",
            "alice@bad!domain.com",
            "alice@-bad.com",
            "alice@bad-.com",
            "alice@localhost",
            "alice@1.2.3.4",
            "alice@example.",
            "alice@.example.com",
            "alice@example.c",
            "alice@example.com\n",
            "alice\r@example.com",
            "alice\x00@example.com",
            "alice\u200c@example.com",
            "alice\ud800@example.com",
            "a" * 65 + "@example.com",
            "alice@" + "a" * 64 + ".com",
            "alice@" + ("ab." * 85) + "com",
        )
        for raw in malformed_emails:
            masked = mask_email(raw)
            self.assertEqual(masked, "***@***", f"Malformed email leaked data for {raw!r}: {masked!r}")
            self.assertEqual(mask_email(raw, mask_char="#"), "###@###")

        # Control/format chars in '@'-less strings must be conservatively full-masked
        for raw in ("secret\n", "secret\x00", "secret\u200c"):
            masked = mask_email(raw)
            self.assertEqual(set(masked), {"*"})
            self.assertNotIn("secret", masked)

    def test_control_chars_rejected_across_numeric_maskers(self):
        for raw in ("09123456789\n", "0912\x003456789", "0912\r3456789"):
            masked = mask_mobile(raw)
            self.assertEqual(set(masked), {"*"})
            self.assertNotIn("0912", masked)

        for raw in ("6037\n991122334455", "6037991122334455\x00", "6037\t991122334455"):
            masked = mask_card(raw)
            self.assertEqual(set(masked), {"*"})
            self.assertNotIn("6037", masked)

        for raw in ("7730123452\n", "773\x000123452", "773\t0123452"):
            masked = mask_national_code(raw)
            self.assertEqual(set(masked), {"*"})
            self.assertNotIn("773", masked)

    def test_mask_char_injection_and_ambiguity_blocked(self):
        ambiguous_chars = ["", "**", " ", "\t", "\n", "\u200c", "\x00", "0", "9", "۰", "۵", "٥"]
        for ch in ambiguous_chars:
            with self.assertRaises(ValueError):
                mask_mobile("09123456789", mask_char=ch)
            with self.assertRaises(ValueError):
                mask_card("6037991122334455", mask_char=ch)
            with self.assertRaises(ValueError):
                mask_national_code("7730123452", mask_char=ch)
            with self.assertRaises(ValueError):
                mask_email("user@example.com", mask_char=ch)

    def test_model_exceptions_never_expose_raw_short_or_invalid_inputs(self):
        with self.assertRaises(InvalidNationalCodeError) as nc_ctx:
            parsikit.NationalCode("12345")
        self.assertNotIn("12345", str(nc_ctx.exception))

        with self.assertRaises(InvalidMobileError) as mob_ctx:
            parsikit.MobileNumber("09123")
        self.assertNotIn("09123", str(mob_ctx.exception))

        with self.assertRaises(ValidationError) as fl_ctx:
            parsikit.FixedLine("02188")
        self.assertNotIn("02188", str(fl_ctx.exception))

        with self.assertRaises(InvalidCardNumberError) as card_ctx:
            parsikit.BankCard("6037")
        self.assertNotIn("6037", str(card_ctx.exception))

        with self.assertRaises(InvalidShebaError) as sh_ctx:
            parsikit.Sheba("IR123456")
        self.assertNotIn("IR123456", str(sh_ctx.exception))

        # 12-19 char malformed Sheba must be fully masked rather than keeping 8 edge chars
        with self.assertRaises(InvalidShebaError) as sh_mid_ctx:
            parsikit.Sheba("IR1234567890")
        self.assertNotIn("IR12", str(sh_mid_ctx.exception))
        self.assertNotIn("7890", str(sh_mid_ctx.exception))

        with self.assertRaises(InvalidPlateError) as pl_ctx:
            parsikit.VehiclePlate("12ب999ایران11x")
        self.assertNotIn("12ب999ایران11x", str(pl_ctx.exception))

    def test_non_strict_model_masked_never_leaks_short_invalid_values(self):
        self.assertEqual(parsikit.NationalCode("123", strict=False).masked, "****")
        self.assertEqual(parsikit.MobileNumber("12345", strict=False).masked, "*****")
        self.assertEqual(parsikit.MobileNumber("0912345678", strict=False).masked, "*" * 10)
        self.assertEqual(parsikit.BankCard("abc", strict=False).masked, "****")
        self.assertEqual(parsikit.BankCard("6037991122334455xyz", strict=False).masked, "*" * 16)

    def test_extraction_mask_mode_hides_short_bill_and_sensitive_values(self):
        from parsikit.extraction.iranian import _mask_landline, _mask_sheba

        text = "شناسه قبض 123456 و موبایل 09123456789 و کارت 6037991122334455"
        matches = extract_iranian_data(text, include_invalid=True, mask=True)
        bills = [m for m in matches if m.type == "bill"]
        self.assertTrue(bills)
        # Ensure at least half of 6-digit bill ID is masked
        self.assertGreaterEqual((bills[0].masked_value or "").count("*"), 3)
        self.assertNotIn("123456", bills[0].masked_value or "")

        self.assertEqual(_mask_sheba("IR1234567890"), "*" * 12)
        self.assertEqual(_mask_landline("2188888888"), "*" * 10)
        self.assertEqual(_mask_landline("02188888888"), "021****8888")


if __name__ == "__main__":
    unittest.main()
