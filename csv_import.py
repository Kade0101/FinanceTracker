import csv
from operator import index
from pathlib import Path
import re
from vendor_alias_manager import load_vendor_aliases

VENDOR_ALIASES = load_vendor_aliases()


def _build_alias_pattern(aliases):
    """Combine every alias into one precompiled regex.

    Compiling a pattern per alias per description is far too slow once
    the alias list grows past Python's internal regex cache (512).
    """
    alias_to_canonical = {}

    for canonical_name, alias_list in aliases.items():
        for alias in alias_list:
            alias_to_canonical.setdefault(
                alias.casefold(), canonical_name
            )

    if not alias_to_canonical:
        return None, {}

    # Longest aliases first so e.g. "woolworths metro" wins
    # over "woolworths" when both could match.
    sorted_aliases = sorted(alias_to_canonical, key=len, reverse=True) # Longest aliases first

    pattern = re.compile(
        r"^\s*("
        + "|".join(re.escape(alias) for alias in sorted_aliases)
        + r")(?!\w)",
        re.IGNORECASE
    )
    print(pattern)
    return pattern, alias_to_canonical


ALIAS_PATTERN, ALIAS_TO_CANONICAL = _build_alias_pattern(VENDOR_ALIASES)


TRANSACTION_TYPE_RULES = [
    # Employment income

    (
        "Employment Income",
        [
            r"\bSALARY(?:\s+DEPOSIT)?\b",
            r"\bWAGES?\b",
            r"\bPAYROLL\b",
            r"\bPAY\s+DEPOSIT\b",
            r"\bEMPLOYMENT\s+INCOME\b",
            r"\bINCOME\b",
        ],
    ),


    # Internal transfers between your own accounts
    (
        "Internal Transfer",
        [
            r"\bINTERNAL TRANSFER\b",
        ],
    ),

    # Known tax refunds
    (
        "Tax Refund",
        [
            r"\bTAX REFUND\b",
            r"\bAUSTRALIA POST\b.*\bRECEIPT 44916\b",
        ],
    ),

    # Known crypto provider
    (
        "Crypto Sale",
        [
            r"\bCOINSPOT\b",
        ],
    ),

    # Known gambling provider; review the description before
    # treating every withdrawal as winnings.
    (
        "Gambling Winnings",
        [
            r"\bSPORTSBET\b.*\bWITHDRAWAL\b",
        ],
    ),
]


def classify_transaction(
    description: str,
    credit: float = 0.0,
    debit: float = 0.0,
) -> str:
    """Return a transaction type based on known description patterns."""
    text = (description or "").upper()

    # Don't classify outgoing payments as income types.
    if credit and credit > 0:
        for transaction_type, patterns in TRANSACTION_TYPE_RULES:
            if any(re.search(pattern, text) for pattern in patterns):
                return transaction_type

    return "Unclassified"


def normalise_vendor(description):

    description = description.strip()

    # Handle payroll descriptions.
    description = re.sub(
        r"\s+PA\s+PAYROLL\S*$",
        "",
        description,
        flags=re.IGNORECASE
    ).strip()

    # Handle existing Salary descriptions.
    payroll_match = re.search(
        r"\bSalary\s+(.+?)(?:\s+\d{1,2}/\d{1,2})?$",
        description,
        re.IGNORECASE
    )

    if payroll_match:
        description = payroll_match.group(1).strip()

    if ALIAS_PATTERN is not None:
        match = ALIAS_PATTERN.match(description)

        if match:
            return ALIAS_TO_CANONICAL[match.group(1).casefold()]

    return description.split(" - ")[0].strip()



