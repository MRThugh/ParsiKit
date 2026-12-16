# رهنمود عملی موتور تقویم چندکشوری و استخراج داده‌ها (v3.3.4)

در این رهنمود با چگونگی کارکرد **موتور تقویم ماژولار** (`IR`، `AF`، `TJ`) و **استخراج‌گر همه‌جانبه‌ی داده‌های ایرانی** در پارسی‌کیت ۳.۳.۴ آشنا می‌شوید.

---

## ۱. کار هم‌زمان با تقویم افغانستان، ایران و تاجیکستان

```python
from parsikit import CalendarEngine

af = CalendarEngine("AF")  # هجری شمسی افغانستان (دری)
af_ps = CalendarEngine("AF", locale="ps-AF")  # ماه‌های پشتو
ir = CalendarEngine("IR")  # هجری شمسی ایران
tj = CalendarEngine("TJ")  # تقویم میلادی تاجیکستان

print(af.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))    # ۰۱ حمل ۱۴۰۴
print(af_ps.format_date(1404, 1, 1, pattern="DD MMMM YYYY")) # ۰۱ وری ۱۴۰۴
print(ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))    # ۰۱ فروردین ۱۴۰۴
print(tj.format_date(2025, 3, 21, pattern="DD MMMM YYYY"))   # 21 март 2025
```

برای سنجش تحویل سال بر بنیاد وقت کابل در افغانستان، از `afghan_mode="kabul_astronomical"` کار بگیرید:

```python
af_kabul = CalendarEngine("AF", afghan_mode="kabul_astronomical")
print(af_kabul.to_gregorian(1408, 1, 1))  # 2029-03-21
```

---

## ۲. روزهای رخصتی، روزهای کاری و جدول ماهانه

```python
# تاریخ امروز بر بنیاد منطقه زمانی رسمی کشور (Asia/Kabul, Asia/Tehran, Asia/Dushanbe)
print("امروز در افغانستان:", af.today())

# شمارش روزهای کاری ماه حمل ۱۴۰۴ در افغانستان
workdays = af.count_workdays((1404, 1, 1), (1404, 1, 31))
print("روزهای کاری حمل ۱۴۰۴:", workdays)

# انتقال روز کاری تاجیکستان در سال ۲۰۲۶ (شنبه ۱۰ جنوری به جمعه ۲ جنوری)
print("تاجیکستان ۲۰۲۶-۰۱-۱۰ رخصتی است:", tj.is_non_working_day(2026, 1, 10))  # False

# تفکیک رخصتی قطعی از تخمینی (۱۹ حوت ۱۴۰۵ عید فطر دوم در ایران با وضعیت تخمینی است)
print("۱۴۰۵-۱۲-۱۹ (پیش‌فرض):", ir.is_holiday(1405, 12, 19))                         # False
print("۱۴۰۵-۱۲-۱۹ (با تخمین‌ها):", ir.is_holiday(1405, 12, 19, include_estimated=True)) # True

# دریافت رویدادهای رسمی و رخصتی‌ها
holidays = af.get_holidays(1404)
for item in holidays[:5]:
    print(item.date, item.title, item.status.value)
```

---

## ۳. استخراج معلومات ساختاریافته از متن‌های غیرساختاریافته

```python
from parsikit import extract_iranian_data

text = "تماس: ۰۹۱۲۳۴۵۶۷۸۹، کارت ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵ و شبا IR062960000000100324200001"
for match in extract_iranian_data(text, mask=True):
    assert text[match.start:match.end] == match.raw_value
    print(match.type, match.normalized_value, match.masked_value)
```
