# مرجع مدل‌های شیءگرا (`parsikit.models`)

ماژول `parsikit.models` اشیای دامنه (Domain Value Objects) را به روش شیءگرای ناب پیاده‌سازی می‌کند. تمام این مدل‌ها ویژگی‌های زیر را دارا هستند:
- اعتبارسنجی خودکار در هنگام ساخت شیء (Instant Validation).
- پرتاب استثنای مشخص با ماسک محافظه‌کارانه داده‌های حساس در پیام خطا (نگه‌داشتن ابتدا و انتها فقط برای ورودی‌های استاندارد یا شبای با طول حداقل ۲۰ کاراکتر، و ماسک کامل برای ورودی‌های کوتاه، مخدوش، موبایل‌های ۱۰ رقمی نامعتبر و پلاک‌های نامعتبر).
- پشتیبانی از عملگرهای مقایسه (`<`, `<=`, `>`, `>=`) و امکان مرتب‌سازی مستقیم با `sorted()`.
- حالت منعطف `strict=False` با بازگشت امن مقادیر در ویژگی‌های `.formatted` و `.masked` بدون کرش و بدون نشت ارقام خام در ورودی‌های کوتاه یا مخدوش.
- سازگاری کامل با Pydantic v2 و FastAPI جهت استفاده در فیلدهای Schema.
- محافظت از اطلاعات حساس در لاگ‌ها با صفت `.masked` (توجه: مناسب برای پنهان‌کردن نمایشی/لاگی و نه جایگزین رمزنگاری).

---

## ۱. مدل `PersianText`
مدل کپسوله‌کننده متن فارسی با عملگرهای پردازشی زنجیره‌ای:
```python
from parsikit import PersianText

text = PersianText("ي كافيه كتاب ها رو برداري")
clean = text.standardize().beautify()
print(clean.raw)            # 'ی کافیه کتاب‌ها رو برداری'
print(text.extract_mobiles())
```

---

## ۲. مدل `NationalCode`
مدل کپسوله‌کننده کد ملی ایران:
```python
from parsikit import NationalCode

nc = NationalCode("0010123458")
print(nc.formatted)         # '001-012345-8'
print(nc.masked)            # '001-****45-8' (ایمن برای لاگ‌ها)
print(nc.location)          # {'province': 'تهران', 'city': 'تهران مرکزی'}
print(nc.is_valid)          # True
```

---

## ۳. مدل `MobileNumber`
مدل شماره تلفن همراه ایران:
```python
from parsikit import MobileNumber

m = MobileNumber("+989123456789")
print(m.to_national())       # '09123456789'
print(m.to_international())  # '+989123456789'
print(m.masked)              # '0912***6789'
print(m.operator)            # 'MCI'
```

---

## ۴. مدل `BankCard`
مدل شماره کارت بانکی ۱۶ رقمی شتاب:
```python
from parsikit import BankCard

card = BankCard("6037991122334455")
print(card.formatted)       # '6037-9911-2233-4455'
print(card.masked)          # '6037-99**-****-4455'
print(card.bank)            # {'name': 'بانک ملی ایران', 'code': 'melli'}
```

---

## ۵. مدل `Sheba`
مدل شماره شبای بانکی ایران:
```python
from parsikit import Sheba

s = Sheba("IR050170000000123456789012")
print(s.formatted)          # 'IR05 0170 0000 0012 3456 7890 12'
print(s.bank)               # {'name': 'بانک ملی ایران', 'code': 'melli'}
print(s.account_number)     # شماره حساب پالایش‌شده درونی
```

---

## ۶. مدل `VehiclePlate`
مدل پلاک خودروی ایرانی:
```python
from parsikit import VehiclePlate

p = VehiclePlate("۱۲ ب ۳۴۵ ایران ۶۸")
print(p.formatted)          # '۱۲ ب ۳۴۵ - ایران ۶۸'
print(p.category)           # 'شخصی' (یا 'تاکسی', 'عمومی')
print(p.province)           # 'البرز'
print(p.details)            # اطلاعات تفکیک‌شده پلاک
```

---

## ۷. مدل `FixedLine`
مدل شماره تلفن ثابت ایران:
```python
from parsikit import FixedLine

fl = FixedLine("02188888888")
print(fl.to_national())      # '02188888888'
print(fl.to_international()) # '+982188888888'
print(fl.area_code)          # '021'
print(fl.province)           # 'تهران'
```
