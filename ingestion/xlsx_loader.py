"""Load CRE lending data from xlsx file (UK and Continental Europe sheets)."""
import logging
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
from datetime import date
from dateutil import parser as dateparser

from database import SessionLocal
from models import LendingDeal
from config import settings

logger = logging.getLogger(__name__)

DATA_DIR = settings.data_dir
XLSX_FILENAME = "cre_lending.xlsx"

SHEET_CONFIG = [
    {"sheet": "UK deals", "currency": "GBP", "region": "UK"},
    {"sheet": "Continental Europe deals", "currency": "EUR", "region": "Continental Europe"},
]


def is_date_row(value: str) -> date | None:
    """Check if a cell value looks like a date marker."""
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    # Try common date formats
    if len(value) < 6:
        return None
    try:
        parsed = dateparser.parse(value, dayfirst=False)
        return parsed.date()
    except Exception:
        return None


def parse_sheet(df: pd.DataFrame, currency: str, region: str) -> list[dict]:
    """Parse a single sheet into deal records."""
    deals = []
    current_date = None

    for _, row in df.iterrows():
        row_values = [str(v).strip() if not pd.isna(v) else "" for v in row]

        # Skip completely empty rows
        if all(v == "" or v == "nan" for v in row_values):
            continue

        # Check if first non-empty cell is a date marker
        first_val = next((v for v in row_values if v and v != "nan"), "")
        detected_date = is_date_row(first_val)
        if detected_date:
            current_date = detected_date
            continue

        # Parse data row: Lender | Borrower | Loan size | Asset | Notes
        lender = row_values[0] if len(row_values) > 0 else ""
        borrower = row_values[1] if len(row_values) > 1 else ""
        loan_raw = row_values[2] if len(row_values) > 2 else ""
        asset = row_values[3] if len(row_values) > 3 else ""
        notes = row_values[4] if len(row_values) > 4 else ""

        # Clean up "nan" values
        lender = "" if lender == "nan" else lender
        borrower = "" if borrower == "nan" else borrower
        asset = "" if asset == "nan" else asset
        notes = "" if notes == "nan" else notes

        # Try to parse loan size
        loan_size = None
        if loan_raw and loan_raw != "nan":
            try:
                loan_size = float(str(loan_raw).replace(",", "").replace("£", "").replace("€", "").strip())
            except ValueError:
                pass

        # Must have at least lender or borrower to be valid
        if not lender and not borrower:
            continue

        # Skip header rows that snuck through
        if lender.lower() in ("lender", "borrower", "loan size", "asset"):
            continue

        deals.append({
            "lender": lender or None,
            "borrower": borrower or None,
            "loan_size_m": loan_size,
            "currency": currency,
            "asset_description": asset or None,
            "notes": notes or None,
            "region": region,
            "deal_date": current_date,
        })

    return deals


def load_xlsx(db) -> int:
    path = os.path.join(DATA_DIR, XLSX_FILENAME)
    if not os.path.exists(path):
        logger.warning(f"{XLSX_FILENAME} not found at {path}")
        return 0

    total_inserted = 0

    for config in SHEET_CONFIG:
        sheet_name = config["sheet"]
        currency = config["currency"]
        region = config["region"]

        try:
            # Skip first 18 rows (headers/disclaimers), row 18 is column headers
            df = pd.read_excel(path, sheet_name=sheet_name, header=18, engine="openpyxl")
            logger.info(f"Loaded sheet '{sheet_name}': {len(df)} rows")
        except Exception as e:
            logger.warning(f"Could not load sheet '{sheet_name}': {e}")
            # Try without header skip
            try:
                df = pd.read_excel(path, sheet_name=sheet_name, header=0, engine="openpyxl")
            except Exception as e2:
                logger.error(f"Completely failed to load sheet '{sheet_name}': {e2}")
                continue

        deals = parse_sheet(df, currency, region)
        logger.info(f"Parsed {len(deals)} deals from '{sheet_name}'")

        for deal_data in deals:
            deal = LendingDeal(**deal_data)
            db.add(deal)
            total_inserted += 1

        db.commit()

    logger.info(f"Total lending deals inserted: {total_inserted}")
    return total_inserted


def run() -> int:
    db = SessionLocal()
    try:
        return load_xlsx(db)
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"XLSX loading complete. Total deals inserted: {count}")
