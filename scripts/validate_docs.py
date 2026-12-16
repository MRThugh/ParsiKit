#!/usr/bin/env python3
"""
ParsiKit Documentation Completeness & Link Validation Engine (v3.3.4)
Author: Ali Kamrani (MRThugh)

Validates:
1. Presence and integrity of all four root README editions (en, fa, fa-AF, tg).
2. Language selector matrices across all root READMEs.
3. 100% 1-to-1 page coverage across all 4 documentation directories (docs/en, docs/fa, docs/fa-AF, docs/tg).
4. Content non-emptiness, minimum size, and absence of unresolved draft placeholders.
5. Regional character/script verification (e.g. Cyrillic for Tajik, Perso-Arabic for fa & fa-AF).
6. Comprehensive internal Markdown link resolution (0 broken links).
7. Official repository and documentation portal URLs.
"""

import sys
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

LANGUAGES = {
    "en": {"name": "English", "dir": "LTR", "script": "latin"},
    "fa": {"name": "Iranian Persian", "dir": "RTL", "script": "persian"},
    "fa-AF": {"name": "Afghan Dari", "dir": "RTL", "script": "dari"},
    "tg": {"name": "Tajikistan Tajik", "dir": "LTR", "script": "cyrillic"},
}

CANONICAL_DOC_PAGES = [
    "index.md",
    "installation.md",
    "quickstart.md",
    "faq.md",
    "troubleshooting.md",
    "api/index.md",
    "api/cache.md",
    "api/calendar.md",
    "api/datetime.md",
    "api/dev_and_gui.md",
    "api/extraction.md",
    "api/models.md",
    "api/number_and_currency.md",
    "api/reshaper.md",
    "api/text.md",
    "api/validators.md",
    "guides/forms_and_security.md",
    "guides/gui_integration.md",
    "guides/web_backends.md",
    "tutorials/calendar.md",
    "tutorials/datetime.md",
    "tutorials/models.md",
    "tutorials/numbers_and_currency.md",
    "tutorials/text_processing.md",
    "tutorials/validation.md",
]

ROOT_READMES = {
    "en": "README.md",
    "fa": "README.fa.md",
    "fa-AF": "README.fa-AF.md",
    "tg": "README.tg.md",
}

FORBIDDEN_PLACEHOLDER_PATTERNS = [
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"\bFIXME\b", re.IGNORECASE),
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"\bLOREM\s+IPSUM\b", re.IGNORECASE),
    re.compile(r"TRANSLATION\s+MISSING", re.IGNORECASE),
    re.compile(r"COMING\s+SOON", re.IGNORECASE),
    re.compile(r"PLACEHOLDER_(CONTENT|TEXT)", re.IGNORECASE),
]

def check_root_readmes():
    errors = []
    print("--> Checking 4 Root README files...")
    for lang, fname in ROOT_READMES.items():
        fpath = ROOT_DIR / fname
        if not fpath.exists():
            errors.append(f"Missing root README file: {fname}")
            continue
        
        content = fpath.read_text(encoding="utf-8")
        if len(content.strip()) < 1000:
            errors.append(f"Root README {fname} is too short ({len(content)} bytes)")
            
        # Check for forbidden draft placeholders
        for pattern in FORBIDDEN_PLACEHOLDER_PATTERNS:
            if pattern.search(content):
                errors.append(f"Forbidden draft placeholder matching '{pattern.pattern}' found in {fname}")
                
        # Check cross-links to other READMEs
        for other_lang, other_fname in ROOT_READMES.items():
            if other_fname not in content and other_fname != fname:
                errors.append(f"{fname} lacks link or reference to {other_fname}")
                
        # Check official website link
        if "https://mrthugh.github.io/parsikit-website/" not in content:
            errors.append(f"{fname} lacks official website link 'https://mrthugh.github.io/parsikit-website/'")
            
        # Check version 3.3.4
        if "3.3.4" not in content:
            errors.append(f"{fname} lacks version 3.3.4 reference")
            
    return errors

