"""Mock data for fraud detection demo."""

from typing import Optional
from datetime import datetime, date

# Mock customer database
CUSTOMERS = {
    "07700900123": {
        "customer_id": "CUST001",
        "phone": "07700900123",
        "name": "James Mitchell",
        "date_of_birth": "1982-07-22",
        "postcode": "SW1A 1AA",
        "card_last_four": "4829",
        "card_status": "blocked",
        "security_answer": "max",  # Pet's name
        "account_number_last_four": "7834",
    },
    "07700900456": {
        "customer_id": "CUST002",
        "phone": "07700900456",
        "name": "James Wilson",
        "date_of_birth": "1990-07-22",
        "postcode": "M1 1AE",
        "card_last_four": "9156",
        "card_status": "blocked",
        "security_answer": "manchester",  # City of birth
        "account_number_last_four": "2341",
    },
    "default": {
        "customer_id": "CUST003",
        "phone": "07700900789",
        "name": "Emma Thompson",
        "date_of_birth": "1978-11-08",
        "postcode": "B1 1AA",
        "card_last_four": "3847",
        "card_status": "blocked",
        "security_answer": "rover",  # Pet's name
        "account_number_last_four": "9912",
    }
}

# Mock flagged transactions
FLAGGED_TRANSACTIONS = {
    "CUST001": {
        "transaction_id": "TXN789456",
        "amount": 847.99,
        "currency": "GBP",
        "merchant": "TechWorld Electronics",
        "merchant_category": "Electronics",
        "location": "London, UK",
        "timestamp": "2024-12-28T14:32:00Z",
        "card_present": True,
        "online": False,
        "reason_flagged": "Unusual high value purchase",
    },
    "CUST002": {
        "transaction_id": "TXN123789",
        "amount": 2500.00,
        "currency": "GBP",
        "merchant": "CryptoInvest Platform",
        "merchant_category": "Investment/Cryptocurrency",
        "location": "Online",
        "timestamp": "2024-12-29T09:15:00Z",
        "card_present": False,
        "online": True,
        "reason_flagged": "Known scam merchant pattern",
    },
    "CUST003": {
        "transaction_id": "TXN456123",
        "amount": 199.99,
        "currency": "GBP",
        "merchant": "Amazon UK",
        "merchant_category": "Online Retail",
        "location": "Online",
        "timestamp": "2024-12-29T16:45:00Z",
        "card_present": False,
        "online": True,
        "reason_flagged": "Multiple rapid transactions",
    }
}

# Known scam merchants database
SCAM_MERCHANTS = {
    "CryptoInvest Platform": {
        "risk_level": "high",
        "scam_type": "investment_fraud",
        "reports": 1247,
        "description": "Known cryptocurrency investment scam targeting UK customers",
    },
    "QuickLoans Direct": {
        "risk_level": "high",
        "scam_type": "advance_fee_fraud",
        "reports": 892,
        "description": "Advance fee loan scam - requests upfront payment for loans never delivered",
    },
    "PrizeDraw Winners": {
        "risk_level": "high",
        "scam_type": "lottery_scam",
        "reports": 2341,
        "description": "Fake lottery/prize draw scam requesting bank details",
    },
    "HMRC Refund Services": {
        "risk_level": "critical",
        "scam_type": "impersonation_fraud",
        "reports": 5672,
        "description": "HMRC impersonation scam - fake tax refund claims",
    }
}


def get_customer_by_phone(phone_number: str) -> Optional[dict]:
    """
    Look up a customer by their phone number.

    Args:
        phone_number: The customer's phone number

    Returns:
        Customer details if found, None otherwise
    """
    # Clean phone number
    clean_phone = phone_number.replace(" ", "").replace("-", "")

    if clean_phone in CUSTOMERS:
        customer = CUSTOMERS[clean_phone].copy()
        # Don't return sensitive security answer in lookup
        customer.pop("security_answer", None)
        return customer

    # Return default customer for demo purposes
    return CUSTOMERS["default"].copy()


def verify_customer_identity(
    customer_id: str,
    name: Optional[str] = None,
    date_of_birth: Optional[str] = None,
    postcode: Optional[str] = None,
    security_answer: Optional[str] = None,
) -> dict:
    """
    Verify customer identity against stored records.

    Args:
        customer_id: The customer's unique ID (e.g., 'CUST001') - this is returned from get_customer_by_phone
        name: Customer's full name to verify
        date_of_birth: Customer's DOB in any common format (DD/MM/YYYY, YYYY-MM-DD, 15th March 1985, etc.)
        postcode: Customer's postcode
        security_answer: Answer to security question (pet's name)

    Returns:
        Verification result with match details
    """
    # Find customer by ID
    customer = None
    for c in CUSTOMERS.values():
        if c["customer_id"] == customer_id:
            customer = c
            break

    # Fallback: try to find by name if customer_id didn't match
    if not customer and name:
        for c in CUSTOMERS.values():
            if c["name"].lower().strip() == name.lower().strip():
                customer = c
                break

    # Fallback: try to find by name if customer_id looks like a name
    if not customer and customer_id and " " in customer_id:
        for c in CUSTOMERS.values():
            if c["name"].lower().strip() == customer_id.lower().strip():
                customer = c
                break

    if not customer:
        return {
            "verified": False,
            "error": "Customer not found",
            "matches": {}
        }

    matches = {}

    if name:
        # Flexible name matching - check if names are similar
        provided_name = name.lower().strip()
        stored_name = customer["name"].lower().strip()
        # Exact match or contained within
        matches["name"] = (provided_name == stored_name or
                          provided_name in stored_name or
                          stored_name in provided_name)

    if date_of_birth:
        matches["date_of_birth"] = _check_date_match(date_of_birth, customer["date_of_birth"])

    if postcode:
        clean_postcode = postcode.upper().replace(" ", "")
        stored_postcode = customer["postcode"].upper().replace(" ", "")
        matches["postcode"] = clean_postcode == stored_postcode

    if security_answer:
        matches["security_answer"] = (
            security_answer.lower().strip() == customer["security_answer"].lower().strip()
        )

    # Count correct answers
    correct_count = sum(1 for v in matches.values() if v)
    total_checked = len(matches)

    # If only 1 piece of info provided, ask for more
    if total_checked < 2:
        return {
            "verified": False,
            "matches": matches,
            "correct_count": correct_count,
            "total_checked": total_checked,
            "customer_id": customer["customer_id"],
            "message": "Need more information to verify. Please ask for date of birth, postcode, and pet's name.",
            "need_more_info": True
        }

    # For demo: verify if at least 2 pieces match (relaxed from requiring DOB or security answer)
    verified = correct_count >= 2

    return {
        "verified": verified,
        "matches": matches,
        "correct_count": correct_count,
        "total_checked": total_checked,
        "customer_id": customer["customer_id"],
        "message": "Identity verified successfully" if verified else "Identity verification failed - please try again"
    }


