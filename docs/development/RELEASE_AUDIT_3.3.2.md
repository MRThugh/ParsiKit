# ParsiKit v3.3.2 — Final Release Readiness Audit Report

**Package Name:** `parsikit`  
**Target Version:** `3.3.2` (Maintenance Release from `3.3.1`)  
**Author & Maintainer:** Ali Kamrani (`MRThugh`)  
**Audit Date:** 2026-12-11  
**Container Environment:** Linux x86_64 (`Python 3.10.12`, `Python 3.11.2`; `Python 3.12` and `Python 3.13` unavailable locally)

---

## A. Executive Summary

This release audit records all code, packaging, documentation, and verification checks performed for **ParsiKit v3.3.2**.

All local engineering changes, four-language documentation alignment, wheel/source builds, `twine check`, isolated wheel installation, examples, and Python `3.10.12` / `3.11.2` test matrices (both zero-dependency and with Pydantic `2.14.4`) passed without errors. However, **Python 3.13** (a required matrix target) and **Python 3.12** are not installed in this container and could not be executed locally. Per release gate rules forbidding a ready verdict when any required check remains unverified, the final status is **`BLOCKED`** pending CI execution on Python 3.12 and 3.13.

---

## B. Complete Record of Changes Made

### 1. Core Library Fixes (`parsikit/`)
- **`parsikit/__init__.py`**: Updated `__version__ = "3.3.2"`.
- **`parsikit/models.py`**:
  - Replaced `core_schema.general_plain_validator_function(cls._validate_pydantic)` with `core_schema.no_info_plain_validator_function(cls._validate_pydantic)` inside `PydanticValidationMixin.__get_pydantic_core_schema__`, resolving the Pydantic v2 `TypeError` (`takes 2 positional arguments but 3 were given`).
  - Replaced unvalidated `json_schema=core_schema.str_schema()` with `core_schema.no_info_after_validator_function(cls._validate_pydantic, core_schema.str_schema())` so `model_validate_json()` and `TypeAdapter.validate_json()` validate and instantiate domain models instead of returning raw `str`.
  - Updated `_validate_pydantic` to reject non-string, non-model inputs (`None`, `bool`, `int`, `list`, `dict`) with `ValueError` instead of coercing them via `str(v)`.
  - Aligned `NationalCode.__init__`, `BankCard.__init__`, and `Sheba.__init__` strict validation to evaluate `is_valid_*` against `self._raw` rather than pre-stripped `self._clean`.
  - Masked invalid phone digits in `FixedLine.__init__` `ValidationError` messages via `mask_mobile`.
  - Returned `NotImplemented` for non-`(str, StringLikeMixin)` operands in `StringLikeMixin` comparisons (`__eq__`, `__lt__`, `__le__`, `__gt__`, `__ge__`).
- **`parsikit/gui.py`**: Fixed `_format_postal_code` Arabic-Indic translation string (`'89'` -> `'٨٩'`).
- **`parsikit/dev.py`**: Fixed `pretty_print()` dict opening brace (`{}` -> `{`) and added `Has Persian Digits` output row in `debug_text()`.
- **`parsikit/text.py`**: Restricted `_PREFIX_PATTERNS` / `_SUFFIX_PATTERNS` whitespace matching from `[\s\u200C]+` to `[ \t\xa0\u200C]+` so newlines around affixes are preserved, and normalized Arabic `ي`/`ى`/`ك` and `یک‌صد` in `words_to_number()`.
- **`parsikit/datetime.py`**: Enforced exact per-month day bounds in `gregorian_to_jalali` and `jalali_to_gregorian` (Gregorian and Jalali leap years), and preserved `dt.tzinfo` for default `reference=None` in `humanize_relative_time`.
- **`parsikit/validators.py`**: Normalized Arabic `ي`/`ك` in `parse_plate()` and guarded `detect()` against non-`str` inputs.
- **`parsikit/currency.py`**: Imported `Any` from `typing` for runtime `typing.get_type_hints(add_tax_and_toll)` and validated non-negative `tax_rate` and `annual_interest_rate`.

### 2. Tests (`tests/` & `test.py`)
- **`tests/unit/test_pydantic.py`**: Added 10 test methods (with subtests across all 7 domain models: `PersianText`, `NationalCode`, `MobileNumber`, `FixedLine`, `BankCard`, `Sheba`, `VehiclePlate`) covering `BaseModel`, `TypeAdapter`, `Optional`, JSON roundtrips, `model_json_schema()`, invalid/empty/whitespace inputs, Python & JSON type mismatches, masked error messages, and zero-dependency `pydantic_core` fallback.
- **`tests/regression/test_v332_regressions.py`**: Added 11 regression tests covering all v3.3.2 library fixes.
- **`tests/unit/test_dev.py` & `tests/unit/test_validators.py`**: Expanded tests for `pretty_print`, `persian_repr`, `validate_batch`, `pformat`, bill/payment extraction, corporate IDs, mobile operators, and `normalize_landline`.
- **`test.py`**: Updated header reference to version `3.3.2`.

