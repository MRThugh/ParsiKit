# Installation Guide

ParsiKit requires Python **3.10** or higher. It has no external dependencies.

---

## 1. Install via PyPI

```bash
pip install parsikit
```

To upgrade to the latest stable release:
```bash
pip install --upgrade parsikit
```

---

## 2. Install in Virtual Environments

### Using `venv`
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install parsikit
```

### Using Poetry
```bash
poetry add parsikit
```

### Using uv
```bash
uv pip install parsikit
```

---

## 3. Install from Source

```bash
git clone https://github.com/MRThugh/ParsiKit.git
cd ParsiKit
pip install -e .
```

---

## 4. Optional Extras & External GUI Toolkits

ParsiKit works with zero mandatory dependencies. Optional integrations work automatically when the corresponding external packages are installed:
- **Pydantic v2 (`parsikit[pydantic]`)**: `pip install "parsikit[pydantic]"` for native schema validation with domain models.
- **Desktop GUI Binding (`parsikit.gui`)**: `bind_persian_input()` integrates with external GUI toolkits (`tkinter`, `customtkinter`, `PySide6`, `PyQt6`, `PySide2`, or `PyQt5`) only when those packages are installed in your environment.

---

## 5. Verification

Run the following command to verify installation:

```bash
python3 -c "import parsikit; print('ParsiKit version:', parsikit.__version__)"
```

Expected output: `ParsiKit version: 3.3.4`.
