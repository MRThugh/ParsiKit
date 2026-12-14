"""
Unit tests for parsikit.extraction (Universal Iranian Data Extractor).
"""

from __future__ import annotations

import logging
import unittest

from parsikit.extraction import (
    ExtractedMatch,
    InvalidExtractionTypeError,
    IranianEntityType,
    extract_iranian_data,
)


class TestUniversalIranianExtractor(unittest.TestCase):
    def test_extracts_all_nine_entity_types_with_exact_offsets(self) -> None:
        # Verified mathematically valid Iranian fixtures:
        # national_code: 7730123452, mobile: ۰۹۱۲۳۴۵۶۷۸۹, landline: 021-88888888,
        # postal_code: ۱۱۳۶۵-۱۳۳۷۵, card: ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵,
        # sheba: IR062960000000100324200001, plate: ۱۲ ب ۳۴۵ ایران ۱۱
        # bill+pay pair validated via extract_bill_details -> compute dynamic valid bill+pay pair
        from parsikit.validators import _calculate_mod11_bill_checksum

        bill_body = "912345670112"
        bill_id = bill_body + str(_calculate_mod11_bill_checksum(bill_body))
        pay_base = "15000"
        pay_d1 = str(_calculate_mod11_bill_checksum(pay_base))
        pay_combined = bill_id.lstrip("0") + (pay_base + pay_d1).lstrip("0")
        pay_d2 = str(_calculate_mod11_bill_checksum(pay_combined))
        pay_id = pay_base + pay_d1 + pay_d2

        # Valid corporate ID (11 digits): compute check digit dynamically
        corp_prefix = "1010032425"
        d = int(corp_prefix[9]) + 2
        z = [29, 27, 23, 19, 17]
        rem = sum((int(corp_prefix[i]) + d) * z[i % 5] for i in range(10)) % 11
        corp_id = corp_prefix + str(0 if rem == 10 else rem)

        sample = (
            f"موبایل: ۰۹۱۲۳۴۵۶۷۸۹ | ثابت: 021-88888888 | کد ملی: ٧٧٣٠١٢٣٤٥٢ | "
            f"کد پستی: ۱۱۳۶۵-۱۳۳۷۵ | کارت: ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵ | "
            f"شبا: IR062960000000100324200001 | پلاک: ۱۲ ب ۳۴۵ ایران ۱۱ | "
            f"شناسه ملی شرکت: {corp_id} | شناسه قبض: {bill_id} شناسه پرداخت: {pay_id}"
        )

        matches = extract_iranian_data(sample, mask=True)
        found_types = {m.type for m in matches}
        expected_types = {t.value for t in IranianEntityType}
        self.assertEqual(found_types, expected_types)

        for m in matches:
            self.assertIsInstance(m, ExtractedMatch)
            self.assertTrue(m.is_valid, f"Expected valid match for {m}")
            self.assertEqual(sample[m.start : m.end], m.raw_value)
            self.assertIsNotNone(m.masked_value)

    def test_overlap_prevention_sheba_and_card_do_not_leak_substrings(self) -> None:
        text = "شبا IR062960000000100324200001 و کارت 6037991122334455 و موبایل 09123456789"
        matches = extract_iranian_data(text)
        self.assertEqual([m.type for m in matches], ["sheba", "bank_card", "mobile"])

    def test_type_filter_deduplicate_and_include_invalid(self) -> None:
        text = (
            "موبایل اول: 09123456789 و تکرار با ارقام فارسی: ۰۹۱۲۳۴۵۶۷۸۹ "
            "و کد ملی نامعتبر: 1234567890"
        )
        mobiles_dedup = extract_iranian_data(text, types=["mobile"], deduplicate=True)
        self.assertEqual(len(mobiles_dedup), 1)
        self.assertEqual(mobiles_dedup[0].normalized_value, "09123456789")

        mobiles_all = extract_iranian_data(text, types=["mobile"], deduplicate=False)
        self.assertEqual(len(mobiles_all), 2)

        with_invalid = extract_iranian_data(text, include_invalid=True)
        inv_nc = [m for m in with_invalid if m.type == "national_code"]
        self.assertEqual(len(inv_nc), 1)
        self.assertFalse(inv_nc[0].is_valid)
        self.assertTrue(len(inv_nc[0].validation_errors) > 0)

    def test_no_false_positives_on_non_iranian_numbers(self) -> None:
        text = "IP: 192.168.1.1, version 3.3.3, port 8080, count 12345, year 2025."
        self.assertEqual(extract_iranian_data(text), [])
        self.assertEqual(extract_iranian_data(""), [])

    def test_invalid_type_raises_error(self) -> None:
        with self.assertRaises(InvalidExtractionTypeError):
            extract_iranian_data("09123456789", types=["unknown_entity"])

    def test_zero_sensitive_logging(self) -> None:
        records: list[logging.LogRecord] = []

        class CaptureHandler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                records.append(record)

        root_logger = logging.getLogger()
        handler = CaptureHandler()
        root_logger.addHandler(handler)
        try:
            extract_iranian_data(
                "کارت 6037991122334455 شبا IR062960000000100324200001 کد ملی 7730123452",
                mask=True,
            )
            self.assertEqual(records, [])
        finally:
            root_logger.removeHandler(handler)


if __name__ == "__main__":
    unittest.main()
