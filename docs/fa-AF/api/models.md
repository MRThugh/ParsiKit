# مرجع مودل‌های شی‌گرا (`parsikit.models`)

مودل‌های دامنه‌ی شی‌گرا (Value Objects) که به محض ساخت نمونه، ورودی را اعتبارسنجی کرده و خصوصیات مفیدی را استخراج می‌نمایند:
- **مرتب‌سازی و مقایسه**: ارث‌بری از `StringLikeMixin` با عملگرهای `<, <=, >, >=` و امکان مرتب‌سازی مستقیم با `sorted()`.
- **انعطاف‌پذیری در `strict=False`**: بازگشت امن `.formatted` و `.masked` در ورودی‌های ناقص یا کوتاه بدون خطای پیش‌بینی‌نشده و بدون افشای ارقام خام (بازگشت ماسک کامل برای ورودی‌های نامعتبر).
- **حفظ حریم خصوصی**: پوشاندن محافظه‌کارانه‌ی ارقام حساس در پیام استثناها (نگهداری لبه‌ها صرفاً در قالب‌های کامل یا شبای با طول حداقل ۲۰ نویسه، و پوشاندن کامل در ورودی‌های کوتاه/نامعتبر و پلیت‌ها).

---

## ۱. `NationalCode(code: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (قالب استاندارد: `'001-012345-8'`)
- `.masked: str` (ماسک‌شده: `'001-****45-8'`)
- `.location: dict | None` (`{"province": ..., "city": ...}`)
- استثنای نامعتبر بودن: `InvalidNationalCodeError`

---

## ۲. `MobileNumber(phone: str, strict: bool = True)`
- `.is_valid: bool`
- `.to_national() -> str` (مثال: `'09123456789'`)
- `.to_international() -> str` (مثال: `'+989123456789'`)
- `.masked: str` (مثال: `'0912***6789'`)
- `.operator: str | None` (شناسایی اپراتور، مثال: `'MCI'`)
- استثنای نامعتبر بودن: `InvalidMobileError`

---

## ۳. `BankCard(card: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (چهار رقم چهار رقم: `'6037-9911-2233-4455'`)
- `.masked: str` (مثال: `'6037-99**-****-4455'`)
- `.bank: BankDetails | None` (تشخیص بانک صادرکننده)
- استثنای نامعتبر بودن: `InvalidCardNumberError`

---

## ۴. `Sheba(sheba: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (قالب دسته‌بندی‌شده با فاصله)
- `.bank: BankDetails | None`
- `.account_number: str`
- استثنای نامعتبر بودن: `InvalidShebaError`

---

## ۵. `VehiclePlate(plate: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (مثال: `'۱۲ ب ۳۴۵ - ایران ۶۸'`)
- `.category: str` (شخصی، تاکسی، دولتی و...)
- `.province: str`
- `.province_code: str`
- `.details: PlateDetails | None`
- استثنای نامعتبر بودن: `InvalidPlateError`

---

## ۶. `FixedLine(phone: str, strict: bool = True)`
- `.is_valid: bool`
- `.to_national() -> str` (مثال: `'02188888888'`)
- `.to_international() -> str` (مثال: `'+982188888888'`)
- `.area_code: str` (مثال: `'021'`)
- `.province: str | None`
- استثنای نامعتبر بودن: `ValidationError`

---

## ۷. `PersianText(text: str)`
- `.raw: str`
- `.standardize(strip_diacritics_opt: bool = False, preserve_arabic: bool = False) -> PersianText`
- `.beautify() -> PersianText`
- `.strip_diacritics() -> PersianText`
- `.correct_layout() -> PersianText`
- `.extract_mobiles() -> list[str]`
- `.extract_national_codes() -> list[str]`
- `.to_number() -> int`
