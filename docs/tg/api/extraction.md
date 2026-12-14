# `parsikit.extraction` — Истихроҷгари универсалии додаҳои Эрон

Модули `parsikit.extraction` матнҳои омехтаи форсӣ, арабӣ ва англисиро барои дарёфт ва истихроҷи шиносаҳои эронӣ таҳлил намуда, мустақиман аз функсияҳои `parsikit.validators` ва ниқоббандии `parsikit.text` истифода мебарад.

---

## Навъҳои маълумоти дастгиришаванда (`IranianEntityType`)

| Навъ | Тавсиф | Механизми санҷиш |
|---|---|---|
| `"mobile"` | Рақамҳои телефони мобилӣ (`09...`, `+989...`) | `is_valid_mobile` |
| `"landline"` | Телефонҳои собит бо рамзи минтақа (`021...`) | `is_valid_landline` |
| `"national_code"` | Рамзи миллии 10-рақама | `is_valid_national_code` |
| `"corporate_id"` | Шиносаи миллии 11-рақамаи шахсони ҳуқуқӣ | `is_valid_corporate_id` |
| `"bank_card"` | Кортҳои бонкии 16-рақама бо санҷиши Лун | `is_valid_card_number` |
| `"sheba"` | Суратҳисоби IBAN / Шебои 26-аломата (`IR...`) | `is_valid_sheba` |
| `"postal_code"` | Индекси почтавии 10-рақама | `is_valid_postal_code` |
| `"vehicle_plate"` | Рақами давлатии нақлиёт | `parse_plate` |
| `"bill"` | Шиносаи қабз ва пардохт | `is_valid_bill_and_payment` |

---

## Намунаи истифода

```python
from parsikit.extraction import extract_iranian_data

matches = extract_iranian_data(
    text,
    types=None,
    include_invalid=False,
    deduplicate=True,
    mask=False,
)
```

---

## Майдонҳои `ExtractedMatch`

- `type`: Номи навъи шиноса
- `raw_value`: Қисми дақиқи матни аслӣ (`text[start:end]`)
- `normalized_value`: Қимати стандартшуда бо рақамҳои лотинӣ
- `start` ва `end`: Индекси дақиқи оғоз ва анҷом дар матни аслӣ
- `is_valid`: Натиҷаи санҷиши сохторӣ ва математикӣ
- `validation_errors`: Рӯйхати хатогиҳо дар сурати нодуруст будан
- `masked_value`: Қимати ниқобшуда ҳангоми `mask=True`
- `metadata`: Маълумоти иловагӣ (бонк, оператор, вилоят)

---

## Амният ва пешгирии ҳампӯшонӣ

- **Набудани сабти худкор дар лог:** Маълумоти ҳассос ба таври худкор дар логҳои система сабт намегардад.
- **Пешгирии хатогии зерсатрҳо:** Рақамҳои дохилии корт ё суратҳисоби Шебо ҳамчун рамзи миллии 10-рақама истихроҷ намешаванд.
