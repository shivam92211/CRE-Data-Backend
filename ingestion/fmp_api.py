"""Fetch CRE company profiles from Financial Modeling Prep API (stable endpoints)."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import requests

from database import SessionLocal
from models import Company
from config import settings

logger = logging.getLogger(__name__)

# FMP migrated from /api/v3/ to /stable/ — old v3 endpoints return 403
FMP_STABLE_BASE = "https://financialmodelingprep.com/stable"
API_KEY = settings.fmp_api_key

CRE_TICKERS = settings.cre_tickers


def fetch_profile(symbol: str) -> dict | None:
    if not API_KEY:
        logger.warning("FMP_API_KEY not set, skipping")
        return None

    # Use stable endpoint — /api/v3/profile is legacy and returns 403
    url = f"{FMP_STABLE_BASE}/profile?symbol={symbol}&apikey={API_KEY}"
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        # Stable profile returns a list
        if isinstance(data, list) and data:
            return data[0]
        # Or a single dict
        if isinstance(data, dict) and data.get("symbol"):
            return data
    except Exception as e:
        logger.error(f"Failed to fetch profile for {symbol}: {e}")
    return None


def upsert_company(company_data: dict, db) -> bool:
    symbol = company_data.get("symbol", "").upper()
    if not symbol:
        return False

    company = db.get(Company, symbol)
    if company:
        for k, v in company_data.items():
            if hasattr(company, k):
                setattr(company, k, v)
    else:
        company = Company(**{k: v for k, v in company_data.items() if hasattr(Company, k)})
        db.add(company)

    db.commit()
    return True


def run() -> int:
    db = SessionLocal()
    inserted = 0

    try:
        for ticker in CRE_TICKERS:
            profile = fetch_profile(ticker)
            if not profile:
                continue

            data = {
                "symbol": profile.get("symbol", ticker).upper(),
                "name": profile.get("companyName"),
                "sector": profile.get("sector"),
                "industry": profile.get("industry"),
                "market_cap": profile.get("mktCap"),
                "price": profile.get("price"),
                "country": profile.get("country"),
                "description": profile.get("description"),
            }
            if upsert_company(data, db):
                inserted += 1
                logger.info(f"Upserted company: {ticker}")

    except Exception as e:
        logger.error(f"FMP ingestion error: {e}")
        db.rollback()
    finally:
        db.close()

    logger.info(f"FMP ingestion complete. Companies upserted: {inserted}")
    return inserted


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"FMP ingestion complete. Companies: {count}")
