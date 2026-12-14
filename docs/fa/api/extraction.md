# `parsikit.extraction` — استخراج‌گر جامع داده‌های ایرانی

ماژول `parsikit.extraction` متن‌های آزاد فارسی، عربی و انگلیسی را برای استخراج شناسه‌های ایرانی اسکن می‌کند و مستقیماً از توابع اعتبارسنجی `parsikit.validators` و ابزارهای ماسک‌گذاری `parsikit.text` استفاده می‌نماید.

---

## انواع داده‌های پشتیبانی‌شده (`IranianEntityType`)

| نوع داده | توضیح | اعتبارسنجی استفاده‌شده |
|---|---|---|
| `"mobile"` | شماره موبایل ایرانی (`09...`, `+989...`, `00989...`) | `is_valid_mobile` |
| `"landline"` | تلفن ثابت با پیش‌شماره استان (`021...`, `+9821...`) | `is_valid_landline` |
| `"national_code"` | کد ملی ۱۰ رقمی | `is_valid_national_code` |
| `"corporate_id"` | شناسه ملی ۱۱ رقمی اشخاص حقوقی | `is_valid_corporate_id` |
| `"bank_card"` | شماره کارت ۱۶ رقمی بانکی با الگوریتم لان و تشخیص بانک | `is_valid_card_number` |
| `"sheba"` | شماره شبا ۲۶ کاراکتری (`IR...`) با چک‌سام ISO 7064 | `is_valid_sheba` |
| `"postal_code"` | کد پستی ۱۰ رقمی | `is_valid_postal_code` |
| `"vehicle_plate"` | پلاک ملی خودرو | `parse_plate` |
| `"bill"` | شناسه قبض و پرداخت (جفت یا برچسب‌دار) | `is_valid_bill_and_payment` |

---

## نحوه فراخوانی

```python
from parsikit.extraction import extract_iranian_data

matches = extract_iranian_data(
    text,
    types=None,            # لیست انواع دلخواه برای استخراج
    include_invalid=False, # شامل شدن موارد دارای خطای چک‌سام
    deduplicate=True,      # حذف موارد تکراری بر اساس (type, normalized_value)
    mask=False,            # پر کردن فیلد masked_value
)
```

---

## ویژگی‌های خروجی `ExtractedMatch`

- `type`: نوع شناسه استخراج‌شده
- `raw_value`: متن دقیق اصلی مطابق با `text[start:end]`
- `normalized_value`: مقدار استاندارد‌شده با ارقام انگلیسی
- `start` و `end`: اندیس دقیق کاراکتر شروع و پایان در رشته ورودی اصلی
- `is_valid`: نتیجه اعتبارسنجی ریاضی/ساختاری
- `validation_errors`: لیست خطاها در صورت نامعتبر بودن
- `masked_value`: مقدار ایمن‌سازی‌شده هنگام `mask=True`
- `metadata`: جزئیات تکمیلی مانند نام بانک، اپراتور، استان یا مبلغ قبض

---

## تضمین‌های امنیتی و جلوگیری از هم‌پوشانی

- **عدم ثبت خودکار در لاگ:** هیچ‌گونه اطلاعات حساس مالی یا هویتی به صورت خودکار در لاگ‌های پایتون ثبت نمی‌شود.
- **جلوگیری از هم‌پوشانی:** ارقام میانی شبا یا کارت بانکی هرگز به اشتباه به عنوان کد ملی یا کد پستی استخراج نمی‌شوند.