def clean_description(description):

    # Identify payroll-related descriptions.
    payroll_keywords = (
        "salary",
        "wage",
        "wages",
        "payroll",
    )

    is_payroll = any(
        re.search(rf"\b{re.escape(keyword)}\b", description, re.IGNORECASE)
        for keyword in payroll_keywords
    )

    if is_payroll:
        # Remove the initial bank-generated salary deposit wording.
        description = re.sub(
            r"^Salary\s*-\s*Salary Deposit\s*-\s*",
            "Salary ",
            description,
            flags=re.IGNORECASE
        )

    description = re.sub(
        r"\bCard\s+\S+", "", description, flags=re.IGNORECASE
    )

    description = re.sub(
        r"\bReceipt\s+\d+",
        "",
        description,
        flags=re.IGNORECASE
    )

    description = re.sub(
        r"\s*-\s*Osko\b.*$",
        "",
        description,
        flags=re.IGNORECASE
    )
    
    # Remove Visa purchase metadata, including location and date.
    description = re.sub(
        r"\s*-\s*Visa Purchase\s*-\s*In\s+.*$",
        "",
        description,
        flags=re.IGNORECASE
    )

    # Remove trailing separators.
    description = re.sub(r"\s*-\s*$", "", description)

    description = re.sub(r"\s+", " ", description).strip()

    return description



def import_transactions(csv_path="TransactionList.csv"):
    csv_path = Path(csv_path)
    if not csv_path.is_absolute():
        csv_path = Path(__file__).resolve().parent / csv_path

    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)
        transactions = list(reader)

    for transaction in transactions:
        raw_description = strip_emojis(transaction["Description"])

        cleaned = clean_description(raw_description)

        # Keep the original description intact
        transaction["Cleaned_Description"] = cleaned

        # Extract the vendor from the cleaned description
        transaction["Vendor"] = normalise_vendor(cleaned)
        
        
        try:
            credit = float(transaction.get("Credit") or 0)
        except (ValueError, TypeError):
            credit = 0

        try:
            debit = float(transaction.get("Debit") or 0)
        except (ValueError, TypeError):
            debit = 0

        transaction["Transaction_Type"] = classify_transaction(
            raw_description,
            credit=credit,
            debit=debit,
        )


    return transactions

def import_transactions_debug_setting(csv_path="C:/Development/FinanceTracker-Ollama-Test/TransactionList.csv"):
    csv_path = Path(csv_path)
    if not csv_path.is_absolute():
        csv_path = Path(__file__).resolve().parent / csv_path

    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)
        print(reader.fieldnames) 
        transactions = list(reader)

    for transaction in transactions:
        date = transaction.get("Date")
        print(date)
        raw_description = strip_emojis(transaction["Description"])

        cleaned = clean_description(raw_description)

        # Keep the original description intact
        transaction["Cleaned_Description"] = cleaned

        # Extract the vendor from the cleaned description
        transaction["Vendor"] = normalise_vendor(cleaned)
        
        
        try:
            credit = float(transaction.get("Credit") or 0)
        except (ValueError, TypeError):
            credit = 0

        try:
            debit = float(transaction.get("Debit") or 0)
        except (ValueError, TypeError):
            debit = 0

        transaction["Transaction_Type"] = classify_transaction(
            raw_description,
            credit=credit,
            debit=debit,
        )


    return transactions

def repair_mojibake(text: str) -> str:
    """Repair text that was decoded as Latin-1 instead of UTF-8."""
    try:
        return text.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text



def strip_emojis(text: str) -> str:
    """Repair common encoding issues and remove emoji or mojibake fragments."""
    text = repair_mojibake(text)

    # Remove actual emoji characters and related Unicode selectors/joiners.
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E6-\U0001F1FF"
        "\U00002700-\U000027BF"
        "\U0001F900-\U0001F9FF"
        "\U0001FA70-\U0001FAFF"
        "\U00002600-\U000026FF"
        "\U0000FE0E-\U0000FE0F"
        "\U0001F3FB-\U0001F3FF"
        "\U0000200D"
        "]+"
    )
    text = emoji_pattern.sub("", text)

    # Remove common mojibake fragments left when decoding cannot be reversed.
    mojibake_pattern = re.compile(
        r"(?:ðŸ|ï¸|â˜|â€|\\x[89A-Fa-f][0-9A-Fa-f])"
        r"[^\s-]*"
    )
    text = mojibake_pattern.sub("", text)

    return " ".join(text.split())

