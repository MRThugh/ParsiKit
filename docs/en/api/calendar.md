# `parsikit.calendar` — Modular Multi-Country Calendar Engine

`parsikit.calendar` is a pure Python, zero-dependency calendar subsystem introduced in **ParsiKit v3.3.3**. It separates calendar mathematics, country civil conventions, event recurrence rules, official yearly overrides, O(1) indexed queries, and five-locale formatting into distinct, extensible layers.

---

## Supported Country Profiles

| Country | ISO Code | Primary Civil Calendar | Default Locale | Week Start | Official Weekend |
|---|---|---|---|---|---|
| **Iran** | `IR` | `iranian_solar_hijri` | `fa-IR` | Saturday (`5`) | Friday (`4`) |
| **Afghanistan** | `AF` | `afghan_solar_hijri` | `fa-AF` (`ps-AF` supported) | Saturday (`5`) | Friday (`4`) |
| **Tajikistan** | `TJ` | `gregorian` | `tg-TJ` | Monday (`0`) | Saturday & Sunday (`5, 6`) |

---

## `CalendarEngine` Initialization

```python
from parsikit.calendar import CalendarEngine

ir = CalendarEngine("IR")
af_kabul = CalendarEngine("AF", locale="ps-AF", afghan_mode="kabul_astronomical")
tj = CalendarEngine("TJ")
```

### Constructor Parameters
- `country: str = "IR"` — ISO 3166-1 alpha-2 country code (`"IR"`, `"AF"`, `"TJ"`). Raises `InvalidCountryError` for unsupported codes.
- `locale: str | None = None` — Override display locale (`"en"`, `"fa-IR"`, `"fa-AF"`, `"ps-AF"`, `"tg-TJ"`). Raises `InvalidLocaleError` if invalid.
- `afghan_mode: Literal["standard", "kabul_astronomical", "arithmetic_33"] = "standard"` — Controls year-boundary computation for Afghanistan. `"kabul_astronomical"` evaluates the March vernal equinox at Kabul solar noon (`69.1833° E`), shifting boundary years such as `1408 SH` (`2029-03-21` vs `2029-03-20` in Tehran).
- `lunar_method: Literal["tabular_civil", "tabular_kuwaiti"] = "tabular_civil"` — Tabular lunar estimator used strictly as a provisional fallback when no official override exists.

---

## Key Methods

- **Conversions & Validation:** `today()`, `to_gregorian(y, m, d)`, `from_gregorian(date)`, `convert_date(y, m, d, target_calendar)`, `is_valid_date(y, m, d)`, `is_leap_year(y)`
- **Calendar Metadata & Formatting:** `get_weekday(y, m, d)`, `get_month_info(y, m)`, `get_year_info(y)`, `format_date(y, m, d, pattern=...)`
- **Event & Holiday Queries:** `get_day_summary(y, m, d, include_estimated=False)`, `get_events(y, m=None, d=None, category=..., holidays_only=..., non_working_only=..., status=..., include_estimated=False)`, `get_year_events(y)`, `get_holidays(y, m=None, include_estimated=False)`, `get_events_by_category(y, category)`
- **Scheduling & Grids:** `is_holiday(y, m, d, include_estimated=False)`, `is_non_working_day(y, m, d, include_weekends=True, include_estimated=False)`, `count_workdays(start, end, include_estimated=False)`, `get_upcoming_events(from_date=None, days=30, holidays_only=False, include_estimated=False)`, `get_month(y, m, include_estimated=False)`, `get_month_grid(y, m, include_estimated=False)`, `get_week(y, m, d, include_estimated=False)`
- **Dataset Integrity:** `validate_datasets(raise_on_error=False)`

---

## Accuracy, Confidence Semantics, Timezones & Precedence

1. **Timezone-Aware `today()`:** `CalendarEngine.today()` evaluates the current UTC instant in each country's configured timezone (`Asia/Tehran` `+03:30`, `Asia/Kabul` `+04:30`, `Asia/Dushanbe` `+05:00`) via `zoneinfo` with deterministic fixed-UTC-offset fallbacks if host timezone data is unavailable—never the host machine's local timezone.
2. **Iranian Astronomical & Borkowski Windows:** Official University of Tehran (`calendar.ut.ac.ir`) cross-validation covers `1300–1500 SH`. Direct Meeus Ch. 27 vernal equinox evaluation at Tehran (`52.5° E`) spans `1250–1550 SH` (noting secular `ΔT` sensitivity near noon such as `1503 SH / 2124 CE`). Outside `1250–1550 SH`, Borkowski (1996) arithmetic calculation covers `1178–1249 SH` and `1551–1633 SH` (with `ΔT` sensitivity around `1602 SH`) and long-range approximation beyond `1178–1633 SH`.
3. **Afghan Mode Conventions:** `standard` (default) follows common post-1957 technical/CLDR conventions (`52.5° E` direct equinox across `1250–1550 SH`, Borkowski outside); `kabul_astronomical` evaluates the equinox at Kabul (`69.1833° E`), diverging by 1 day on `1375`, `1379`, and `1408 SH`; `arithmetic_33` uses the 33-year arithmetic cycle anchored at `979 SH` (matching `standard` across `1178–1633 SH` except `1503 SH`).
4. **Estimated vs. Confirmed Holiday Confidence (`include_estimated`):** Pure mathematical Islamic lunar calculations never emit `status=EventStatus.OFFICIAL`; unconfirmed events carry `EventStatus.ESTIMATED` or `EventStatus.PROVISIONAL`. By default (`include_estimated=False`), holiday/non-working queries (`is_holiday()`, `is_non_working_day()`, `count_workdays()`, `get_holidays()`, `get_day_summary()`, `get_month()`, `get_month_grid()`, `get_week()`, and `get_events(..., holidays_only=True | non_working_only=True)`) treat only confirmed (`OFFICIAL` or deterministic solar `CALCULATED`) events as holidays/non-working days, while raw `get_events()` and `DaySummary.events` still expose estimated occurrences with their status.
5. **Non-Working-Day & Override Precedence:** Event resolution uses `yearly_override` > `country_override` > base rule. Non-working status uses strict precedence: (1) explicit working-day override, (2) explicit rest-day override, (3) country weekend, (4) confirmed non-working holiday, (5) optional estimated non-working holiday when `include_estimated=True`.
6. **Tajikistan Legal Effective Dates & Workday Transfers (`TJ`):** Article 2 working public holidays (including Sada on Jan 30, Tirgon on Jul 1, Mehrgon on Oct 15, May 1, and Nov 16) are strictly separated from the 9 Article 3 non-working holidays. Each statute-introduced observance sets `effective_from` to the **first legally valid calendar year of occurrence** rather than an enactment year whose date had already passed (e.g., Jan 11 Antimonopoly Day `2026`, Apr 21 Innovation & Digital Technologies Day `2026`, Jun 7 Food Security Day `2027`). Annual rest-day swaps (`workdays.json`, e.g., `2026-01-02` ↔ `2026-01-10` and `2026-03-27` ↔ `2026-03-14`) update non-working status without altering `get_holidays()`. Tajikistan uses Gregorian as its sole civil calendar (`secondary_calendar_system=None`).
