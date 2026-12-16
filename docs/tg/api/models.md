# Маълумотномаи моделҳои объекти нигаронидашуда (`parsikit.models`)

Моделҳои сохторёфтаи маълумотӣ (Value Objects), ки ҳангоми сохта шудан маълумотро санҷида, хусусиятҳои иловагиро дастрас мегардонанд:
- **Мураттабсозӣ ва муқоиса**: воридшавӣ аз `StringLikeMixin` бо амалгарҳои `<, <=, >, >=` ва имкони ҷобаҷокунии мустақим бо `sorted()`.
- **Ҳолати `strict=False`**: бозгашти бехатари `.formatted` ва `.masked` дар вуруди нопурра бидуни хатои ғайричашмдошт ва бидуни ифшои рақамҳои хом (ниқоббандии пурраи эҳтиёткорона барои вуруди кӯтоҳ ё нодуруст).
- **Ҳифзи маълумоти маҳрам**: ниқоббандии эҳтиёткорона дар паёмҳои истисно (нигоҳдории канорҳо танҳо дар қолабҳои комил ё Шебои камаш 20-аломата, ва ниқоббандии пурра барои вуруди кӯтоҳ/нодуруст ва рақамҳои нақлиёт).

---

## 1. `NationalCode(code: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (қолаби стандартӣ: `'001-012345-8'`)
- `.masked: str` (ниқобпӯшшуда: `'001-****45-8'`)
- `.location: dict | None` (`{"province": ..., "city": ...}`)
- Истисно: `InvalidNationalCodeError`

---

## 2. `MobileNumber(phone: str, strict: bool = True)`
- `.is_valid: bool`
- `.to_national() -> str` (масалан: `'09123456789'`)
- `.to_international() -> str` (масалан: `'+989123456789'`)
- `.masked: str` (масалан: `'0912***6789'`)
- `.operator: str | None` (номи ширкати мобилӣ, масалан: `'MCI'`)
- Истисно: `InvalidMobileError`

---

## 3. `BankCard(card: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (чор рақамӣ бо хатча: `'6037-9911-2233-4455'`)
- `.masked: str` (масалан: `'6037-99**-****-4455'`)
- `.bank: BankDetails | None` (номи бонки содиркунанда)
- Истисно: `InvalidCardNumberError`

---

## 4. `Sheba(sheba: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (қолаби фосиладор бо 4 рамз)
- `.bank: BankDetails | None`
- `.account_number: str`
- Истисно: `InvalidShebaError`

---

## 5. `VehiclePlate(plate: str, strict: bool = True)`
- `.is_valid: bool`
- `.formatted: str` (масалан: `'۱۲ ب ۳۴۵ - ایران ۶۸'`)
- `.category: str` (шахсӣ, таксӣ, давлатӣ)
- `.province: str`
- `.province_code: str`
- `.details: PlateDetails | None`
- Истисно: `InvalidPlateError`

---

## 6. `FixedLine(phone: str, strict: bool = True)`
- `.is_valid: bool`
- `.to_national() -> str` (масалан: `'02188888888'`)
- `.to_international() -> str` (масалан: `'+982188888888'`)
- `.area_code: str` (масалан: `'021'`)
- `.province: str | None`
- Истисно: `ValidationError`

---

## 7. `PersianText(text: str)`
- `.raw: str`
- `.standardize(strip_diacritics_opt: bool = False, preserve_arabic: bool = False) -> PersianText`
- `.beautify() -> PersianText`
- `.strip_diacritics() -> PersianText`
- `.correct_layout() -> PersianText`
- `.extract_mobiles() -> list[str]`
- `.extract_national_codes() -> list[str]`
- `.to_number() -> int`
