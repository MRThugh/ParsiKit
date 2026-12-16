# ParsiKit v3.3.4 — Final Release Readiness Audit Report

**Package Name:** `parsikit`  
**Previous Package Version:** `3.3.3`  
**Target Package Version:** `3.3.4`  
**Python Requirement:** `>=3.10`  
**Dependencies:** Zero mandatory runtime dependencies (`pydantic>=2.0` optional extra)  
**License:** MIT (`LICENSE`)  
**Distribution Target:** PyPI (authorized version bump to `3.3.4`; **no PyPI upload performed**)  
**Audit Environment:** Linux x86_64 (`Python 3.11.2`; `/usr/bin/python3.10` fails with OS `libexpat` symbol error `XML_SetHashSalt16Bytes`; `Python 3.12` and `3.13` not installed; `pip`, `build`, `wheel`, `setuptools`, `twine`, `pytest`, `pydantic`, `tkinter`, `customtkinter`, `PySide6`/`PyQt6` absent)

---

## 1. Previous Package Version

- `3.3.3` (declared prior to this task in `parsikit/__init__.py`, `pyproject.toml`, and `setup.py`).

## 2. New Package Version

- `3.3.4`

## 3. Authoritative Version Declarations

All authoritative Python package version declarations and workspace hub metadata were inspected and synchronized to `3.3.4`:

| File | Field / Symbol | Value |
|---|---|---|
| `parsikit/__init__.py` | `__version__` | `"3.3.4"` |
| `pyproject.toml` | `[project] version` | `"3.3.4"` |
| `setup.py` | `setup(version=...)` | `"3.3.4"` |
| `package.json` | `"version"` & `"description"` (workspace hub) | `"3.3.4"` (`ParsiKit v3.3.4`) |
| `server.js` | Interactive Documentation & Verification Hub UI badges & Audit tab target (`docs/development/RELEASE_AUDIT_3.3.4.md`) | `v3.3.4` |

## 4. All README Files Inspected

Every `README*.md` file in the repository was discovered and inspected:

1. `README.md` (English)
2. `README.fa.md` (Iranian Persian)
3. `README.fa-AF.md` (Afghan Dari)
4. `README.tg.md` (Tajik Cyrillic)
5. `docs/README.md` (Central four-language documentation hub)

## 5. README Files Updated

All **5** README files were updated for `3.3.4`:

- **`README.md`**: Updated badge to `version-3.3.4-blue.svg`, added PyPI package link (`https://pypi.org/project/parsikit/`), added `pip install --upgrade parsikit`, and updated the overview and key pillars to describe `v3.3.4` (hardened live GUI input binding and PII masking) while preserving `v3.3.3` historical subsystem origin notes (`parsikit.calendar`, `parsikit.extraction`) and cross-language links.
- **`README.fa.md`**: Updated badge to `version-3.3.4-blue.svg`, added PyPI link, and synchronized Iranian Persian overview and `v3.3.4` highlights while preserving RTL formatting, language switcher, and `v3.3.3` historical references.
- **`README.fa-AF.md`**: Updated badge to `version-3.3.4-blue.svg`, added PyPI link, and synchronized Afghan Dari overview and `v3.3.4` highlights while preserving Dari terminology (`نگارش`, `پاک‌سازی`) and `v3.3.3` historical references.
- **`README.tg.md`**: Updated badge to `version-3.3.4-blue.svg`, added PyPI link, and synchronized Tajik Cyrillic overview and `v3.3.4` highlights while preserving Tajik terminology and `v3.3.3` historical references.
- **`docs/README.md`**: Updated title and runtime scope header to `v3.3.4`, added PyPI package link, and added a **Release Audit 3.3.4** navigation row pointing to `development/RELEASE_AUDIT_3.3.4.md` while keeping historical `3.3.2`, `3.3.1`, and `3.3.4` pre-release remediation reports indexed.

## 6. Documentation Files Updated

