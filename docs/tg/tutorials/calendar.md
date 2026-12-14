# Дарси амалӣ: Муҳаррики тақвими бисёркишварӣ ва истихроҷи додаҳо (v3.3.3)

Дар ин дастур шумо тарзи истифодаи **Муҳаррики модулии тақвим** (`TJ`, `IR`, `AF`) ва **Истихроҷгари додаҳои Эрон**-ро дар ParsiKit v3.3.3 меомӯзед.

---

## 1. Кор бо тақвимҳои Тоҷикистон, Эрон ва Афғонистон

```python
from parsikit import CalendarEngine

tj = CalendarEngine("TJ")  # Тақвими милодии Тоҷикистон, оғози ҳафта Душанбе
ir = CalendarEngine("IR")  # Ҳиҷрии шамсии Эрон, оғози ҳафта Шанбе
af = CalendarEngine("AF")  # Ҳиҷрии шамсии Афғонистон, оғози ҳафта Шанбе

print(tj.format_date(2025, 3, 21, pattern="DD MMMM YYYY")) # 21 март 2025
print(ir.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))  # ۰۱ فروردین ۱۴۰۴
print(af.format_date(1404, 1, 1, pattern="DD MMMM YYYY"))  # ۰۱ حمل ۱۴۰۴
```

---

## 2. Идҳои расмӣ, рӯзҳои корӣ ва ҷадвали моҳона

```python
# Идҳои Наврӯз (21-24 март) дар Тоҷикистон рӯзҳои ғайрикорӣ мебошанд
print("21 март ғайрикорӣ:", tj.is_non_working_day(2025, 3, 21)) # True

# Иди Сада (30 январ) ва Рӯзи Президент (16 ноябр) идҳои расмӣ, вале рӯзҳои корӣ мебошанд
print("2026-01-30 Иди Сада:", tj.is_holiday(2026, 1, 30))              # True
print("2026-11-16 ид:", tj.is_holiday(2026, 11, 16))                  # True
print("2026-11-16 ғайрикорӣ:", tj.is_non_working_day(2026, 11, 16))    # False

# Интиқоли рӯзҳои истироҳат дар соли 2026 (2 январ истироҳат <-> 10 январ корӣ)
print("2026-01-02 ғайрикорӣ:", tj.is_non_working_day(2026, 1, 2))     # True
print("2026-01-10 ғайрикорӣ:", tj.is_non_working_day(2026, 1, 10))    # False

# Идҳои тасдиқшуда нисбат ба тахминӣ (масалан 1405-12-19 дар Эрон мақоми тахминӣ дорад)
print("IR 1405-12-19 (пешфарз):", ir.is_holiday(1405, 12, 19))                          # False
print("IR 1405-12-19 (бо тахмин):", ir.is_holiday(1405, 12, 19, include_estimated=True)) # True

# Табдили ошкорои сана ба ҳиҷрии шамсӣ дар ҳолати зарурӣ
print("2025-03-21 ба ҳиҷрии шамсӣ:", tj.convert_date(2025, 3, 21, "iranian_solar_hijri"))

# Ҷадвали моҳона бо оғози ҳафта аз Душанбе барои Тоҷикистон
grid = tj.get_month_grid(2025, 3)
print([h.short_name for h in grid.weekday_headers])  # ['Дш', 'Сш', 'Чш', 'Пш', 'Ҷм', 'Шб', 'Яш']
```

---

## 3. Истихроҷи додаҳо аз матнҳои омехта

```python
from parsikit import extract_iranian_data

text = "Рақам: ۰۹۱۲۳۴۵۶۷۸۹, корт ۶۰۳۷-۹۹۱۱-۲۲۳۳-۴۴۵۵ ва Шебо IR062960000000100324200001"
for match in extract_iranian_data(text, mask=True):
    assert text[match.start:match.end] == match.raw_value
    print(match.type, match.normalized_value, match.masked_value)
```
