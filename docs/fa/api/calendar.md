# `parsikit.calendar` — موتور تقویم ماژولار چندکشوری

زیرسیستم `parsikit.calendar` در نسخه **ParsiKit v3.3.3** معرفی شده است و یک زیرساخت خالص پایتونی بدون وابستگی خارجی برای تقویم‌های منطقه‌ای ارائه می‌دهد. این معماری محاسبات نجومی، پروفایل کشورها، قواعد تکرار رویدادها، اصلاحیه‌های رسمی سالانه، ایندکس با سرعت $O(1)$ و بومی‌سازی را کاملاً از هم جدا می‌کند.

---

## پروفایل‌های کشورها

| کشور | کد ISO | تقویم رسمی | زبان پیش‌فرض | شروع هفته | تعطیلی آخر هفته |
|---|---|---|---|---|---|
| **ایران** | `IR` | `iranian_solar_hijri` | `fa-IR` | شنبه (`5`) | جمعه (`4`) |
| **افغانستان** | `AF` | `afghan_solar_hijri` | `fa-AF` (پشتیبانی از `ps-AF`) | شنبه (`5`) | جمعه (`4`) |
| **تاجیکستان** | `TJ` | `gregorian` | `tg-TJ` | دوشنبه (`0`) | شنبه و یکشنبه (`5, 6`) |

---

## ساخت و پیکربندی `CalendarEngine`

```python
from parsikit.calendar import CalendarEngine

ir = CalendarEngine("IR")
af_kabul = CalendarEngine("AF", locale="ps-AF", afghan_mode="kabul_astronomical")
tj = CalendarEngine("TJ")
```

### پارامترهای سازنده
- `country`: کد دوحرفی کشور (`"IR"`, `"AF"`, `"TJ"`). در صورت کد نامعتبر خطای `InvalidCountryError` صادر می‌شود.
- `locale`: زبان خروجی (`"en"`, `"fa-IR"`, `"fa-AF"`, `"ps-AF"`, `"tg-TJ"`).
- `afghan_mode`: حالت محاسبه سال تحویل برای افغانستان (`"standard"`، `"kabul_astronomical"` بر اساس نصف‌النهار کابل `69.1833° E`، یا `"arithmetic_33"`).
- `lunar_method`: روش برآورد تقویم قمری (`"tabular_civil"` یا `"tabular_kuwaiti"`) که فقط برای رویدادهای فاقد اعلام رسمی به کار می‌رود.

---

## متدهای کلیدی

- **تبدیل و اعتبارسنجی تاریخ:** `today()`، `to_gregorian()`، `from_gregorian()`، `convert_date()`، `is_valid_date()`، `is_leap_year()`
- **فراداده و قالب‌بندی:** `get_weekday()`، `get_month_info()`، `get_year_info()`، `format_date()`
- **جستجوی رویدادها و تعطیلات:** `get_day_summary(..., include_estimated=False)`، `get_events(..., include_estimated=False)`، `get_year_events()`، `get_holidays(..., include_estimated=False)`، `get_events_by_category()`
- **روزهای کاری و جدول ماهانه:** `is_holiday(..., include_estimated=False)`، `is_non_working_day(..., include_estimated=False)`، `count_workdays(..., include_estimated=False)`، `get_upcoming_events(..., include_estimated=False)`، `get_month(..., include_estimated=False)`، `get_month_grid(..., include_estimated=False)`، `get_week(..., include_estimated=False)`
- **اعتبارسنجی دیتاست:** `validate_datasets(raise_on_error=False)`

---

## دقت نجومی، سطح اطمینان، منطقه زمانی و اولویت قواعد

1. **تشخیص منطقه زمانی در `today()`:** متد `CalendarEngine.today()` تاریخ روز را بر اساس منطقه زمانی رسمی کشور (`Asia/Tehran`، `Asia/Kabul`، `Asia/Dushanbe`) با جایگزین قطعی اختلاف ساعت از UTC محاسبه می‌کند و به ساعت محلی سیستم میزبان وابسته نیست.
2. **پنجره دقت نجومی ایران و افغانستان:** تطبیق رسمی با مرکز تقویم دانشگاه تهران (`calendar.ut.ac.ir`) برای بازه `۱۳۰۰–۱۵۰۰ هجری شمسی` است. محاسبه مستقیم اعتدال بهاری میوس در نصف‌النهار ایران (`52.5° E`) در بازه `۱۲۵۰–۱۵۵۰` انجام می‌شود (با حساسیت `ΔT` در حوالی `۱۵۰۳`). در بازه‌های `۱۱۷۸–۱۲۴۹` و `۱۵۵۱–۱۶۳۳` از محاسبه بورکوفسکی (۱۹۹۶) استفاده می‌شود (نه انتگرال‌گیری مستقیم نجومی، با حساسیت `ΔT` در حوالی `۱۶۰۲`). در افغانستان حالت `standard` یک قرارداد فنی هم‌راستا با CLDR/ICU است، `kabul_astronomical` بر اساس نصف‌النهار کابل (`69.1833° E`) در سال‌هایی مانند `۱۳۷۵`، `۱۳۷۹` و `۱۴۰۸` یک روز تفاوت دارد و `arithmetic_33` چرخه ۳۳ساله از مبنای `۹۷۹` است (تفاوت با `standard` در `۱۵۰۳`).
3. **تفکیک رویدادهای قطعی و برآوردی (`include_estimated`):** محاسبات ریاضی هجری قمری هرگز برچسب `official` نمی‌گیرند و با وضعیت `estimated` (یا `provisional`) ثبت می‌شوند. به‌صورت پیش‌فرض (`include_estimated=False`)، متدهای تشخیص تعطیلی و روز کاری (`is_holiday()`، `is_non_working_day()`، `count_workdays()`، `get_holidays()` و فیلترهای تعطیلات) تنها رویدادهای تأییدشده (`official` یا `calculated`) را تعطیلی می‌شمارند، در حالی که `get_events()` خام همچنان رویدادهای برآوردی را با وضعیت اصلی‌شان برمی‌گرداند.
4. **اولویت روز کاری و سال شروع قانونی در تاجیکستان:** اولویت روز غیرکاری عبارت است از: (۱) لغو دستی روز کاری، (۲) تعطیل جایگزین/انتقالی، (۳) آخر هفته، (۴) تعطیلی غیرکاری تأییدشده، (۵) تعطیلی غیرکاری برآوردی در صورت `include_estimated=True`. در تاجیکستان، فیلد `effective_from` بیانگر **اولین سال وقوع قانونی** است نه سال تصویب قانون در مواردی که تاریخ مناسبت پیش از تصویب گذشته باشد (مانند ۱۱ ژانویه از `۲۰۲۶`، ۲۱ آوریل از `۲۰۲۶` و ۷ ژوئن روز امنیت غذایی از `۲۰۲۷`). انتقال روزهای کاری (`workdays.json`) و تفکیک `secondary_calendar_system=None` نیز بدون تغییر در `get_holidays()` اعمال می‌شود.
