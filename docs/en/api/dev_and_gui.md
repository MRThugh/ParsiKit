# Developer Diagnostics & GUI API (`parsikit.dev`, `parsikit.gui`, `parsikit.reshaper`)

## Visual Alignment & Diagnostics (`parsikit.dev`)

### `pformat(template: str, *args, **kwargs) -> str`
Persian-aware string formatter that accounts for Zero-Width Non-Joiner (ZWNJ) characters and diacritics when calculating visual padding. Supports `:fa` / `:p` format specifiers.

### `persian_fstring(template: str, **kwargs) -> str`
Formatted string evaluation with automatic visual alignment and Persian digit conversion.

### `inspect_text(text: str) -> dict`
Analyzes string structure and reports character counts, ZWNJ count, Arabic characters, and digit scripts.

### `debug_text(text: str) -> None`
Prints a formatted diagnostic report to stdout. Terminal color output adheres to standards: respects `NO_COLOR`, `FORCE_COLOR`, Windows Terminal (`WT_SESSION`), ConEmu, and modern Windows console ANSI mode.

### `validate_batch(items: list, model_class, silent: bool = False) -> dict`
Validates a list of raw inputs against a ParsiKit model class and returns valid/invalid summaries.

---

## Graphical Reshaping & Input Binding (`parsikit.reshaper`, `parsikit.gui`)

### `reshape_for_graphics(text: str, reverse: bool = True) -> str`
Reshapes cursive Persian text and reverses character order for 2D graphics renderers without HarfBuzz support (PIL, OpenCV, Pygame).

### `reshape_paragraph_for_graphics(text: str, max_chars_per_line: int, reverse: bool = True) -> str`
Splits and reshapes multi-line text blocks.

### `bind_persian_input(widget, input_type: Literal["text", "national_code", "card_number", "postal_code", "sheba"] = "text", *, digit_style: Literal["persian", "english", "native", "none"] | None = None, smart_spacing: bool = False, snippets: dict[str, str] | None = None, enable_shortcuts: bool = False) -> None`
Attaches cursor-preserving live keystroke normalization and smart formatting to input widgets across desktop toolkits:
- **Supported Toolkits (Optional External Dependencies)**:
  - Tkinter: `tk.Entry`, `ttk.Entry`, `tk.Text`
  - CustomTkinter: `ctk.CTkEntry`, `ctk.CTkTextbox`
  - Qt: `QLineEdit`, `QTextEdit`, `QPlainTextEdit` across PyQt5, PyQt6, PySide2, and PySide6
  - *Note:* ParsiKit bundles no GUI dependencies; install your chosen toolkit separately when building desktop interfaces.
- **Cursor, Selection & Toolkit Behavior**:
  - Uses `SequenceMatcher`-based text tracking (`_compute_text_cursor_pos`) and semantic surviving-token tracking (`_compute_structured_cursor_pos`).
  - Automatically converts between Qt UTF-16 code-unit offsets and Python Unicode indices so emojis and surrogate characters stay aligned.
  - Preserves existing application `<KeyRelease>` callbacks in Tkinter (`add="+"`), skips navigation, Alt/Control non-mutating chords (`Ctrl+A/C/Z/Y`, `Alt+*`), and OS keyboard-layout switches while keeping `Shift`, `CapsLock`, and `NumLock` active; preserves active typing trailing spaces with `smart_spacing=True`; and performs minimal-diff updates on Qt/Tk widgets to preserve undo history.
- **Parameters**:
  - `input_type`: `"text"`, `"national_code"`, `"card_number"`, `"postal_code"`, or `"sheba"`. Raises `ValueError` for unsupported types.
  - `digit_style`: Digit conversion mode (`None`, `"persian"`, `"english"`, `"native"`, or `"none"`). Raises `ValueError` for unsupported styles.
  - `smart_spacing`: If `True` (with `input_type="text"`), automatically formats half-spaces (ZWNJ) and punctuation while preserving active trailing typing spaces.
  - `snippets`: Optional dictionary mapping trigger strings to expanded text (e.g. `{"//salam": "سلام و درود"}`).
  - `enable_shortcuts`: If `True` (default `False`), enables `Shift+Space` ZWNJ insertion (replacing active selection when present).

### `unbind_persian_input(widget) -> None`
Safely detaches ParsiKit-managed handlers, shortcuts (including Qt `QShortcut` parent detachment), and signal connections without disturbing application callbacks or raising errors on destroyed widgets.
