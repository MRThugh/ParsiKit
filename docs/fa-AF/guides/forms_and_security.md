# رهنمود: اعتبارسنجی فورم‌ها و مصئونیت داده‌های حساس

مدیریت معلومات تشخیص هویت فردی (PII) همچون کودهای شناسایی، شماره‌های کارت بانکی و شماره‌های تلفون نیازمند رعایت الزامات امنیتی دقیق است تا از افشای آن‌ها در لاگ‌های سیستمی و پنل‌های مدیریتی جلوگیری به عمل آید.

---

## ۱. پاک‌کاری داده‌های ورودی قبل از ذخیره‌سازی

همواره ورودی‌های متنی کاربران را پیش از ذخیره در پایگاه داده معیارسازی کنید:

```python
import parsikit

def sanitize_user_input(raw_full_name: str, raw_address: str):
    return {
        "full_name": parsikit.clean_text(raw_full_name),
        "address": parsikit.beautify_persian_spacing(parsikit.clean_text(raw_address)),
    }
```

---

## ۲. پیشگیری از نشت اطلاعات حساس در لاگ‌ها

حین ثبت تراکنش‌ها یا رویدادها، هرگز ارقام خام کارت‌ها یا شناسه‌ها را لاگ نکنید. از خاصیت `.masked` یا توابع `mask_*` استفاده نمایید:

```python
import logging
import parsikit

logger = logging.getLogger("payment")

def process_payment(card_number_raw: str, national_code_raw: str):
    card = parsikit.BankCard(card_number_raw)
    nc = parsikit.NationalCode(national_code_raw)

    # ثبت مصئون با اطلاعات ماسک‌شده
    logger.info(
        "پردازش پرداخت کاربر (کود شناسایی: %s) با کارت: %s (%s)",
        nc.masked,
        card.masked,
        card.bank["name"] if card.bank else "نامشخص",
    )
```

---

## ۳. مدیریت مصئون استثنائات

تمامی پیام‌های خطای استثنائات (`InvalidCardNumberError`, `InvalidNationalCodeError`, `InvalidMobileError`, `InvalidShebaError`, `InvalidPlateError`) به‌گونه‌ی پیش‌فرض پالایش شده‌اند و در ورودی‌های کوتاه یا ناقص ماسک کامل اعمال می‌کنند تا دیتای خام در ردگیری خطاها (Stack Traces) ظاهر نشود.

> **محدوده‌ی کاربرد و اعتبارسنجی:** توابع `mask_*` و `.masked` برای پنهان‌سازی در لاگ و نمایش اند و جایگزین رمزنگاری نیستند. هم‌چنان `mask_card()` ساختار ۱۶ رقمی (نه چک‌سام Luhn)، `mask_national_code()` ساختار ۸ تا ۱۰ رقمی (نه چک‌سام ۱۱) و `mask_email()` ساختار بخش محلی/دامنه (نه تمام RFC 5322) را بررسی می‌کنند و بر روی دامنه‌های نامعتبر یا کاراکترهای کنترلی مقدار `"***@***"` برمی‌گردانند؛ برای اعتبارسنجی دقیق از `BankCard`، `NationalCode` یا توابع `is_valid_*` کار بگیرید.

```python
import parsikit

try:
    card = parsikit.BankCard("6037991122339999")
except parsikit.InvalidCardNumberError as exc:
    # پیام استثنا حاوی ارقام محرمانه کارت نیست
    logger.warning("خطا در پرداخت: %s", exc)
```
