# analyzer/pdf_parser.py

import pdfplumber
from decimal import Decimal
from datetime import datetime


# ── Categories ──────────────────────────────────────────────
CATEGORIES = {
    "airtime": [
        "bundle", "airtime", "safaricom data"
    ],
    "transport": [
        "uber", "bolt", "little", "matatu"
    ],
    "food": [
        "naivas", "quickmart", "carrefour", "java", "kfc"
    ],
    "utilities": [
        "kplc", "nairobi water", "pay bill"
    ],
    "savings": [
        "m-shwari", "kcb mpesa", "fuliza"
    ],
    "charge": [
        "charge", "fee"
    ],
    "transfer": [
        "customer transfer", "customer payment", "merchant payment"
    ],
}


def categorize(details):
    details_lower = details.lower()
    for category, keywords in CATEGORIES.items():
        if any(keyword in details_lower for keyword in keywords):
            return category
    return "other"


# ── Helpers ──────────────────────────────────────────────────
def clean_amount(value):
    if not value or value.strip() == "":
        return None
    cleaned = value.replace(",", "").replace("-", "").strip()
    if not cleaned:
        return None
    return Decimal(cleaned)


# ── Main parser ──────────────────────────────────────────────
def parse_mpesa_statement(pdf_path, password=None):
    transactions = []

    with pdfplumber.open(pdf_path, password=password) as pdf:
        for page in pdf.pages:
            table = page.extract_table()

            if not table:
                continue

            for row in table:
                if not row or row[0] == "Receipt No.":
                    continue
                if not row[0] or len(row) < 7:
                    continue

                try:
                    receipt_no      = row[0].strip()
                    completion_time = row[1].strip()
                    details         = row[2].strip()
                    paid_in         = clean_amount(row[4])
                    withdrawn       = clean_amount(row[5])
                    balance         = clean_amount(row[6])

                    transacted_at = datetime.strptime(
                        completion_time, "%Y-%m-%d %H:%M:%S"
                    )

                    transactions.append({
                        "receipt_no":    receipt_no,
                        "transacted_at": transacted_at,
                        "details":       details,
                        "paid_in":       paid_in,
                        "withdrawn":     withdrawn,
                        "balance":       balance,
                        "category":      categorize(details),
                    })

                except Exception as e:
                    print(f"Skipped row: {row} — {e}")
                    continue

    return transactions