def _check_date_match(provided_dob: str, stored_dob: str) -> bool:
    """
    Check if a provided date of birth matches the stored one.
    Handles multiple formats: YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY, verbal dates like "15th March 1985"

    Args:
        provided_dob: The date provided by the user in any format
        stored_dob: The stored date in YYYY-MM-DD format

    Returns:
        True if dates match, False otherwise
    """
    import re

    # Parse stored date (YYYY-MM-DD)
    try:
        stored_parts = stored_dob.split("-")
        stored_year = int(stored_parts[0])
        stored_month = int(stored_parts[1])
        stored_day = int(stored_parts[2])
    except (ValueError, IndexError):
        return False

    # Clean the provided date
    provided = provided_dob.strip().lower()

    # Month name mapping
    month_names = {
        'january': 1, 'jan': 1,
        'february': 2, 'feb': 2,
        'march': 3, 'mar': 3,
        'april': 4, 'apr': 4,
        'may': 5,
        'june': 6, 'jun': 6,
        'july': 7, 'jul': 7,
        'august': 8, 'aug': 8,
        'september': 9, 'sep': 9, 'sept': 9,
        'october': 10, 'oct': 10,
        'november': 11, 'nov': 11,
        'december': 12, 'dec': 12,
    }

    # Try various formats

    # Format: YYYY-MM-DD
    if re.match(r'^\d{4}-\d{1,2}-\d{1,2}$', provided):
        parts = provided.split('-')
        return int(parts[0]) == stored_year and int(parts[1]) == stored_month and int(parts[2]) == stored_day

    # Format: DD/MM/YYYY or DD-MM-YYYY
    match = re.match(r'^(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})$', provided)
    if match:
        day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
        return day == stored_day and month == stored_month and year == stored_year

    # Format: DD/MM/YY or DD-MM-YY
    match = re.match(r'^(\d{1,2})[/\-](\d{1,2})[/\-](\d{2})$', provided)
    if match:
        day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
        # Assume 19xx for years > 30, 20xx for years <= 30
        full_year = 1900 + year if year > 30 else 2000 + year
        return day == stored_day and month == stored_month and full_year == stored_year

    # Format: "15th March 1985", "15 March 1985", "March 15 1985", "March 15th 1985"
    # Remove ordinal suffixes
    cleaned = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', provided)

    # Try: day month year
    match = re.match(r'^(\d{1,2})\s+([a-z]+)\s+(\d{4})$', cleaned)
    if match:
        day = int(match.group(1))
        month_name = match.group(2)
        year = int(match.group(3))
        month = month_names.get(month_name)
        if month:
            return day == stored_day and month == stored_month and year == stored_year

    # Try: month day year
    match = re.match(r'^([a-z]+)\s+(\d{1,2})\s+(\d{4})$', cleaned)
    if match:
        month_name = match.group(1)
        day = int(match.group(2))
        year = int(match.group(3))
        month = month_names.get(month_name)
        if month:
            return day == stored_day and month == stored_month and year == stored_year

    # Try: "the 15th of March 1985"
    match = re.match(r'^the\s+(\d{1,2})\s+of\s+([a-z]+)\s+(\d{4})$', cleaned)
    if match:
        day = int(match.group(1))
        month_name = match.group(2)
        year = int(match.group(3))
        month = month_names.get(month_name)
        if month:
            return day == stored_day and month == stored_month and year == stored_year

    return False


def get_flagged_transaction(customer_id: str) -> Optional[dict]:
    """
    Get the flagged transaction for a customer.

    Args:
        customer_id: The customer's unique ID

    Returns:
        Transaction details if found, None otherwise
    """
    return FLAGGED_TRANSACTIONS.get(customer_id)


def check_scam_merchant(merchant_name: str) -> dict:
    """
    Check if a merchant is in the known scam database.

    Args:
        merchant_name: The merchant name to check

    Returns:
        Scam information if found, clear status otherwise
    """
    # Exact match
    if merchant_name in SCAM_MERCHANTS:
        return {
            "is_known_scam": True,
            "merchant": merchant_name,
            **SCAM_MERCHANTS[merchant_name]
        }

    # Partial match
    merchant_lower = merchant_name.lower()
    for scam_name, scam_info in SCAM_MERCHANTS.items():
        if scam_name.lower() in merchant_lower or merchant_lower in scam_name.lower():
            return {
                "is_known_scam": True,
                "merchant": scam_name,
                **scam_info
            }

    return {
        "is_known_scam": False,
        "merchant": merchant_name,
        "risk_level": "low",
        "message": "No scam reports found for this merchant"
    }

