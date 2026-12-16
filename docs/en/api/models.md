# Domain Models API (`parsikit.models`)

Object-Oriented Domain Models (Value Objects) that perform instant validation upon creation and offer structured attributes, masked representations, comparison operators, and native Pydantic v2 support.
- **Sorting & Comparison**: All models inherit from `StringLikeMixin` with `<, <=, >, >=, ==`, allowing direct sorting (`sorted([card1, card2])`).
- **Resilient Fallbacks (`strict=False`)**: When constructed with `strict=False`, accessing properties such as `.formatted` or `.masked` on malformed or short invalid inputs safely falls back without crashing or leaking raw digits (returning conservative full masks when the input does not match valid structure).
- **PII Privacy in Exceptions**: Exception messages mask sensitive middle digits for full-length candidates (e.g. `'0912***6789'`, `'IR00****9012'` when length `>= 20`) and apply conservative full masking to shorter, malformed, or invalid plate/mobile/card/national-code inputs so raw PII is never leaked into logs.

---

## 1. `NationalCode(code: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (e.g. `'001-012345-8'`)
- `.masked: str` (e.g. `'001-****45-8'`)
- `.location: dict | None` (`{"province": ..., "city": ...}`)
- Raises: `InvalidNationalCodeError`

---

## 2. `MobileNumber(phone: str, strict: bool = True)`
- `.is_valid: bool`
- `.to_national() -> str` (e.g. `'09123456789'`)
- `.to_international() -> str` (e.g. `'+989123456789'`)
- `.masked: str` (e.g. `'0912***6789'`)
- `.operator: str | None` (e.g. `'MCI'`)
- Raises: `InvalidMobileError`

---

## 3. `BankCard(card: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (e.g. `'6037-9911-2233-4455'`)
- `.masked: str` (e.g. `'6037-99**-****-4455'`)
- `.bank: BankDetails | None` (e.g. `{'name': 'بانک ملی ایران', 'code': 'melli'}`)
- Raises: `InvalidCardNumberError`

---

## 4. `Sheba(sheba: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (e.g. `'IR12 0170 0000 0012 3456 7890 12'`)
- `.bank: BankDetails | None`
- `.account_number: str`
- Raises: `InvalidShebaError`

---

## 5. `VehiclePlate(plate: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (e.g. `'۱۲ ب ۳۴۵ - ایران ۶۸'`)
- `.category: str` (e.g. `'شخصی'`, `'تاکسی'`)
- `.province: str`
- `.province_code: str`
- `.details: PlateDetails | None`
- Raises: `InvalidPlateError`

---

## 6. `FixedLine(phone: str, strict: bool = True)`
- `.is_valid: bool`
- `.to_national() -> str` (e.g. `'02188888888'`)
- `.to_international() -> str` (e.g. `'+982188888888'`)
- `.area_code: str` (e.g. `'021'`)
- `.province: str | None`
- Raises: `ValidationError`

---

## 7. `PersianText(text: str)`
- `.raw: str`
- `.standardize(strip_diacritics_opt: bool = False, preserve_arabic: bool = False) -> PersianText`
- `.beautify() -> PersianText`
- `.strip_diacritics() -> PersianText`
- `.correct_layout() -> PersianText`
- `.extract_mobiles() -> list[str]`
- `.extract_national_codes() -> list[str]`
- `.to_number() -> int`
