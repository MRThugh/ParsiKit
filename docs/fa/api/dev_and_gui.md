# مرجع ابزارهای توسعه و گرافیک (`parsikit.dev`, `parsikit.gui`, `parsikit.reshaper`)

ابزارهای ویژه برای عیب‌یابی متنی، هم‌ترازی بصری در جدول‌ها، لاگ‌گیری و نمایش صحیح متن فارسی در رابط‌های گرافیکی (GUI).

---

## ۱. قالب‌بندی بصری هم‌تراز (`pformat` و `persian_fstring`)

کاراکترهای صفر-عرض مانند نیم‌فاصله (`\u200C`) و اعراب‌ها طول کاراکتری دارند اما عرض نمایشی ندارند؛ توابع استاندارد پایتون در قالب‌بندی ستونی متون فارسی این تفاوت را لحاظ نکرده و جداول را کج می‌کنند.

### `pformat(template: str, *args, **kwargs) -> str`
متن را با در نظر گرفتن عرض واقعی بصری (Visual Width) کاراکترها مرتب کرده و فاصله‌گذاری‌ها را هم‌تراز می‌کند. پشتیبانی از پیشوند `:fa` برای تبدیل هم‌زمان ارقام و ویرگول‌های هزارگان.

```python
from parsikit.dev import pformat

line = pformat("{:15} | {:>10:fa}", "کتاب‌ها", 15000)
print(line)  # 'کتاب‌ها         |     ۱۵،۰۰۰'
```

### `persian_fstring(template: str, **kwargs) -> str`
مانند `pformat` برای عبارات الگویی با پشتیبانی از نام متغیرها.

---

## ۲. ابزارهای عیب‌یابی و آزمایش (`parsikit.dev`)

### `inspect_text(text: str) -> dict`
ساختار متن را کالبدشکافی کرده و وضعیت نیم‌فاصله‌ها، ارقام، اعراب و نویسه‌های عربی را گزارش می‌دهد:
```python
from parsikit.dev import inspect_text

report = inspect_text("نمونه ۱۲۳")
print(report)
# {'length': ..., 'has_arabic_chars': False, 'has_zwnj': False, 'has_persian_digits': True, ...}
```

### `debug_text(text: str) -> None`
گزارش رنگی خوانا و تشخیصی از ویژگی‌های متن را در ترمینال چاپ می‌کند. خروجی رنگی از استانداردهای مدرن `NO_COLOR`، `FORCE_COLOR`، ترمینال ویندوز (`WT_SESSION`) و ConEmu تبعیت می‌کند.

### `validate_batch(items: list, model_class, silent: bool = False) -> dict`
مجموعه‌ای از داده‌ها را به صورت دسته‌ای ارزیابی کرده و تعداد موارد معتبر و نامعتبر را به همراه خطاها تفکیک می‌کند.

---

## ۳. بازآرایی گرافیکی و اتصال به رابط کاربر (`parsikit.reshaper`, `parsikit.gui`)

### `reshape_for_graphics(text: str, reverse: bool = True) -> str`
متن فارسی را برای موتورهای رندر فاقد موتور HarfBuzz (مانند Pygame، Pillow، OpenCV و ReportLab) شکل‌دهی و دوجهته‌سازی می‌کند.

### `reshape_paragraph_for_graphics(text: str, max_chars_per_line: int, reverse: bool = True) -> str`
پاراگراف چندخطی را شکسته و هر سطر را به صورت متصل و آینه‌ای آماده رسم می‌کند.

### `bind_persian_input(widget, input_type: Literal["text", "national_code", "card_number", "postal_code", "sheba"] = "text", *, digit_style: Literal["persian", "english", "native", "none"] | None = None, smart_spacing: bool = False, snippets: dict[str, str] | None = None, enable_shortcuts: bool = False) -> None`
ویجت‌های ورودی متنی را در فریم‌ورک‌های گرافیکی به دستیار تایپ فارسی زنده و محافظ مکان‌نما مجهز می‌سازد:
- **فریم‌ورک‌های پشتیبانی‌شده (وابستگی‌های اختیاری بیرونی)**:
  - فریم‌ورک Tkinter: ویجت‌های `tk.Entry`، `ttk.Entry` و `tk.Text`
  - فریم‌ورک CustomTkinter: ویجت‌های `ctk.CTkEntry` و `ctk.CTkTextbox`
  - فریم‌ورک Qt: ویجت‌های `QLineEdit`، `QTextEdit` و `QPlainTextEdit` در نسخه‌های PyQt5، PyQt6، PySide2 و PySide6
  - *نکته:* پارسی‌کیت فریم‌ورک‌های گرافیکی را همراه خود نصب نمی‌کند؛ ابزار مورد نیاز دسکتاپ را به‌صورت جداگانه نصب کنید.
- **حفظ هوشمند مکان‌نما، انتخاب متن و هماهنگی با ابزارک‌ها**:
  - از تطبیق توالی `SequenceMatcher` برای متن و ردیابی ارقام معنایی برای فیلدهای ساختاریافته استفاده می‌کند.
  - در ویجت‌های Qt شاخص‌های UTF-16 را به کدپوینت‌های پایتون تبدیل می‌کند تا ایموجی‌ها باعث خطای آفست نشوند.
  - رویدادهای موجود برنامه در Tkinter را با `add="+"` حفظ می‌کند، کلیدهای ناوبری، میانبرهای `Ctrl+A/C/Z/Y`، ترکیب‌های `Alt` و کلیدهای تغییر زبان کیبورد را نادیده می‌گیرد (در حالی که `Shift`/`CapsLock`/`NumLock` فعال می‌مانند)، فاصله انتهایی حین تایپ در `smart_spacing=True` را حفظ می‌کند و تاریخچه Undo را با ویرایش کمینه نگه می‌دارد.
- **پارامترها**:
  - `input_type`: نوع ورودی شامل `"text"`، `"national_code"`، `"card_number"`، `"postal_code"` یا `"sheba"` (در غیر این صورت `ValueError`).
  - `digit_style`: شیوه تبدیل ارقام (`None`، `"persian"`، `"english"`، `"native"` یا `"none"`).
  - `smart_spacing`: فعال‌سازی اصلاح خودکار نیم‌فاصله‌ها حین تایپ (`می‌` و `‌ها`) با حفظ فاصله‌های در حال تایپ.
  - `snippets`: دیکشنری جایگزینی میانبرهای متنی (مثلاً `{"//salam": "سلام و درود"}`).
  - `enable_shortcuts`: پیش‌فرض `False`؛ در صورت `True` میانبر `Shift+Space` را برای درج نیم‌فاصله فعال می‌کند.

### `unbind_persian_input(widget) -> None`
اتصال رویدادها، میانبرها (از جمله جداسازی `QShortcut` در Qt) و سیگنال‌های مدیریت‌شده توسط پارسی‌کیت را بدون حذف هندلرهای اختصاصی برنامه و بدون خطا روی ویجت‌های تخریب‌شده قطع می‌نماید.
