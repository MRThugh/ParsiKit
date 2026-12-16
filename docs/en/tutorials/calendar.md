# Tutorial: Multi-Country Calendar Engine & Data Extraction (v3.3.4)

This tutorial walks through ParsiKit v3.3.4's **Modular Calendar Engine** (`IR`, `AF`, `TJ`) and **Universal Iranian Data Extractor**.

---

## 1. Working Across Iran, Afghanistan, and Tajikistan

Each country uses its own civil calendar system, locale conventions, weekend rules, and holiday datasets:

```python
from parsikit import CalendarEngine

ir = CalendarEngine("IR")  # Iranian Solar Hijri, fa-IR, Sat-Fri week
af = CalendarEngine("AF")  # Afghan Solar Hijri, fa-AF, Sat-Fri week
tj = CalendarEngine("TJ")  # Gregorian civil calendar, tg-TJ, Mon-Sun week

print(ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))  # ۰۱ فروردین ۱۴۰۴
print(af.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))  # ۰۱ حمل ۱۴۰۴
print(tj.format_date(2025, 3, 21, pattern="DD MMMM YYYY")) # 21 март 2025
```

You can also switch Afghanistan's Pashto locale (`ps-AF`) or Kabul meridian astronomy:

```python
af_kabul = CalendarEngine("AF", locale="ps-AF", afghan_mode="kabul_astronomical")
print(af_kabul.to_gregorian(1408, 1, 1))  # 2029-03-21 (Kabul sunset/noon transition)
```

---

## 2. Holidays, Workdays & Month Grids

```python
# Check working vs non-working holidays cleanly
print("IR 1404-01-01 non-working:", ir.is_non_working_day(1404, 1, 1))  # True
print("TJ 2026-11-16 holiday:", tj.is_holiday(2026, 11, 16))           # True (President's Day)
print("TJ 2026-11-16 non-working:", tj.is_non_working_day(2026, 11, 16)) # False (working holiday)

# Annual rest-day swaps in Tajikistan (2026 Resolution: Jan 2 rest <-> Jan 10 workday)
print("TJ 2026-01-02 (Fri) non-working:", tj.is_non_working_day(2026, 1, 2))   # True
print("TJ 2026-01-10 (Sat) non-working:", tj.is_non_working_day(2026, 1, 10))  # False (working day)

# Explicit cross-calendar conversion (Tajikistan civil calendar is Gregorian)
print("2025-03-21 in Solar Hijri:", tj.convert_date(2025, 3, 21, "iranian_solar_hijri"))

# Confirmed vs. estimated lunar holidays (IR 1405-12-19 is estimated 2nd Eid al-Fitr)
print("IR 1405-04-03 official holiday:", ir.is_holiday(1405, 4, 3))                        # True (Tasua)
print("IR 1405-12-19 confirmed holiday:", ir.is_holiday(1405, 12, 19))                    # False (estimated)
print("IR 1405-12-19 with estimates:", ir.is_holiday(1405, 12, 19, include_estimated=True)) # True

# Count business days in Farvardin 1404
workdays = ir.count_workdays((1404, 1, 1), (1404, 1, 31))
print("Business days in Farvardin 1404:", workdays)

# Country-aligned month grid
grid = tj.get_month_grid(2025, 3)
print([h.short_name for h in grid.weekday_headers])  # ['Дш', 'Сш', 'Чш', 'Пш', 'Ҷм', 'Шб', 'Яш']
```

---

## 3. Extracting Structured Data from Unstructured Persian Text

```python
from parsikit import extract_iranian_data

text = "مشتری: موبایل ۰۹۱۲۳۴۵۶۷۸۹، کارت ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵ و شبا IR062960000000100324200001"
matches = extract_iranian_data(text, mask=True)

for item in matches:
    assert text[item.start:item.end] == item.raw_value
    print(item.type, item.normalized_value, item.masked_value)
```
