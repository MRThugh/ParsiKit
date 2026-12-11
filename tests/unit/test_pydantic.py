"""Unit and integration tests for Pydantic v2 support across all ParsiKit domain models."""
from __future__ import annotations

import json
import sys
import unittest
from typing import Optional
from unittest import mock

import parsikit
from parsikit.models import (
    BankCard,
    FixedLine,
    MobileNumber,
    NationalCode,
    PersianText,
    Sheba,
    VehiclePlate,
)

try:
    from pydantic import BaseModel, TypeAdapter
    from pydantic import ValidationError as PydanticValidationError

    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False
    BaseModel = object  # type: ignore[assignment,misc]
    TypeAdapter = None  # type: ignore[assignment]
    PydanticValidationError = Exception  # type: ignore[assignment,misc]


if HAS_PYDANTIC:

    class AllModelsSchema(BaseModel):
        text: PersianText
        national_code: NationalCode
        mobile: MobileNumber
        landline: FixedLine
        card: BankCard
        sheba: Sheba
        plate: VehiclePlate

    class OptionalModelsSchema(BaseModel):
        text: Optional[PersianText] = None
        national_code: Optional[NationalCode] = None
        mobile: Optional[MobileNumber] = None
        landline: Optional[FixedLine] = None
        card: Optional[BankCard] = None
        sheba: Optional[Sheba] = None
        plate: Optional[VehiclePlate] = None


VALID_MODEL_INPUTS: list[tuple[type, str, str]] = [
    (PersianText, "سلام دنیا", "سلام دنیا"),
    (NationalCode, "773-012345-2", "7730123452"),
    (MobileNumber, "+98۹۱۲۳۴۵۶۷۸۹", "09123456789"),
    (FixedLine, "+982188888888", "02188888888"),
    (BankCard, "6037-9911-2233-4455", "6037991122334455"),
    (Sheba, "IR05 0170 0000 0012 3456 7890 12", "IR050170000000123456789012"),
    (VehiclePlate, "۱۲ ب ۳۴۵ ایران ۶۸", "۱۲ب۳۴۵۶۸"),
]

STRICT_VALIDATED_MODELS: list[tuple[type, str]] = [
    (NationalCode, "1111111111"),
    (MobileNumber, "0912abc"),
    (FixedLine, "09123456789"),
    (BankCard, "6037991122334456"),
    (Sheba, "IR000123456789012345678901"),
    (VehiclePlate, "invalid-plate"),
]


