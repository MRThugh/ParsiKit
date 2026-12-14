"""
parsikit
~~~~~~~~
A pure Python library for Persian data formatting, validation, and normalization.
"""

from parsikit.config import config, ParsiKitConfig
from parsikit.exceptions import (
    ParsiKitError, ValidationError, InvalidNationalCodeError, InvalidMobileError,
    InvalidCardNumberError, InvalidShebaError, InvalidPostalCodeError, InvalidPlateError,
    InvalidBillError
)
from parsikit.models import (
    PersianText, NationalCode, MobileNumber, FixedLine, BankCard, Sheba, VehiclePlate
)
from parsikit.text import (
    standardize_persian, strip_diacritics, is_persian, correct_keyboard_layout,
    persian_sort_key, persian_sorted, beautify_persian_spacing, extract_mobiles,
    extract_national_codes, words_to_number, slugify, clean_text, normalize_whitespace,
    convert_numbers, mask_mobile, mask_card, mask_national_code, mask_email,
    normalize_digits, smart_persian_spacing, expand_snippets
)
from parsikit.number import english_to_persian, persian_to_english, number_to_words
from parsikit.currency import (
    format_currency, rial_to_toman, toman_to_rial, format_currency_to_words,
    add_tax_and_toll, calculate_installments
)
from parsikit.validators import (
    is_valid_national_code, format_national_code, detect_national_code_location,
    is_valid_mobile, normalize_mobile, is_valid_landline, normalize_landline,
    detect_landline_province, is_valid_card_number, format_card_number,
    is_valid_sheba, format_sheba, extract_account_number_from_sheba,
    is_valid_corporate_id, detect_mobile_operator, detect_bank_from_card,
    detect_bank_from_sheba, is_valid_postal_code, format_postal_code,
    is_valid_bill_and_payment, extract_bill_details, is_valid_plate, parse_plate,
    format_plate, detect, BankDetails, BillDetails, PlateDetails
)
from parsikit.datetime import (
    gregorian_to_jalali, jalali_to_gregorian, format_jalali, get_jalali_month_name,
    is_jalali_leap, humanize_relative_time
)
from parsikit.reshaper import (
    reshape_for_graphics, reshape_paragraph_for_graphics
)
from parsikit.gui import bind_persian_input, unbind_persian_input

# Import dev utilities
from .dev import (
    pretty_print, inspect_text, debug_text, validate_batch, persian_repr, 
    setup_logging, pformat, persian_fstring
)

# Calendar Engine (v3.3.3)
from parsikit.calendar import (
    CalendarDate,
    CalendarEngine,
    CalendarMonthGrid,
    DatasetValidationReport,
    DaySummary,
    EventCategory,
    EventOccurrence,
    EventStatus,
    MonthInfo,
    MonthView,
    WeekDayInfo,
    YearInfo,
)

# Universal Iranian Data Extraction (v3.3.3)
from parsikit.extraction import (
    ExtractedMatch,
    IranianEntityType,
    extract_iranian_data,
)

__version__ = "3.3.3"
__all__ = [
    "__version__",
    # global config & exceptions
    "config",
    "ParsiKitConfig",
    "ParsiKitError",
    "ValidationError",
    "InvalidNationalCodeError",
    "InvalidMobileError",
    "InvalidCardNumberError",
    "InvalidShebaError",
    "InvalidPostalCodeError",
    "InvalidPlateError",
    "InvalidBillError",
    
    # OOP domain models
    "PersianText",
    "NationalCode",
    "MobileNumber",
    "FixedLine",
    "BankCard",
    "Sheba",
    "VehiclePlate",

    # text
    "standardize_persian",
    "strip_diacritics",
    "is_persian",
    "correct_keyboard_layout",
    "persian_sort_key",
    "persian_sorted",
    "beautify_persian_spacing",
    "extract_mobiles",
    "extract_national_codes",
    "words_to_number",
    "slugify",
    "clean_text",
    "normalize_whitespace",
    "convert_numbers",
    "mask_mobile",
    "mask_card",
    "mask_national_code",
    "mask_email",
    "normalize_digits",
    "smart_persian_spacing",
    "expand_snippets",
    
    # number
    "english_to_persian",
    "persian_to_english",
    "number_to_words",
    
    # currency
    "format_currency",
    "rial_to_toman",
    "toman_to_rial",
    "format_currency_to_words",
    "add_tax_and_toll",
    "calculate_installments",
    
    # validators
    "is_valid_national_code",
    "format_national_code",
    "detect_national_code_location",
    "is_valid_mobile",
    "normalize_mobile",
    "is_valid_landline",
    "normalize_landline",
    "detect_landline_province",
    "is_valid_card_number",
    "format_card_number",
    "is_valid_sheba",
    "format_sheba",
    "extract_account_number_from_sheba",
    "is_valid_corporate_id",
    "detect_mobile_operator",
    "detect_bank_from_card",
    "detect_bank_from_sheba",
    "is_valid_postal_code",
    "format_postal_code",
    "is_valid_bill_and_payment",
    "extract_bill_details",
    "is_valid_plate",
    "parse_plate",
    "format_plate",
    "detect",
    "BankDetails",
    "BillDetails",
    "PlateDetails",
    
    # datetime
    "gregorian_to_jalali",
    "jalali_to_gregorian",
    "format_jalali",
    "get_jalali_month_name",
    "is_jalali_leap",
    "humanize_relative_time",
    
    # reshaper
    "reshape_for_graphics",
    "reshape_paragraph_for_graphics",
    
    # gui
    "bind_persian_input",
    "unbind_persian_input",

    # dev utilities
    "pretty_print",
    "inspect_text",
    "debug_text",
    "validate_batch",
    "persian_repr",
    "setup_logging",
    "pformat",
    "persian_fstring",

    # calendar engine
    "CalendarEngine",
    "CalendarDate",
    "CalendarMonthGrid",
    "DatasetValidationReport",
    "DaySummary",
    "EventCategory",
    "EventOccurrence",
    "EventStatus",
    "MonthInfo",
    "MonthView",
    "WeekDayInfo",
    "YearInfo",

    # extraction
    "extract_iranian_data",
    "ExtractedMatch",
    "IranianEntityType",
]