### Localized Four-Language Documentation (`docs/{en,fa,fa-AF,tg}/`)
Updated current-version references from `3.3.3` / `۳.۳.۳` to `3.3.4` / `۳.۳.۴` across:
- `docs/en/index.md`, `docs/en/installation.md`, `docs/en/api/index.md`, `docs/en/api/reshaper.md`, `docs/en/tutorials/calendar.md`
- `docs/fa/index.md`, `docs/fa/installation.md`, `docs/fa/api/index.md`, `docs/fa/api/reshaper.md`, `docs/fa/tutorials/calendar.md`
- `docs/fa-AF/index.md`, `docs/fa-AF/installation.md`, `docs/fa-AF/api/index.md`, `docs/fa-AF/tutorials/calendar.md`
- `docs/tg/index.md`, `docs/tg/installation.md`, `docs/tg/api/index.md`, `docs/tg/tutorials/calendar.md`

### Development & Validation Files
- `docs/development/architecture.md`, `docs/development/contributing.md`, `docs/development/release-process.md`, `docs/development/testing.md` (updated target version from `3.3.3` to `3.3.4` and documented 4-language/5-README + `scripts/validate_docs.py` verification in `release-process.md`)
- `docs/development/RELEASE_AUDIT_3.3.4.md` (this report)
- `scripts/validate_docs.py` (updated validator checks to require `3.3.4`, `RELEASE_AUDIT_3.3.4.md`, and `## [3.3.4]`, and added `"3.3.3"` to stale-version checks on non-historical localized pages)
- Supporting runtime/test files synced to `3.3.4`: `tests/integration/test_calendar_extraction_v333.py` (`parsikit.__version__ == "3.3.4"`), `test.py` (docstring), `examples/calendar_and_extraction_demo.py` (docstring and console banner)

## 7. Changelog Changes (`CHANGELOG.md`)

- Replaced `## [Unreleased]` with `## [3.3.4]` (without inventing an unverified future/unapproved release date).
- Organized verified `3.3.4` changes under `### Security`, `### GUI`, `### Testing`, and `### Documentation` matching `docs/development/FINAL_REMEDIATION_REPORT_3.3.4.md` and completed `parsikit/` code.
- Preserved all historical changelog sections (`## [3.3.3] - 2026-12-14`, `## [3.3.2] - 2026-12-11`, `## [3.3.1] - 2026-10-10`, `## [3.3.0] - 2026-04-12`, `## [3.2.0] - 2025-11-05`, `## [3.1.0] - 2025-08-20`, `## [3.0.0] - 2025-05-15`) untouched.

## 8. Packaging Metadata Changes

- **`pyproject.toml`**:
  - Updated `version = "3.3.4"`.
  - Added `[project.urls]` (`Homepage`, `Documentation`, `Repository`, `Issues`).
  - Preserved `requires-python = ">=3.10"`, `license = { text = "MIT" }`, `[project.optional-dependencies] pydantic = ["pydantic>=2.0"]`, `[tool.setuptools.packages.find]` excluding `tests*`, `docs*`, `examples*`, and `[tool.setuptools.package-data]` (`calendar/datasets/*.json`, `calendar/datasets/*/*.json`, `calendar/locales/*.json`).
- **`setup.py`**:
  - Updated `version="3.3.4"`.
  - Added `url="https://github.com/MRThugh/ParsiKit"` and matching `project_urls` (`Documentation`, `Repository`, `Issues`).
  - Preserved `license="MIT"`, `python_requires=">=3.10"`, `find_packages(exclude=["tests*", "docs*", "examples*"])`, and `package_data`.