### 3. Packaging, Metadata & CI (`pyproject.toml`, `setup.py`, `MANIFEST.in`, `.github/workflows/ci.yml`, `CHANGELOG.md`)
- **`pyproject.toml`**: Synchronized `version = "3.3.2"`, updated Python `3.10`–`3.13` classifiers, declared `[project.optional-dependencies] pydantic = ["pydantic>=2.0"]`.
- **`setup.py`**: Synchronized `version="3.3.2"`, added `license="MIT"`, updated Python `3.10`–`3.13` classifiers.
- **`MANIFEST.in`**: Included `README.fa-AF.md` and `README.tg.md`, and explicitly excluded `.pytest_cache`, `.coverage`, `*.zip`, `*.tar.gz`, and `*.whl` in addition to `tests/`, `docs/`, `examples/`, `__pycache__/`, `*.py[cod]`, `.env*`, `.gitignore`, and `*.log`.
- **`.github/workflows/ci.yml`**: Added explicit Pydantic v2 CI test step (`pytest -v tests/unit/test_pydantic.py tests/regression/test_v332_regressions.py`) and `python -m twine check dist/*`.
- **`CHANGELOG.md`**: Added `## [3.3.2] - 2026-12-11` section while preserving historical `3.3.1` and earlier entries untouched.

