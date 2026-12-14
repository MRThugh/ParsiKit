# آموزش کاربردی موتور تقویم چندکشوری و استخراج داده‌ها (v3.3.3)

در این آموزش با استفاده عملی از **موتور تقویم ماژولار** (`IR`، `AF`، `TJ`) و **استخراج‌گر جامع داده‌های ایرانی** در پارسی‌کیت ۳.۳.۳ آشنا می‌شوید.

---

## ۱. کار هم‌زمان با تقویم ایران، افغانستان و تاجیکستان

```python
from parsikit import CalendarEngine

ir = CalendarEngine("IR")  # هجری شمسی ایران، شروع هفته شنبه
af = CalendarEngine("AF")  # هجری شمسی افغانستان، شروع هفته شنبه
tj = CalendarEngine("TJ")  # تقویم میلادی تاجیکستان، شروع هفته دوشنبه

print(ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))  # ۰۱ فروردین ۱۴۰۴
print(af.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))  # ۰۱ حمل ۱۴۰۴
print(tj.format_date(2025, 3, 21, pattern="DD MMMM YYYY")) # 21 март 2025
```

برای محاسبه دقیق تحویل سال به وقت کابل در افغانستان می‌توانید `afghan_mode="kabul_astronomical"` را فعال کنید:

```python
af_kabul = CalendarEngine("AF", locale="ps-AF", afghan_mode="kabul_astronomical")
print(af_kabul.to_gregorian(1408, 1, 1))  # 2029-03-21
```

---

## ۲. تعطیلات رسمی، روزهای کاری و جدول ماهانه

```python
# تفکیک تعطیلی رسمی از روز غیرکاری و انتقال روز کاری در تاجیکستان
print("تعطیلی رسمی روز رئیس‌جمهور:", tj.is_holiday(2026, 11, 16))       # True
print("روز غیرکاری روز رئیس‌جمهور:", tj.is_non_working_day(2026, 11, 16)) # False
print("جمعه ۲۰۲۶-۰۱-۰۲ غیرکاری:", tj.is_non_working_day(2026, 1, 2))      # True
print("شنبه ۲۰۲۶-۰۱-۱۰ غیرکاری:", tj.is_non_working_day(2026, 1, 10))     # False

# تفکیک تعطیلی قطعی از برآوردی (۱۹ اسفند ۱۴۰۵ عید فطر دوم با وضعیت برآوردی است)
print("تاسوعا ۱۴۰۵ (قطعی):", ir.is_holiday(1405, 4, 3))                              # True
print("۱۹ اسفند ۱۴۰۵ (پیش‌فرض):", ir.is_holiday(1405, 12, 19))                        # False
print("۱۹ اسفند ۱۴۰۵ (با برآوردها):", ir.is_holiday(1405, 12, 19, include_estimated=True)) # True

# تاریخ امروز بر اساس منطقه زمانی رسمی هر کشور (Asia/Tehran, Asia/Kabul, Asia/Dushanbe)
print("امروز در ایران:", ir.today())

# شمارش روزهای کاری فروردین ۱۴۰۴ در ایران
workdays = ir.count_workdays((1404, 1, 1), (1404, 1, 31))
print("روزهای کاری فروردین ۱۴۰۴:", workdays)

# دریافت گرید هفتگی ماه
grid = ir.get_month_grid(1404, 1)
print([h.short_name for h in grid.weekday_headers])
```

---

## ۳. استخراج داده‌های ایرانی از متن خام

```python
from parsikit import extract_iranian_data

text = "تماس: ۰۹۱۲۳۴۵۶۷۸۹، کارت ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵ و شبا IR062960000000100324200001"
for match in extract_iranian_data(text, mask=True):
    assert text[match.start:match.end] == match.raw_value
    print(match.type, match.normalized_value, match.masked_value)
```