- **`MANIFEST.in`**: Verified intact (`LICENSE`, `README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `CHANGELOG.md`, `pyproject.toml`, `setup.py`, `recursive-include parsikit *.py *.json`; excludes `tests`, `docs`, `examples`, `__pycache__`, `.pytest_cache`, `*.py[cod]`, `.DS_Store`, `.env*`, `.gitignore`, `.coverage`, `*.log`, `*.zip`, `*.tar.gz`, `*.whl`).
- **Packaged Data Verification**: Verified all 13 JSON dataset/locale files (`schema.json`, `iran/{events,overrides}.json`, `afghanistan/{events,overrides}.json`, `tajikistan/{events,overrides,workdays}.json`, `locales/{en,fa_IR,fa_AF,ps_AF,tg_TJ}.json`) exist on disk under `parsikit/calendar/`.

## 9. CI and GitHub Changes

- Inspected `.github/workflows/ci.yml`:
  - Already tests Python matrix `["3.10", "3.11", "3.12", "3.13"]`.
  - Runs `test.py`, `pytest -v tests` (zero-dependency), `pytest -v tests/unit/test_pydantic.py tests/regression/test_v332_regressions.py` (with `pydantic>=2.0`), `python -m unittest discover -s tests -v`, all `examples/*.py`, `python -m build`, `python -m twine check dist/*`, clean wheel installation + packaged JSON verification + dynamic `parsikit.__version__` smoke check, `python scripts/validate_docs.py`, and internal Markdown link checks.
  - No edits to `.github/workflows/ci.yml` were necessary; CI stays fully aligned with `3.3.4`.

## 10. Historical References Intentionally Preserved

Per release-integrity rules, historical version references, fixtures, and prior audit records were NOT overwritten:

- `CHANGELOG.md` sections `[3.3.3]` through `[3.0.0]`.
- Historical development & pre-release remediation reports: `docs/development/audit-3.3.1.md`, `docs/development/final-release-audit-3.3.1.md`, `docs/development/RELEASE_AUDIT_3.3.2.md`, `docs/development/AUDIT_GUI_MASKING_3.3.4.md`, `docs/development/DOCUMENTATION_AUDIT_3.3.4.md`, `docs/development/FINAL_REMEDIATION_REPORT_3.3.4.md`, `docs/development/GUI_MASKING_HARDENING_3.3.4.md`, `docs/development/GUI_MASKING_UPGRADE_3.3.4.md`.
- `docs/README.md` rows for `Release Audit 3.3.2` and `Release Audit 3.3.1`.
- `docs/{en,fa,fa-AF,tg}/api/calendar.md` origin note (`parsikit.calendar` introduced in `ParsiKit v3.3.3`).
- `docs/{en,fa-AF,tg}/troubleshooting.md` historical `v3.3.1+` resolution note.
- `parsikit/__init__.py` historical subsystem comments (`# Calendar Engine (v3.3.3)`, `# Universal Iranian Data Extraction (v3.3.3)`).
- `tests/unit/test_extraction.py:84` extraction test fixture (`"IP: 192.168.1.1, version 3.3.3, port 8080, ..."`).
- `tests/regression/test_v331_regressions.py`, `test_v332_regressions.py`, `test_v333_calendar_fixes.py`, `tests/integration/test_calendar_extraction_v333.py` historical docstrings referencing `v3.3.1`/`v3.3.2`/`v3.3.3` subsystems.
- `benchmarks/calendar_benchmark.py` (`3.3.3` calendar baseline benchmark) and `baseline_comparison` notes in `benchmarks/gui_benchmark.py` and `benchmarks/masking_benchmark.py`.
- `parsikit-3.3.1-release.zip` root archive (historical artifact; excluded from sdist via `MANIFEST.in`).

## 11. Build Verification Results

- **Static Build Metadata & Config Checks (`Passed`)**:
  - `tomllib.load(open("pyproject.toml", "rb"))`: parsed cleanly (`name="parsikit"`, `version="3.3.4"`, `requires-python=">=3.10"`, `license={"text": "MIT"}`, `urls`, `optional-dependencies.pydantic`).
  - `ast.parse(open("setup.py").read())`: parsed cleanly (`version="3.3.4"`, `python_requires=">=3.10"`, `license="MIT"`).
  - `python3 -m compileall -q parsikit benchmarks tests examples scripts`: Exit `0`.
- **Live Distribution Build & Metadata Check (`Environment-blocked` / `Not executed`)**:
  - `python3 -m build`: **Environment-blocked** (`No module named build`, `setuptools`, `wheel`, `pip`, or `ensurepip` installed in container).
  - `python3 -m twine check dist/*`: **Environment-blocked** (`No module named twine`; no `dist/` built).
  - Clean wheel installation check (`pip install dist/*.whl`): **Environment-blocked** (`pip` and `dist/*.whl` unavailable).

## 12. Wheel Metadata

- **Declared Source Configuration (`pyproject.toml` & `setup.py`)**:
  - `Name: parsikit`, `Version: 3.3.4`, `Requires-Python: >=3.10`, `License: MIT`, zero mandatory `Requires-Dist`, `Provides-Extra: pydantic` (`pydantic>=2.0`), `Project-URL` entries (`Homepage`, `Documentation`, `Repository`, `Issues`), `include-package-data = true`, and explicit JSON `package-data` for `parsikit/calendar/datasets/` and `parsikit/calendar/locales/`.
- **Built `.whl` Inspection**: **Environment-blocked / Not executed** locally because `build` and `wheel` are not installed in the container. Must execute via GitHub Actions CI or a local build environment (`python -m build && unzip -l dist/*.whl && twine check dist/*`).

## 13. Source Distribution Metadata

- **Declared Source Configuration (`MANIFEST.in` & `pyproject.toml`)**:
  - Includes `LICENSE`, `README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `CHANGELOG.md`, `pyproject.toml`, `setup.py`, and `recursive-include parsikit *.py *.json`.
  - Excludes `tests/`, `docs/`, `examples/`, `__pycache__/`, `.pytest_cache/`, `*.py[cod]`, `.DS_Store`, `.env*`, `.gitignore`, `.coverage`, `*.log`, `*.zip`, `*.tar.gz`, `*.whl`.
- **Built `.tar.gz` Inspection**: **Environment-blocked / Not executed** locally because `build` is not installed in the container. Must execute in CI before release tagging.

## 14. Test Results

Verified on `Python 3.11.2` (`Linux x86_64`):

| Category | Command / Scope | Passed | Failed | Skipped | Status |
|---|---|---:|---:|---:|---|
| Legacy root suite | `python3 test.py -v` | 23 | 0 | 0 | **Passed** |
| Modular suite (`unittest`) | `python3 -m unittest discover -s tests -v` | 298 | 0 | 11 | **Passed** (309 total) |
| Runnable examples | `for f in examples/*.py; do python3 "$f"; done` | 5 | 0 | 0 | **Passed** |
| Workspace hub syntax | `node --check server.js` | 1 | 0 | 0 | **Passed** |
| Benchmarks (`--json`) | `gui_benchmark.py`, `masking_benchmark.py`, `calendar_benchmark.py` | 3 | 0 | 0 | **Passed** |
| Skipped tests (included in 11 above) | `tests/unit/test_pydantic.py` (`9` skipped, no `pydantic`), `test_real_tkinter_entry_and_text_widgets` (`1` skipped, no `tkinter`/`DISPLAY`), `test_real_qt_offscreen_widgets` (`1` skipped, no `PySide6`/`PyQt6`/`PySide2`/`PyQt5`) | 0 | 0 | 11 | **Skipped** (optional deps/GUI absent) |
| `pytest` CLI | `pytest -v tests` | — | — | — | **Environment-blocked** (`pytest` not installed) |
| Python `3.10`, `3.12`, `3.13` matrices | `/usr/bin/python3.10`, `python3.12`, `python3.13` | — | — | — | **Environment-blocked** (`3.10` `libexpat XML_SetHashSalt16Bytes` symbol error; `3.12`/`3.13` absent) |
| PyPI publication | `twine upload` | — | — | — | **Not executed** (explicitly prohibited) |

## 15. Documentation Validation Results

- Command: `python3 scripts/validate_docs.py`
- Scope verified:
  - All 4 root READMEs (`README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`) present, non-empty, cross-linked, containing `3.3.4`, `bind_persian_input`, `mask_mobile`, and official docs URL.
  - `docs/README.md` links all 4 root READMEs and indexes `RELEASE_AUDIT_3.3.4.md` alongside 3.3.4 remediation reports and historical audits.
  - `CHANGELOG.md` contains `## [3.3.4]` with all historical release headers intact.
  - All `100` localized documentation pages (`25` canonical pages × `4` languages: `en`, `fa`, `fa-AF`, `tg`) pass script validation (`fa`/`fa-AF` Perso-Arabic, `tg` Cyrillic), draft-placeholder checks, stale `3.3.2`/`3.3.3` leak checks, API contract checks, and `0` broken internal Markdown links across root and `docs/` (`260` internal Markdown links checked).
- Outcome: **Passed** (Exit `0`).

## 16. Known Limitations

1. Container has `Python 3.11.2` only (`/usr/bin/python3.10` fails dynamic linking on `XML_SetHashSalt16Bytes`; `3.12` and `3.13` are absent).
2. Packaging & test tools (`pip`, `setuptools`, `wheel`, `build`, `twine`, `pytest`) are not installed in this container.
3. Optional runtime dependencies (`pydantic>=2.0`, `tkinter`, `customtkinter`, `PySide6`/`PyQt6`) and GUI display servers are not installed in this container (`11` tests cleanly skipped).

## 17. Remaining Release Risks

Before tagging `v3.3.4` or uploading to PyPI, the GitHub Actions workflow (`.github/workflows/ci.yml`) or a clean release workstation MUST execute and confirm green status for:

1. `python -m build` and `python -m twine check dist/*`.
2. Clean virtual-environment installation from `dist/parsikit-3.3.4-py3-none-any.whl` and `dist/parsikit-3.3.4.tar.gz`, verifying `parsikit.__version__ == "3.3.4"` and all 13 packaged `calendar/` JSON files.
3. Full test matrix across Python `3.10`, `3.11`, `3.12`, and `3.13` including `pydantic>=2.0` (`test_pydantic.py`), plus real desktop/offscreen `tkinter` and `PySide6`/`PyQt6` integration tests (`test_gui_integration.py`).

## 18. PyPI Publication Confirmation

- **No PyPI publication occurred.** No `twine upload`, test-PyPI upload, credentials configuration, or package distribution upload was performed.

---

## Final Release Checklist

- [x] Authoritative package version synchronized to `3.3.4` across `parsikit/__init__.py`, `pyproject.toml`, and `setup.py`.
- [x] `parsikit.__version__` returns `"3.3.4"` (`Python >=3.10`, MIT license, zero mandatory deps preserved).
- [x] All 5 README files (`README.md`, `README.fa.md`, `README.fa-AF.md`, `README.tg.md`, `docs/README.md`) synchronized with `3.3.4`.
- [x] Localized 4-language documentation (`en`, `fa`, `fa-AF`, `tg`) and `docs/development/` metadata updated to `3.3.4`.
- [x] `CHANGELOG.md` updated with `## [3.3.4]` (no fabricated release date) and historical sections preserved.
- [x] Historical references, test fixtures, and prior audit/remediation reports preserved untouched.
- [x] `scripts/validate_docs.py`, `unittest` (`298 passed, 0 failed, 11 skipped`), `test.py` (`23 passed`), and all `examples/*.py` (`5 passed`) verified after final edits.
- [ ] Clean environment / CI run of `python -m build`, `twine check dist/*`, wheel install test, `pydantic>=2.0`, real Tk/Qt offscreen tests, and Python `3.10`/`3.12`/`3.13` matrix (blocked in local container; configured in `.github/workflows/ci.yml`).
- [x] Confirmed zero PyPI upload occurred.
