# Rule-based transaction categorizer: 14 spending categories, matched by
# case-insensitive substring rules against the transaction description.
# Real bank statements wrap merchant names in noise ("SQ *STARBUCKS #4471",
# "PURCHASE AUTHORIZED ON 03/14 UBER TRIP") -- substring matching anywhere
# in the description is robust to that prefix/suffix noise without needing
# to parse it. Transactions matching no rule are flagged needs_review
# rather than guessed at.

CATEGORY_RULES = {
    "Groceries": [
        "kroger", "safeway", "whole foods", "trader joe", "aldi", "publix",
        "wegmans", "grocery", "supermarket"
    ],
    "Dining": [
        "starbucks", "mcdonald", "chipotle", "doordash", "uber eats",
        "grubhub", "restaurant", "cafe", "pizza", "chick-fil-a"
    ],
    "Transportation": [
        "uber trip", "lyft", "shell oil", "chevron", "exxon", "parking",
        "transit authority", "metro card", "conoco"
    ],
    "Utilities": [
        "electric co", "water utility", "gas company", "pg&e", "con edison",
        "comcast", "xfinity", "at&t internet", "verizon fios"
    ],
    "Rent/Mortgage": [
        "rent payment", "mortgage", "property mgmt", "landlord", "apartments llc"
    ],
    "Entertainment": [
        "netflix", "hulu", "disney+", "amc theatres", "cinemark",
        "ticketmaster", "spotify"
    ],
    "Shopping": [
        "amazon.com", "target", "best buy", "macy's", "ebay", "nike.com", "ikea"
    ],
    "Healthcare": [
        "pharmacy", "cvs/pharm", "walgreens", "medical clinic", "dental care",
        "urgent care"
    ],
    "Insurance": [
        "geico", "progressive ins", "state farm", "allstate", "insurance premium"
    ],
    "Subscriptions": [
        "planet fitness", "gym membership", "adobe", "microsoft365",
        "icloud storage", "audible"
    ],
    "Travel": [
        "delta air", "united airlines", "southwest air", "expedia", "airbnb",
        "marriott", "hilton hotels"
    ],
    "Income": [
        "payroll dep", "direct deposit", "salary payment"
    ],
    "Transfers": [
        "zelle transfer", "venmo transfer", "external transfer", "acct transfer"
    ],
    "Fees & Charges": [
        "overdraft fee", "atm fee", "monthly maintenance fee", "late fee",
        "service charge"
    ],
}

CATEGORY_NAMES = list(CATEGORY_RULES.keys())

_LOOKUP = [
    (category, keyword)
    for category, keywords in CATEGORY_RULES.items()
    for keyword in keywords
]


def categorize(description: str):
    """Returns (category_name, needs_review) for a transaction description."""
    text = (description or "").lower()
    for category, keyword in _LOOKUP:
        if keyword in text:
            return category, False
    return None, True
