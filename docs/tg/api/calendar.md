# `parsikit.calendar` — Муҳаррики модулии тақвими бисёркишварӣ

Зерсистемаи `parsikit.calendar` дар версияи **ParsiKit v3.3.3** муаррифӣ шудааст ва як зерсохтори холиси Python бидуни вобастагиҳои беруна барои тақвимҳои минтақавӣ мебошад. Ин меъморӣ риёзиёти тақвимӣ, профилҳои кишварҳо, қоидаҳои такроршавӣ, ислоҳияҳои расмии солона, ҷустуҷӯи индексии $O(1)$ ва маҳаллисозиро аз ҳам ҷудо мекунад.

---

## Профилҳои расмии кишварҳо

| Кишвар | Рамзи ISO | Тақвими шаҳрвандӣ | Забони пешфарз | Оғози ҳафта | Рӯзҳои истироҳат |
|---|---|---|---|---|---|
| **Тоҷикистон** | `TJ` | `gregorian` | `tg-TJ` | Душанбе (`0`) | Шанбе ва Якшанбе (`5, 6`) |
| **Эрон** | `IR` | `iranian_solar_hijri` | `fa-IR` | Шанбе (`5`) | Ҷумъа (`4`) |
| **Афғонистон** | `AF` | `afghan_solar_hijri` | `fa-AF` (`ps-AF` дастгирӣ мешавад) | Шанбе (`5`) | Ҷумъа (`4`) |

---

## Сохтан ва танзими `CalendarEngine`

```python
from parsikit.calendar import CalendarEngine

tj = CalendarEngine("TJ")
ir = CalendarEngine("IR")
af_kabul = CalendarEngine("AF", locale="ps-AF", afghan_mode="kabul_astronomical")
```

### Параметрҳои созанда
- `country`: Рамзи кишвар (`"TJ"`, `"IR"`, `"AF"`). Дар сурати нодурустӣ `InvalidCountryError` ба миён меояд.
- `locale`: Забони намоиш (`"en"`, `"tg-TJ"`, `"fa-IR"`, `"fa-AF"`, `"ps-AF"`).
- `afghan_mode`: Усули ҳисоб барои Афғонистон (`"standard"`, `"kabul_astronomical"` ё `"arithmetic_33"`).
- `lunar_method`: Усули тахминии тақвими қамарӣ (`"tabular_civil"` ё `"tabular_kuwaiti"`).

---

## Методҳои асосӣ

- **Табдил ва санҷиши сана:** `today()`, `to_gregorian()`, `from_gregorian()`, `convert_date()`, `is_valid_date()`, `is_leap_year()`
- **Метамаълумот ва қолаббандӣ:** `get_weekday()`, `get_month_info()`, `get_year_info()`, `format_date()`
- **Ҷустуҷӯи рӯйдодҳо ва идҳо:** `get_day_summary(..., include_estimated=False)`, `get_events(..., include_estimated=False)`, `get_year_events()`, `get_holidays(..., include_estimated=False)`, `get_events_by_category()`
- **Рӯзҳои корӣ ва ҷадвали моҳона:** `is_holiday(..., include_estimated=False)`, `is_non_working_day(..., include_estimated=False)`, `count_workdays(..., include_estimated=False)`, `get_upcoming_events(..., include_estimated=False)`, `get_month(..., include_estimated=False)`, `get_month_grid(..., include_estimated=False)`, `get_week(..., include_estimated=False)`
- **Санҷиши махзани додаҳо:** `validate_datasets(raise_on_error=False)`

---

## Дақиқӣ, эътимоднокӣ, минтақаи вақт ва авлавият

1. **Идҳои расмӣ, рӯзҳои ғайрикорӣ ва соли эътибори қонунӣ (`TJ`):** Мутобиқи Қонуни Ҷумҳурии Тоҷикистон «Дар бораи рӯзҳои ид» (бо тағйиру иловаҳо), идҳои моддаи 2 ба монанди Иди Сада (30 январ), Тиргон (1 июл), Меҳргон (15 октябр), 1 май ва Рӯзи Президент (16 ноябр) иди расмӣ (`is_public_holiday=True`), вале рӯзи корӣ (`is_non_working_day=False`) мебошанд; танҳо 9 иди моддаи 3 рӯзҳои ғайрикорӣ ҳастанд. Майдони `effective_from` **аввалин соли эътибори қонунии баргузории солонаро** нишон медиҳад, на соли қабули қонунро агар сана аллакай гузашта бошад (масалан, 11 январ аз соли `2026`, 21 апрел аз `2026`, 7 июн Рӯзи амнияти озуқаворӣ аз `2027`).
2. **Интиқоли рӯзҳои истироҳат ва авлавият (`workdays.json`):** Тартиби авлавияти рӯзи ғайрикорӣ чунин аст: (1) рӯзи кории таъйиншуда, (2) рӯзи истироҳати интиқолшуда (масалан `2026-01-02` ↔ `2026-01-10` ва `2026-03-27` ↔ `2026-03-14`), (3) истироҳати ҳафта, (4) иди ғайрикории тасдиқшуда, (5) иди ғайрикории тахминӣ танҳо бо `include_estimated=True`.
3. **Тафсири идҳои тахминӣ (`include_estimated=False`):** Идҳои қамарии бидуни тасдиқи расмӣ мақоми `estimated` доранд. Бо пешфарз (`include_estimated=False`), `is_holiday()`, `is_non_working_day()`, `count_workdays()`, `get_holidays()` ва намудҳои моҳ/ҳафта танҳо идҳои тасдиқшударо ба ҳисоб мегиранд; `get_events()` бошад рӯйдодҳои тахминиро бо мақоми аслиашон нигоҳ медорад.
4. **`today()` ва дақиқии Эрону Афғонистон:** `today()` вақти расмии кишварро (`Asia/Dushanbe` `+05:00`, `Asia/Tehran` `+03:30`, `Asia/Kabul` `+04:30`) истифода мебарад. Дар Эрон давраи `1300–1500 SH` бо ҷадвали Донишгоҳи Теҳрон санҷида шудааст, `1250–1550 SH` мустақиман эътидоли баҳориро ҳисоб мекунад ва `1178–1249` / `1551–1633 SH` ба Борковский (1996) такя мекунад. Дар Афғонистон усулҳои `standard`, `kabul_astronomical` (`69.1833° E`, тафовут дар `1375`, `1379`, `1408 SH`) ва `arithmetic_33` (фарқ дар `1503 SH`) ба таври ошкоро тавсиф шудаанд.
