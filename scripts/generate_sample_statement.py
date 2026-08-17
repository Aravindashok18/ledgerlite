# Generates a realistic 12-month, ~3,000-row bank statement CSV. Merchant
# strings include the noisy prefixes/suffixes real statements have (card
# network prefixes, transaction IDs, "PURCHASE AUTHORIZED ON..."), and a
# deliberate slice of the rows are generic entries with no identifiable
# merchant (ACH refs, checks, misc POS terminals) that a keyword rule
# engine genuinely cannot resolve -- so the auto-categorization rate
# measured by scripts/benchmark_import.py is real, not guaranteed 100%.
import csv
import random
import sys
from datetime import date, timedelta

random.seed(42)

MERCHANTS_BY_CATEGORY = {
    "Groceries": ["KROGER #4471", "SAFEWAY STORE 0231", "WHOLE FOODS MKT #10293", "TRADER JOE'S #145", "ALDI 70234", "PUBLIX #0492", "WEGMANS #83"],
    "Dining": ["SQ *STARBUCKS #4471", "MCDONALD'S F3921", "CHIPOTLE 2846", "DOORDASH*CHIPOTLE", "GRUBHUB*LOCAL RESTAURANT", "TST* CAFE DOWNTOWN", "CHICK-FIL-A #02931"],
    "Transportation": ["UBER TRIP HELP.UBER.COM", "LYFT RIDE THU", "SHELL OIL 57492038", "CHEVRON 00293845", "PARKING METER DOWNTOWN", "METRO CARD RELOAD", "CONOCO 4471"],
    "Utilities": ["PG&E WEB PAYMENT", "COMCAST CABLE COMM", "XFINITY *ONLINE PMT", "AT&T INTERNET SVC", "VERIZON FIOS", "CON EDISON ONLINE", "WATER UTILITY DIST 14"],
    "Rent/Mortgage": ["RENT PAYMENT - RIVERVIEW APARTMENTS LLC", "MORTGAGE PMT WELLS", "PROPERTY MGMT CO MONTHLY"],
    "Entertainment": ["NETFLIX.COM", "HULU *SUBSCRIPTION", "DISNEY+ MONTHLY", "AMC THEATRES #402", "CINEMARK USA", "TICKETMASTER EVENT", "SPOTIFY USA"],
    "Shopping": ["AMAZON.COM*A1B2C3", "TARGET STORE #4471", "BEST BUY #392", "MACY'S DEPT STORE", "EBAY O*12345", "NIKE.COM ORDER", "IKEA US #10"],
    "Healthcare": ["CVS/PHARM #04471", "WALGREENS #2381", "MEDICAL CLINIC OF WESTSIDE", "DENTAL CARE ASSOCIATES", "URGENT CARE VISIT"],
    "Insurance": ["GEICO *AUTO INS", "PROGRESSIVE INS PMT", "STATE FARM INS", "ALLSTATE INSURANCE PREMIUM"],
    "Subscriptions": ["PLANET FITNESS #392", "GYM MEMBERSHIP FEE", "ADOBE *CREATIVE CLD", "MICROSOFT365 SUB", "ICLOUD STORAGE PLAN", "AUDIBLE*MEMBERSHIP"],
    "Travel": ["DELTA AIR LINES", "UNITED AIRLINES RES", "SOUTHWEST AIR", "EXPEDIA*TRIP", "AIRBNB PAYMENT", "MARRIOTT HOTELS", "HILTON HOTELS RES"],
    "Income": ["PAYROLL DEP ACME CORP", "DIRECT DEPOSIT EMPLR", "SALARY PAYMENT"],
    "Transfers": ["ZELLE TRANSFER TO J DOE", "VENMO TRANSFER", "EXTERNAL TRANSFER REF4471", "ACCT TRANSFER SAVINGS"],
    "Fees & Charges": ["OVERDRAFT FEE", "ATM FEE NON-NETWORK", "MONTHLY MAINTENANCE FEE", "LATE FEE ASSESSED", "SERVICE CHARGE"],
}

# Deliberately unresolvable by keyword matching -- no merchant name present.
GENERIC_UNRESOLVED = [
    "ACH DEBIT REF{n}", "CHECK {n}", "MISC DEBIT TXN {n}", "POS PURCHASE TERMINAL {n}",
    "WITHDRAWAL ATM #{n}", "ONLINE PMT REF {n}", "DEBIT CARD PURCHASE {n}",
    "RECURRING PMT VENDOR {n}", "WIRE TRANSFER OUT {n}", "PREAUTH DEBIT {n}"
]

AMOUNT_RANGES = {
    "Groceries": (15, 180), "Dining": (6, 65), "Transportation": (5, 90),
    "Utilities": (30, 220), "Rent/Mortgage": (900, 2400), "Entertainment": (8, 60),
    "Shopping": (10, 350), "Healthcare": (10, 300), "Insurance": (60, 280),
    "Subscriptions": (5, 55), "Travel": (80, 1200), "Income": (-3800, -1800),
    "Transfers": (-500, 500), "Fees & Charges": (5, 40),
}


def random_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))


def generate_rows(count, unresolved_ratio, end_date):
    start_date = end_date - timedelta(days=365)
    categories = list(MERCHANTS_BY_CATEGORY.keys())
    rows = []

    for i in range(count):
        d = random_date(start_date, end_date)
        if random.random() < unresolved_ratio:
            template = random.choice(GENERIC_UNRESOLVED)
            desc = template.format(n=random.randint(10000, 99999))
            amount = round(random.uniform(-200, 200), 2)
        else:
            cat = random.choice(categories)
            desc = random.choice(MERCHANTS_BY_CATEGORY[cat])
            lo, hi = AMOUNT_RANGES[cat]
            amount = round(random.uniform(lo, hi), 2)
            if cat == "Income":
                amount = -abs(amount)  # deposits shown as negative debits, positive credit convention aside
        rows.append((d.isoformat(), desc, amount))

    rows.sort(key=lambda r: r[0])
    return rows


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "description", "amount"])
        writer.writerows(rows)


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    out_path = sys.argv[2] if len(sys.argv) > 2 else "data/sample_statement.csv"
    import os
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    rows = generate_rows(count, unresolved_ratio=0.15, end_date=date(2026, 8, 1))
    write_csv(out_path, rows)
    print(f"Wrote {len(rows)} rows to {out_path}")