def check_doc_coverage():
    errors = []
    print("--> Checking 4-language documentation page coverage...")
    docs_dir = ROOT_DIR / "docs"
    
    for lang in LANGUAGES:
        lang_dir = docs_dir / lang
        if not lang_dir.exists():
            errors.append(f"Missing documentation directory: docs/{lang}")
            continue
            
        for page in CANONICAL_DOC_PAGES:
            page_path = lang_dir / page
            if not page_path.exists():
                errors.append(f"Missing documentation page: docs/{lang}/{page}")
                continue
                
            content = page_path.read_text(encoding="utf-8")
            if len(content.strip()) < 150:
                errors.append(f"Documentation page too short: docs/{lang}/{page} ({len(content)} bytes)")
                
            for pattern in FORBIDDEN_PLACEHOLDER_PATTERNS:
                if pattern.search(content):
                    errors.append(f"Forbidden draft placeholder matching '{pattern.pattern}' found in docs/{lang}/{page}")
                    
            # Script-specific validation
            if lang == "tg":
                # Check for Cyrillic characters
                if not re.search(r"[\u0400-\u04FF]", content):
                    errors.append(f"docs/tg/{page} has no Cyrillic text! Must be in standard Tajik Cyrillic.")
            elif lang in ("fa", "fa-AF"):
                # Check for Arabic/Persian characters
                if not re.search(r"[\u0600-\u06FF]", content):
                    errors.append(f"docs/{lang}/{page} has no Persian/Arabic characters!")
                    
    return errors

def check_internal_markdown_links():
    errors = []
    print("--> Validating all internal Markdown links...")
    md_files = list(ROOT_DIR.glob("*.md")) + list((ROOT_DIR / "docs").rglob("*.md"))
    link_pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    checked_count = 0
    
    for f in md_files:
        content = f.read_text(encoding="utf-8")
        for m in link_pattern.finditer(content):
            target = m.group(2).strip()
            # Ignore web links and email
            if target.startswith(("http://", "https://", "mailto:", "#", "tel:")):
                continue
                
            # Strip anchors and query params
            clean_target = target.split("#")[0].split("?")[0]
            if not clean_target:
                continue
                
            resolved = (f.parent / clean_target).resolve()
            checked_count += 1
            if not resolved.exists():
                errors.append(f"Broken link in {f.relative_to(ROOT_DIR)}: [{m.group(1)}]({target}) -> {clean_target} not found")
                
    print(f"    Verified {checked_count} internal Markdown links.")
    return errors