### 4. Documentation (`README*.md`, `docs/`, `scripts/validate_docs.py`)
- Updated version references from `3.3.1` to `3.3.2` across `README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `docs/README.md`, `docs/development/{architecture,contributing,release-process,testing}.md`, localized `docs/{en,fa,fa-AF,tg}/` pages, and `scripts/validate_docs.py`.
- Added `Release Audit 3.3.2` link row in `docs/README.md` while keeping historical `Release Audit 3.3.1` (`docs/development/final-release-audit-3.3.1.md`) intact.
- Corrected domain model API snippets across all 4 languages (`en`, `fa`, `fa-AF`, `tg`) in `quickstart.md`, `api/models.md`, `tutorials/models.md`, `guides/forms_and_security.md`, and `guides/web_backends.md` (`to_national()`, `to_international()`, `.bank`, `PersianText`, `VehiclePlate`, `FixedLine`, and `humanize_relative_time` `datetime` argument).

---

## C. Packaging Metadata, License & Source Archive Investigation

### 1. MIT License & SPDX Migration Review
- **`pyproject.toml` (`requires = ["setuptools>=61.0.0", "wheel"]`)** uses `license = { text = "MIT" }` and classifier `"License :: OSI Approved :: MIT License"`.
- Under `setuptools 84.2.1`, building emits deprecation warnings recommending PEP 639 (`license = "MIT"` and `license-files = ["LICENSE"]`, available only on `setuptools>=77.0.0`, removal scheduled for 2027-02-18).
- **Decision**: Retained `license = { text = "MIT" }` in `pyproject.toml` and added `license="MIT"` in `setup.py` rather than migrating to PEP 639 SPDX string syntax. Migrating `project.license` to a bare `"MIT"` string breaks `setuptools` versions `61.0.0` through `76.x` (still explicitly declared in `[build-system] requires` and commonly shipped in Python 3.10/3.11 OS packages for `--no-build-isolation` and legacy `setup.py` workflows). `twine check` (`7.0.0`) confirms `PASSED` with `License: MIT` and `License-File: LICENSE` in `METADATA` (`Metadata-Version: 2.4`).

### 2. Version Declaration Audit
- Active package declarations are consistent at `3.3.2`:
  - `parsikit/__init__.py`: `__version__ = "3.3.2"`
  - `pyproject.toml`: `version = "3.3.2"`
  - `setup.py`: `version="3.3.2"`
- `package.json` (`"version": "3.3.1"`) belongs to the pre-existing workspace Node server (`server.js`) rather than the Python distribution and was intentionally left untouched.

### 3. `parsikit-3.3.1-release.zip` & Source Archive Hygiene
- **Why `parsikit-3.3.1-release.zip` exists**: Inspection (`unzip -l`) shows it is a 103-file (165 KB) historical v3.3.1 repository snapshot timestamped `2026-10-10` (containing `parsikit/`, `docs/`, `examples/`, `server.js`, `package.json`, `README.md`, etc.) bundled in the imported workspace archive. It was retained untouched as a historical artifact.
- **Exclusion verification**: Verified via `tar -ztvf dist/parsikit-3.3.2.tar.gz` and `unzip -l dist/parsikit-3.3.2-py3-none-any.whl` that `parsikit-3.3.1-release.zip`, `tests/`, `docs/`, `examples/`, `__pycache__/`, `.pytest_cache/`, `.coverage`, `.env*`, and `.gitignore` are strictly excluded from both the sdist and wheel. Explicit exclusions (`exclude *.zip`, `*.tar.gz`, `*.whl`, `.coverage`, `global-exclude .pytest_cache`) were added to `MANIFEST.in`.

---

## D. Commands Executed & Observed Results

| Check | Command | Result |
|---|---|---|
| Local Python discovery | `which -a python3 python3.10 python3.11 python3.12 python3.13` | `3.10.12` and `3.11.2` present; `3.12` and `3.13` absent |
| Bytecode compilation | `python3 -m compileall -q parsikit` | Exit 0 |
| Legacy test suite (Py 3.11, zero-dep) | `python3 test.py` | **23 ran, 23 passed, 0 failed, 0 skipped** |
| Modular suite (Py 3.11, zero-dep `unittest`) | `python3 -m unittest discover -s tests` | **206 ran, 197 passed, 0 failed, 9 skipped** (Pydantic absent); 55 subtests passed |
| Modular suite (Py 3.10, zero-dep `unittest`) | `python3.10 -m unittest discover -s tests` | **206 ran, 197 passed, 0 failed, 9 skipped** (Pydantic absent); 55 subtests passed |
| Full pytest + Pydantic 2.14.4 (Py 3.11) | `/tmp/dev-venv/bin/pytest -v --cov=parsikit --cov-report=term-missing tests` | **206 passed, 55 subtests passed, 0 failed, 0 skipped** (90% total coverage) |
| Full pytest + Pydantic 2.14.4 (Py 3.10) | `/tmp/dev-venv-310/bin/pytest -v tests` | **206 passed, 55 subtests passed, 0 failed, 0 skipped** |
| Complete suite on Python 3.13 | `N/A` (`python3.13` not installed) | **NOT VERIFIED** |
| Complete suite on Python 3.12 | `N/A` (`python3.12` not installed) | **NOT VERIFIED** |
| Documentation completeness & link check | `python3 scripts/validate_docs.py` | **PASS** (4 READMEs, 88 localized pages across `en`/`fa`/`fa-AF`/`tg`, 207 internal links, 0 broken links) |
| Package build (`sdist` + `wheel`) | `rm -rf dist build *.egg-info && /tmp/dev-venv/bin/python -m build` | Built `parsikit-3.3.2-py3-none-any.whl` (57,216 bytes) & `parsikit-3.3.2.tar.gz` (82,389 bytes) |
| Distribution metadata validation | `/tmp/dev-venv/bin/python -m twine check dist/*` | **`PASSED`** for both `.whl` and `.tar.gz` |
| Archive inspection | `unzip -l dist/parsikit-3.3.2-py3-none-any.whl` & `tar -ztvf dist/parsikit-3.3.2.tar.gz` | Wheel: 18 files (`parsikit/` + `.dist-info/`); Sdist excludes archives, caches, `tests/`, `docs/`, `examples/`, `.env*` |
| Clean wheel install & smoke test | `PYTHONSAFEPATH=1 /tmp/clean-wheel-audit/bin/python -c "..."` | Imported from `/tmp/clean-wheel-audit/.../parsikit/__init__.py`, verified `parsikit.__version__ == "3.3.2"` |
| Project examples on installed wheel | `for f in examples/*.py; do PYTHONSAFEPATH=1 /tmp/clean-wheel-audit/bin/python "$f"; done` | **All 4 examples passed** (exit code 0) |

---

## E. Remaining Warnings, Limitations & Unperformed Checks

1. **Python 3.13 (`NOT VERIFIED`)**: Required release-matrix Python 3.13 is not available in the container environment and could not be executed locally.
2. **Python 3.12 (`NOT VERIFIED`)**: Optional local check for Python 3.12 could not be executed because Python 3.12 is not installed in the container environment.
3. **Setuptools Deprecation Warnings**: Building with `setuptools 84.2.1` prints warnings for `project.license = { text = "MIT" }` and `"License :: OSI Approved :: MIT License"` (enforced starting 2027-02-18). Intentionally deferred until minimum supported `[build-system]` setuptools is raised to `>=77.0.0`.
4. **Root Container Files**: `server.js`, `package.json` (`3.3.1`), and `parsikit-3.3.1-release.zip` remain untouched in the repository root.

---

## F. Final Release Status

**BLOCKED**

*Blocker*: **Python 3.13** (and **Python 3.12**) runtimes are absent in this environment, leaving the required Python 3.13 complete test matrix unverified locally. All code fixes, documentation checks, packaging builds, `twine check`, clean wheel installation, example runs, and Python 3.10.12 / 3.11.2 test suites (zero-dep and Pydantic v2) passed.
