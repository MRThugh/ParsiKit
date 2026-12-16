# Troubleshooting Guide (English)

Solutions to common issues encountered when using ParsiKit.

---

## 1. SyntaxError in Python 3.10 / 3.11

### Problem
Prior to Python 3.12, backslashes inside f-string expressions were prohibited by the Python grammar (PEP 701). In ParsiKit v3.3.0, a line in `parsikit.dev.debug_text` triggered this syntax error on Python 3.10 and 3.11.

### Solution
This issue was resolved in v3.3.1+ and current releases. Upgrade to the latest release:
```bash
pip install --upgrade parsikit
```

---

## 2. Garbled Characters in Console or Terminal

### Problem
Terminal does not default to UTF-8 output encoding, causing Persian characters to render as question marks or mojibake.

### Solution
Ensure UTF-8 encoding is enabled in your environment:

Linux/macOS:
```bash
export PYTHONIOENCODING=utf-8
```

Windows PowerShell:
```powershell
$env:PYTHONIOENCODING="utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

---

## 3. Disconnected or Reversed Persian in Pillow / OpenCV

### Problem
2D rendering engines render Persian characters disconnected from left-to-right because they lack cursive Arabic text shaping and Unicode Bidirectional (BiDi) algorithm support.

### Solution
Use `parsikit.reshape_for_graphics`:
```python
import parsikit

raw = "پردازش تصویر"
reshaped = parsikit.reshape_for_graphics(raw)
# Pass reshaped to draw.text(...)
```

---

## 4. `InvalidNationalCodeError` on 10-Digit Inputs

### Problem
A 10-digit number may still be rejected if:
1. It consists of 10 identical digits (e.g. `1111111111`).
2. Its 10th digit does not match the modulo-11 checksum calculated from the first 9 digits.

### Solution
Ensure test fixtures use mathematically valid check digits (e.g. for prefix `001012345`, the valid check digit is `8`: `0010123458`).

---

## 5. One-Day Offset in Esfand or Jalali Leap Years

### Problem
In the Solar Hijri calendar, leap years follow astronomical cycles (`1399` and `1403` are leap years with `30` days in Esfand; `1400` and `1404` are regular 365-day years).

### Solution
Use `is_jalali_leap` and `parsikit.calendar` which follow accurate astronomical boundaries:
```python
import parsikit

print(parsikit.is_jalali_leap(1399))  # True
print(parsikit.is_jalali_leap(1400))  # False
print(parsikit.is_jalali_leap(1403))  # True
```

---

## 6. Full Asterisk Output on Short or Malformed Masking Inputs

### Question
Why do `mask_mobile("0912")`, `mask_mobile("0912345678")`, `mask_card("6037")`, or `mask_email("alice@localhost")` return full-masked placeholders (`****`, `**********`, `***@***`) instead of preserving partial values?

### Answer
By design, masking helpers only preserve partial edges when the input matches valid structure lengths and safe syntax rules (e.g., 11-digit mobile `09XXXXXXXXX`, 16-digit bank card, 8–10-digit national code, or valid multi-label email domains without control characters). Invalid-length or malformed values—including 10-digit `"0912345678"` or single-label/malformed email domains such as `"alice@localhost"` and `"alice@bad!domain.com"`—are conservatively full-masked so sensitive data is not exposed in logs:
```python
import parsikit

print(parsikit.mask_mobile("0912"))             # '****'
print(parsikit.mask_mobile("0912345678"))       # '**********'
print(parsikit.mask_card("6037"))               # '****'
print(parsikit.mask_email("alice@localhost"))   # '***@***'
```

---

## 7. Missing GUI Toolkits or Headless Environment Errors

### Problem
Importing `tkinter`, `PySide6`, or `PyQt6` fails on minimal servers or CI containers without a display server (`DISPLAY`).

### Solution
- ParsiKit does not bundle GUI toolkits; install the optional toolkit your desktop app uses (`PySide6`, `PyQt6`, `customtkinter`, or OS `python3-tk`).
- When testing Qt widgets with `bind_persian_input()` in headless Linux/CI environments, set `QT_QPA_PLATFORM=offscreen`.