def check_api_and_consistency():
    errors = []
    print("--> Checking 4-language API parity and anti-regression rules...")

    # 1. Every root README must cover both GUI binding and masking
    for _lang, fname in ROOT_READMES.items():
        content = (ROOT_DIR / fname).read_text(encoding="utf-8")
        if "bind_persian_input" not in content:
            errors.append(f"{fname} is missing bind_persian_input GUI documentation")
        if "mask_mobile" not in content:
            errors.append(f"{fname} is missing mask_mobile masking documentation")

    # 1b. Validate docs/README.md hub links and audit/remediation report references
    docs_hub = ROOT_DIR / "docs" / "README.md"
    if not docs_hub.exists():
        errors.append("Missing docs/README.md hub file")
    else:
        hub_txt = docs_hub.read_text(encoding="utf-8")
        if len(hub_txt.strip()) < 1000:
            errors.append(f"docs/README.md is too short ({len(hub_txt)} bytes)")
        for fname in ROOT_READMES.values():
            if fname not in hub_txt:
                errors.append(f"docs/README.md lacks link or reference to {fname}")
        if "3.3.4" not in hub_txt:
            errors.append("docs/README.md lacks version 3.3.4 reference")
        for report_name in (
            "RELEASE_AUDIT_3.3.4.md",
            "AUDIT_GUI_MASKING_3.3.4.md",
            "DOCUMENTATION_AUDIT_3.3.4.md",
            "FINAL_REMEDIATION_REPORT_3.3.4.md",
        ):
            if report_name not in hub_txt:
                errors.append(f"docs/README.md lacks reference to development/{report_name}")

    # 1c. Validate CHANGELOG.md has [3.3.4] release section
    changelog_path = ROOT_DIR / "CHANGELOG.md"
    if not changelog_path.exists():
        errors.append("Missing CHANGELOG.md")
    else:
        changelog_txt = changelog_path.read_text(encoding="utf-8")
        if "## [3.3.4]" not in changelog_txt:
            errors.append("CHANGELOG.md is missing '## [3.3.4]' section")

    # 2. Stale/incorrect API documentation patterns banned across localized docs
    banned_gui_patterns = [
        (re.compile(r'digit_style[^"\n]*["\']auto["\']'), "stale digit_style='auto' claim"),
        (re.compile(r'input_type\s*=\s*["\']card["\']'), "invalid input_type='card' (use 'card_number')"),
        (re.compile(r'input_type\s*=\s*["\']mobile["\']'), "invalid input_type='mobile'"),
        (re.compile(r'enable_shortcuts\s*:\s*bool\s*=\s*True'), "wrong enable_shortcuts default (must be False)"),
    ]
    banned_mask_false_claims = [
        (re.compile(r'(?<!not\s)full\s+RFC\s*5322\s+validation', re.IGNORECASE), "false claim of full RFC 5322 validation"),
        (re.compile(r'(?:mask_card|mask_national_code)[^\n]*(?<!not\s)(?:runs|validates|checks)\s+(?:Luhn|modulo-11)', re.IGNORECASE), "false claim of Luhn/modulo-11 checksum validation in masking"),
    ]
    required_input_types = ("text", "national_code", "card_number", "postal_code", "sheba")

    for lang in LANGUAGES:
        for rel in (
            "index.md",
            "installation.md",
            "troubleshooting.md",
            "faq.md",
            "guides/forms_and_security.md",
            "api/index.md",
            "api/reshaper.md",
        ):
            doc_txt = (ROOT_DIR / "docs" / lang / rel).read_text(encoding="utf-8")
            for stale_ver in ("3.3.2", "3.3.3"):
                if stale_ver in doc_txt:
                    errors.append(f"docs/{lang}/{rel} references stale version {stale_ver}")

        dev_gui_doc = (ROOT_DIR / "docs" / lang / "api/dev_and_gui.md").read_text(encoding="utf-8")
        for itype in required_input_types:
            if f'"{itype}"' not in dev_gui_doc:
                errors.append(f"docs/{lang}/api/dev_and_gui.md missing supported input_type '{itype}'")
        if "CTkTextbox" not in dev_gui_doc:
            errors.append(f"docs/{lang}/api/dev_and_gui.md missing CTkTextbox widget support")

        for rel in ("api/dev_and_gui.md", "guides/gui_integration.md"):
            txt = (ROOT_DIR / "docs" / lang / rel).read_text(encoding="utf-8")
            for pat, reason in banned_gui_patterns:
                if pat.search(txt):
                    errors.append(f"docs/{lang}/{rel} contains {reason}")

        for rel in ("api/text.md", "troubleshooting.md", "tutorials/text_processing.md"):
            txt = (ROOT_DIR / "docs" / lang / rel).read_text(encoding="utf-8")
            if "0912***678" in txt and "0912***6789" not in txt:
                errors.append(f"docs/{lang}/{rel} documents deprecated 10-digit mobile leak '0912***678'")

        text_api_doc = (ROOT_DIR / "docs" / lang / "api/text.md").read_text(encoding="utf-8")
        if "***@***" not in text_api_doc or "mask_email" not in text_api_doc:
            errors.append(f"docs/{lang}/api/text.md missing updated mask_email '***@***' domain/control-char documentation")
        if "RFC 5322" not in text_api_doc:
            errors.append(f"docs/{lang}/api/text.md missing explicit non-RFC-5322 structural scope caveat")
        for pat, reason in banned_mask_false_claims:
            if pat.search(text_api_doc):
                errors.append(f"docs/{lang}/api/text.md contains {reason}")

        ts_doc = (ROOT_DIR / "docs" / lang / "troubleshooting.md").read_text(encoding="utf-8")
        for sym in ("is_jalali_leap", "mask_mobile", "mask_email", "***@***", "bind_persian_input"):
            if sym not in ts_doc:
                errors.append(f"docs/{lang}/troubleshooting.md missing required section covering '{sym}'")

        tp_doc = (ROOT_DIR / "docs" / lang / "tutorials/text_processing.md").read_text(encoding="utf-8")
        if "mask_mobile" not in tp_doc:
            errors.append(f"docs/{lang}/tutorials/text_processing.md missing masking section")

    return errors


def validate_all():
    all_errors = []
    all_errors.extend(check_root_readmes())
    all_errors.extend(check_doc_coverage())
    all_errors.extend(check_internal_markdown_links())
    all_errors.extend(check_api_and_consistency())
    
    if all_errors:
        print("\n❌ DOCUMENTATION VALIDATION FAILED WITH ERRORS:")
        for err in all_errors:
            print(f"  - {err}")
        return False
        
    print("\n✅ ALL FOUR-LANGUAGE DOCUMENTATION CHECKS PASSED PERFECTLY!")
    print(f"  - 4 Root READMEs verified ({', '.join(ROOT_READMES.values())})")
    print(f"  - 4 Language editions verified (en, fa, fa-AF, tg)")
    print(f"  - Total {len(CANONICAL_DOC_PAGES) * 4} localized documentation pages verified (100% coverage)")
    print("  - Zero broken internal Markdown links detected.")
    return True

def validate():
    return validate_all()

validate_all_docs = validate_all

if __name__ == "__main__":
    success = validate()
    sys.exit(0 if success else 1)
