# Frequently Asked Questions (FAQ)

### 1. Which Python versions does ParsiKit support?
ParsiKit supports Python **3.10 and newer** (including 3.10, 3.11, 3.12, and 3.13).

---

### 2. Does ParsiKit have external dependencies?
No. ParsiKit is 100% pure Python with zero mandatory external runtime dependencies. Optional integrations—such as `pydantic>=2.0` for model schemas or external GUI toolkits (`tkinter`, `CustomTkinter`, `PyQt5/6`, `PySide2/6`) for `bind_persian_input()`—are only needed when you use those integrations in your application.

---

### 3. How does ParsiKit differ from Hazm or PersianJS?
- **Hazm** is focused on Natural Language Processing (NLP), part-of-speech tagging, and morphological analysis.
- **ParsiKit** is a full software infrastructure library for real-world web applications, financial software, database normalization, national ID validation, and secure PII handling.

---

### 4. Is ParsiKit thread-safe?
Yes. Global configurations and the internal cache use Python's re-entrant locks (`threading.RLock`) to guarantee thread safety in multi-threaded application servers like Gunicorn and Uvicorn.

---

### 5. Does ParsiKit expose sensitive customer data in logs?
No. Validation exceptions (such as `InvalidCardNumberError`, `InvalidNationalCodeError`, `InvalidMobileError`, `InvalidShebaError`, and `InvalidPlateError`) mask sensitive values instead of printing raw PII, and domain models expose `.masked` (with safe full-masking fallbacks on malformed or short invalid inputs). Note that masking functions (`mask_*`) are designed for log and UI redaction—not cryptographic anonymization.

---

### 6. What is the software license?
ParsiKit is licensed under the permissive **MIT License**. You are free to use it in commercial, open-source, and private projects.
