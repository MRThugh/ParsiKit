# `parsikit.calendar` — موتور تقویم ماژولار چندکشوری

بخش `parsikit.calendar` در نگارش **ParsiKit v3.3.3** اضافه شده است و یک زیرساخت خالص پایتونی بدون وابستگی‌های بیرونی برای تقویم‌های منطقه ارائه می‌نماید. این سیستم محاسبات نجومی، پروفایل کشورها، قواعد تکرار رویدادها، اصلاحیه‌های رسمی سالانه، نمایه‌سازی $O(1)$ و بومی‌سازی را کاملاً از هم تفکیک می‌کند.

---

## پروفایل‌های رسمی کشورها

| کشور | کود ISO | تقویم رسمی | زبان پیش‌فرض | آغاز هفته | رخصتی پایان هفته |
|---|---|---|---|---|---|
| **افغانستان** | `AF` | `afghan_solar_hijri` | `fa-AF` (پشتیبانی از `ps-AF`) | شنبه (`5`) | جمعه (`4`) |
| **ایران** | `IR` | `iranian_solar_hijri` | `fa-IR` | شنبه (`5`) | جمعه (`4`) |
| **تاجیکستان** | `TJ` | `gregorian` | `tg-TJ` | دوشنبه (`0`) | شنبه و یکشنبه (`5, 6`) |

---

## ایجاد و تنظیم `CalendarEngine`

```python
from parsikit.calendar import CalendarEngine

af = CalendarEngine("AF")
af_kabul = CalendarEngine("AF", locale="ps-AF", afghan_mode="kabul_astronomical")
ir = CalendarEngine("IR")
tj = CalendarEngine("TJ")
```

### پارامترهای ورودی
- `country`: کود کشور (`"AF"`, `"IR"`, `"TJ"`). برای کود نامعتبر `InvalidCountryError` صادر می‌گردد.
- `locale`: زبان نمایش (`"en"`, `"fa-AF"`, `"ps-AF"`, `"fa-IR"`, `"tg-TJ"`).
- `afghan_mode`: روش سنجش آغاز سال هجری شمسی در افغانستان (`"standard"`، `"kabul_astronomical"` مطابق با نصف‌النهار کابل `69.1833° E`، یا `"arithmetic_33"`).
- `lunar_method`: روش برآورد تقویم قمری (`"tabular_civil"` یا `"tabular_kuwaiti"`) برای مناسبت‌هایی که هنوز اعلام رسمی برای آن‌ها ثبت نگردیده است.

---

## متدهای کلیدی

- **تبدیل و اعتبارسنجی تاریخ:** `today()`، `to_gregorian()`، `from_gregorian()`، `convert_date()`، `is_valid_date()`، `is_leap_year()`
- **فراداده و قالب‌بندی:** `get_weekday()`، `get_month_info()`، `get_year_info()`، `format_date()`
- **جستجوی مناسبت‌ها و رخصتی‌ها:** `get_day_summary(..., include_estimated=False)`، `get_events(..., include_estimated=False)`، `get_year_events()`، `get_holidays(..., include_estimated=False)`، `get_events_by_category()`
- **روزهای کاری و جدول ماهانه:** `is_holiday(..., include_estimated=False)`، `is_non_working_day(..., include_estimated=False)`، `count_workdays(..., include_estimated=False)`، `get_upcoming_events(..., include_estimated=False)`، `get_month(..., include_estimated=False)`، `get_month_grid(..., include_estimated=False)`، `get_week(..., include_estimated=False)`
- **اعتبارسنجی دیتاست:** `validate_datasets(raise_on_error=False)`

---

## دقت نجومی، سطح اعتبار، منطقه زمانی و اولویت قواعد

1. **محاسبه `today()` بر بنیاد منطقه زمانی کشور:** متد `CalendarEngine.today()` زمان حال جهانی را به منطقه زمانی رسمی همان کشور (`Asia/Kabul`، `Asia/Tehran`، `Asia/Dushanbe`) با پشتیبان قطعی تفاضل UTC تبدیل می‌کند و وابسته به ساعت محلی سرور نیست.
2. **توضیح حالت‌های تقویم افغانستان و ایران:** حالت `standard` یک قراردادی فنی هم‌راستا با CLDR/ICU (اعتدال بهاری در `52.5° E` برای `۱۲۵۰–۱۵۵۰` هجری شمسی و بورکوفسکی در بیرون آن) است و به عنوان فرمان انحصاری دولتی ادعا نمی‌شود. حالت `kabul_astronomical` اعتدال بهاری را در نصف‌النهار کابل (`69.1833° E`) می‌سنجد و در سال‌های مرزی مانند `۱۳۷۵`، `۱۳۷۹` و `۱۴۰۸ هجری شمسی` یک روز با `standard` تفاوت دارد؛ حالت `arithmetic_33` نیز چرخه ۳۳‌ساله با مبنای `۹۷۹` است که در `۱۵۰۳` با `standard` متفاوت است. در ایران بازه `۱۳۰۰–۱۵۰۰` با جدول دانشگاه تهران تطبیق داده شده و بازه‌های `۱۱۷۸–۱۲۴۹` و `۱۵۵۱–۱۶۳۳` از الگوریتم بورکوفسکی (۱۹۹۶) کار می‌گیرند.
3. **تفکیک مناسبت‌های قطعی و تخمینی (`include_estimated`):** محاسبات ریاضی تقویم هجری قمری هیچ‌گاه برچسب `official` نمی‌گیرند و با وضعیت `estimated` یا `provisional` ثبت می‌شوند. در حالت پیش‌فرض (`include_estimated=False`)، متدهای رخصتی و روز کاری (`is_holiday()`، `is_non_working_day()`، `count_workdays()`، `get_holidays()` و فیلترهای رخصتی) تنها مناسبت‌های تأییدشده (`official` یا `calculated`) را رخصتی حساب می‌کنند، در حالی که `get_events()` خام همچنان مناسبت‌های تخمینی را نمایش می‌دهد.
4. **اولویت روز کاری و تاریخ اعتبار قانونی در تاجیکستان:** اولویت تعیین روز غیرکاری عبارت است از: (۱) جابجایی روز کاری، (۲) رخصتی انتقالی، (۳) رخصتی هفته، (۴) رخصتی رسمی غیرکاری، (۵) رخصتی تخمینی در صورت `include_estimated=True`. در تاجیکستان `effective_from` سال نخستین اجرای قانونی مناسبت است (مثلاً ۱۱ جنوری از `۲۰۲۶`، ۲۱ اپریل از `۲۰۲۶` و ۷ جون از `۲۰۲۷`) و انتقال روزهای کاری (`workdays.json`) فهرست `get_holidays()` را تغییر نمی‌دهد.
