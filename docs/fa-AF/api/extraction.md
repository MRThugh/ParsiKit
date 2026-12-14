# `parsikit.extraction` — استخراج‌گر همه‌جانبه‌ی داده‌های ایرانی

ماژول `parsikit.extraction` متن‌های غیرساختاریافته‌ی فارسی، عربی و انگلیسی را جهت یافتن و استخراج شناسه‌های معیاری ایرانی تحلیل می‌نماید و مستقیماً از توابع اعتبارسنجی `parsikit.validators` و ابزارهای پوشاندن `parsikit.text` استفاده می‌کند.

---

## انواع داده‌های پشتیبانی‌شده (`IranianEntityType`)

| نوع داده | توضیح | اعتبارسنجی پایه |
|---|---|---|
| `"mobile"` | شماره مبایل ایرانی (`09...`, `+989...`, `00989...`) | `is_valid_mobile` |
| `"landline"` | تلفون ثابت با کود ساحه (`021...`, `+9821...`) | `is_valid_landline` |
| `"national_code"` | کود ملی ۱۰ رقمی | `is_valid_national_code` |
| `"corporate_id"` | شناسه‌ی ملی ۱۱ رقمی شرکت‌ها | `is_valid_corporate_id` |
| `"bank_card"` | شماره کارت ۱۶ رقمی بانکی با چک‌سام لان | `is_valid_card_number` |
| `"sheba"` | شماره شبا ۲۶ کاراکتری (`IR...`) | `is_valid_sheba` |
| `"postal_code"` | کود پستی ۱۰ رقمی | `is_valid_postal_code` |
| `"vehicle_plate"` | نمبر پلیت ملی موتر | `parse_plate` |
| `"bill"` | شناسه‌ی قبض و پرداخت | `is_valid_bill_and_payment` |

---

## روش استفاده

```python
from parsikit.extraction import extract_iranian_data

matches = extract_iranian_data(
    text,
    types=None,            # لیست انواع مشخص برای استخراج
    include_invalid=False, # شامل ساختن موارد با چک‌سام نادرست
    deduplicate=True,      # حذف موارد تکراری
    mask=False,            # ساخت خودکار masked_value
)
```

---

## فیلدهای `ExtractedMatch`

- `type`: نوع شناسه‌ی استخراج‌شده
- `raw_value`: رشته‌ی اصلی استخراج‌شده از متن (`text[start:end]`)
- `normalized_value`: مقدار معیارسازی‌شده با ارقام لاتین
- `start` و `end`: موقعیت دقیق کاراکتری در متن اصلی
- `is_valid`: نتیجه‌ی اعتبارسنجی چک‌سام
- `validation_errors`: فهرست خطاها در صورت نامعتبر بودن
- `masked_value`: شکل پوشانده‌شده هنگام `mask=True`
- `metadata`: معلومات تکمیلی مانند نام بانک، اپراتور یا ولایت

---

## مصئونیت و جلوگیری از هم‌پوشانی

- **عدم ثبت خودکار در لاگ:** هیچ معلومات حساسی به صورت خودکار در فایل‌های ثبت وقایع (Logs) نوشته نمی‌شود.
- **جلوگیری از هم‌پوشانی:** بخش‌های داخلی شماره شبا یا کارت بانکی هرگز به عنوان کود ملی یا کود پستی جداگانه گزارش نمی‌شوند.
