# مرجع ماژول‌های عیب‌یابی و واسط گرافیکی (`parsikit.dev`, `parsikit.gui`)

---

## تراز دیداری و عیب‌یابی متن (`parsikit.dev`)

### `pformat(template: str, *args, **kwargs) -> str`
قالب‌بندی هوشمند متن که اثر کاراکترهای با پهنای صفر (نیم‌فاصله، اعراب) را خنثی ساخته و تراز ستون‌ها را بر اساس پهنای دیداری روی صفحه محاسبه می‌کند. از نشانه‌های `:fa` و `:p` برای تبدیل خودکار ارقام پشتیبانی می‌نماید.

### `persian_fstring(template: str, **kwargs) -> str`
ارزیابی رشته‌های قالب‌بندی‌شده با استخراج خودکار متغیرهای اسکوپ پیرامونی و اعمال تراز دیداری.

### `inspect_text(text: str) -> dict`
تحلیل موشگافانه‌ی متن و ارائه‌ی گزارش آماری از تعداد حروف، نیم‌فاصله‌ها، حروف عربی و وضعیت ارقام همراه با رهنمودهای پیشنهادی.

### `debug_text(text: str) -> None`
چاپ گزارش ساختاریافته و رنگه در خروجی ترمینال با رعایت استانداردهای `NO_COLOR`، `FORCE_COLOR`، ترمینال ویندوز (`WT_SESSION`) و ConEmu.

### `validate_batch(items: list, model_class, silent: bool = False) -> dict`
اعتبارسنجی همزمان دسته‌ای از اقلام خام بر اساس یکی از مودل‌های دامنه‌ی پارسی‌کیت و گزارش موارد معتبر و نامعتبر.

---

## بازآرایی و مدیریت ورودی گرافیکی (`parsikit.reshaper`, `parsikit.gui`)

### `reshape_for_graphics(text: str, reverse: bool = True) -> str`
بازآرایی حروف متصل و معکوس‌سازی ترتیب کلمات جهت رندر صحیح در موتورهای ۲بعدی فاقد HarfBuzz (مانند Pillow, Pygame, OpenCV).

### `reshape_paragraph_for_graphics(text: str, max_chars_per_line: int, reverse: bool = True) -> list[str]`
شکستن و بازآرایی پاراگراف‌های طولانی به سطرهای متناسب جهت رسم در کادر تصویر.

### `bind_persian_input(widget, input_type: Literal["text", "national_code", "card_number", "postal_code", "sheba"] = "text", *, digit_style: Literal["persian", "english", "native", "none"] | None = None, smart_spacing: bool = False, snippets: dict[str, str] | None = None, enable_shortcuts: bool = False) -> None`
اتصال مدیریت تایپ زنده به فیلدهای ورودی کتابخانه‌های گرافیکی:
- **ابزارهای پشتیبانی‌شده (وابستگی‌های اختیاری بیرونی)**:
  - جعبه‌های ورودی Tkinter (`tk.Entry`, `ttk.Entry`, `tk.Text`)
  - ابزارهای CustomTkinter (`ctk.CTkEntry`, `ctk.CTkTextbox`)
  - فریم‌ورک Qt (`QLineEdit`, `QTextEdit`, `QPlainTextEdit` در PyQt5, PyQt6, PySide2, PySide6)
  - *یادداشت:* کتابخانه‌های گرافیکی هم‌راه پارسی‌کیت نصب نمی‌شوند و به‌گونه‌ی جداگانه نصب می‌گردند.
- **حفظ هوشمندانه‌ی موقعیت کرسر و انتخاب متن**:
  - جلوگیری از پرش کرسر به انتهای سطر با الگوریتم `SequenceMatcher` و تبدیل دقیق شاخص‌های UTF-16 در Qt.
  - حفظ رویدادهای قبلی برنامه در Tkinter (`add="+"`)، نادیده‌گیری میانبرهای `Ctrl`/`Alt` و کلیدهای تغییر زبان کیبورد و حفظ تاریخچه‌ی Undo با ویرایش کمینه.
- **پارامترها**:
  - `input_type`: نوع ورودی شامل `"text"`, `"national_code"`, `"card_number"`, `"postal_code"`, یا `"sheba"`.
  - `digit_style`: سبک تبدیل ارقام (`None`, `"persian"`, `"english"`, `"native"`, یا `"none"`).
  - `smart_spacing`: فعال‌سازی اصلاح خودکار نیم‌فاصله با حفظ فاصله‌های در حال تایپ.
  - `snippets`: دیکشنری میانبرهای متنی.
  - `enable_shortcuts`: پیش‌فرض `False`؛ در صورت `True` میانبر `Shift+Space` را فعال می‌سازد.

### `unbind_persian_input(widget) -> None`
قطع مصئون ارتباط کنترل‌کننده‌های پارسی‌کیت (به‌شمول جداسازی `QShortcut` در Qt) بدون آسیب به هندلرهای دیگر برنامه یا ویجت‌های تخریب‌شده.