class TestPydanticIntegration(unittest.TestCase):
    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_all_seven_models_construct_and_validate_in_basemodel(self):
        payload = AllModelsSchema(
            text="سلام دنیا",  # type: ignore[arg-type]
            national_code="7730123452",  # type: ignore[arg-type]
            mobile="+989123456789",  # type: ignore[arg-type]
            landline="02188888888",  # type: ignore[arg-type]
            card="6037-9911-2233-4455",  # type: ignore[arg-type]
            sheba="IR050170000000123456789012",  # type: ignore[arg-type]
            plate="۱۲ ب ۳۴۵ ایران ۶۸",  # type: ignore[arg-type]
        )
        self.assertIsInstance(payload.text, PersianText)
        self.assertIsInstance(payload.national_code, NationalCode)
        self.assertIsInstance(payload.mobile, MobileNumber)
        self.assertIsInstance(payload.landline, FixedLine)
        self.assertIsInstance(payload.card, BankCard)
        self.assertIsInstance(payload.sheba, Sheba)
        self.assertIsInstance(payload.plate, VehiclePlate)
        self.assertEqual(str(payload.mobile), "09123456789")
        self.assertEqual(str(payload.card), "6037991122334455")

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_existing_instances_accepted_directly(self):
        payload = AllModelsSchema(
            text=PersianText("متن فارسی"),
            national_code=NationalCode("0010123458"),
            mobile=MobileNumber("09123456789"),
            landline=FixedLine("02188888888"),
            card=BankCard("6037991122334455"),
            sheba=Sheba("IR050170000000123456789012"),
            plate=VehiclePlate("۱۲ ب ۳۴۵ ایران ۶۸"),
        )
        self.assertEqual(payload.national_code.location["province"], "تهران")  # type: ignore[index]

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_serialization_and_json_roundtrip(self):
        payload = AllModelsSchema(
            text="سلام دنیا",  # type: ignore[arg-type]
            national_code="773-012345-2",  # type: ignore[arg-type]
            mobile="+989123456789",  # type: ignore[arg-type]
            landline="+982188888888",  # type: ignore[arg-type]
            card="6037-9911-2233-4455",  # type: ignore[arg-type]
            sheba="IR05 0170 0000 0012 3456 7890 12",  # type: ignore[arg-type]
            plate="۱۲ ب ۳۴۵ ایران ۶۸",  # type: ignore[arg-type]
        )

        dumped = payload.model_dump()
        self.assertEqual(
            dumped,
            {
                "text": "سلام دنیا",
                "national_code": "7730123452",
                "mobile": "09123456789",
                "landline": "02188888888",
                "card": "6037991122334455",
                "sheba": "IR050170000000123456789012",
                "plate": "۱۲ب۳۴۵۶۸",
            },
        )
        self.assertEqual(payload.model_dump(mode="json"), dumped)

        json_str = payload.model_dump_json()
        parsed = json.loads(json_str)
        self.assertEqual(parsed, dumped)

        restored = AllModelsSchema.model_validate_json(json_str)
        self.assertIsInstance(restored.text, PersianText)
        self.assertIsInstance(restored.national_code, NationalCode)
        self.assertIsInstance(restored.mobile, MobileNumber)
        self.assertIsInstance(restored.landline, FixedLine)
        self.assertIsInstance(restored.card, BankCard)
        self.assertIsInstance(restored.sheba, Sheba)
        self.assertIsInstance(restored.plate, VehiclePlate)
        self.assertEqual(restored, payload)

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_type_adapter_all_seven_models_python_and_json(self):
        for model_cls, raw_val, expected_str in VALID_MODEL_INPUTS:
            with self.subTest(model=model_cls.__name__):
                ta = TypeAdapter(model_cls)
                instance = ta.validate_python(raw_val)
                self.assertIsInstance(instance, model_cls)
                self.assertEqual(str(instance), expected_str)

                json_bytes = ta.dump_json(instance)
                restored = ta.validate_json(json_bytes)
                self.assertIsInstance(restored, model_cls)
                self.assertEqual(str(restored), expected_str)
                self.assertEqual(ta.dump_python(instance), expected_str)
                self.assertEqual(ta.json_schema().get("type"), "string")

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_invalid_inputs_rejected_in_python_and_json(self):
        for model_cls, bad_val in STRICT_VALIDATED_MODELS:
            with self.subTest(model=model_cls.__name__, bad_val=bad_val):
                ta = TypeAdapter(model_cls)
                with self.assertRaises(PydanticValidationError):
                    ta.validate_python(bad_val)
                with self.assertRaises(PydanticValidationError):
                    ta.validate_json(json.dumps(bad_val))

                # Also reject empty and whitespace-only strings
                for blank in ("", "   ", "\t\n"):
                    with self.assertRaises(PydanticValidationError):
                        ta.validate_python(blank)
                    with self.assertRaises(PydanticValidationError):
                        ta.validate_json(json.dumps(blank))

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_type_mismatches_rejected_in_python_and_json(self):
        all_models = [cls for cls, _, _ in VALID_MODEL_INPUTS]
        bad_types = [None, 1234567890, 3.14, True, ["7730123452"], {"value": "7730123452"}]

        for model_cls in all_models:
            ta = TypeAdapter(model_cls)
            for bad_val in bad_types:
                with self.subTest(model=model_cls.__name__, type_name=type(bad_val).__name__):
                    with self.assertRaises(PydanticValidationError):
                        ta.validate_python(bad_val)
                    with self.assertRaises(PydanticValidationError):
                        ta.validate_json(json.dumps(bad_val))

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_persian_text_empty_and_unicode_in_pydantic(self):
        ta = TypeAdapter(PersianText)
        empty_pt = ta.validate_python("")
        self.assertIsInstance(empty_pt, PersianText)
        self.assertEqual(str(empty_pt), "")

        unicode_pt = ta.validate_json(json.dumps("کتاب\u200Cها و سَلام"))
        self.assertIsInstance(unicode_pt, PersianText)
        self.assertEqual(unicode_pt.standardize().raw, "کتاب\u200Cها و سَلام")

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_optional_fields_and_json_schema(self):
        opt = OptionalModelsSchema()
        self.assertIsNone(opt.national_code)
        self.assertIsNone(opt.mobile)
        roundtrip = OptionalModelsSchema.model_validate_json(opt.model_dump_json())
        self.assertEqual(roundtrip, opt)

        schema = AllModelsSchema.model_json_schema()
        for field_name in ("text", "national_code", "mobile", "landline", "card", "sheba", "plate"):
            self.assertEqual(schema["properties"][field_name]["type"], "string")

    @unittest.skipUnless(HAS_PYDANTIC, "pydantic is not installed in this environment")
    def test_pydantic_validation_error_preserves_pii_masking(self):
        ta_card = TypeAdapter(BankCard)
        with self.assertRaises(PydanticValidationError) as ctx_card:
            ta_card.validate_python("6037991122334456")
        card_msg = ctx_card.exception.errors()[0]["msg"]
        self.assertNotIn("6037991122334456", card_msg)
        self.assertIn("6037-99**-****-4456", card_msg)

        ta_nc = TypeAdapter(NationalCode)
        with self.assertRaises(PydanticValidationError) as ctx_nc:
            ta_nc.validate_python("7730123459")
        nc_msg = ctx_nc.exception.errors()[0]["msg"]
        self.assertNotIn("7730123459", nc_msg)
        self.assertIn("773-****45-9", nc_msg)

        ta_sheba = TypeAdapter(Sheba)
        with self.assertRaises(PydanticValidationError) as ctx_sheba:
            ta_sheba.validate_json(json.dumps("IR000123456789012345678901"))
        sheba_msg = ctx_sheba.exception.errors()[0]["msg"]
        self.assertNotIn("0123456789012345678901", sheba_msg)
        self.assertIn("IR00****", sheba_msg)

    def test_pydantic_core_import_fallback_returns_empty_schema(self):
        with mock.patch.dict(sys.modules, {"pydantic_core": None}):
            self.assertEqual(NationalCode.__get_pydantic_core_schema__(NationalCode, None), {})


if __name__ == "__main__":
    unittest.main()
