"""Load cities.csv, homes.csv, and zillow.csv into the database."""
import logging
import os
import sys
import re
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
from sqlalchemy.exc import IntegrityError

from database import SessionLocal
from models import City, Property
from config import settings

logger = logging.getLogger(__name__)

DATA_DIR = settings.data_dir


def dms_to_decimal(dms_str: str) -> float | None:
    """Convert DMS (degrees, minutes, seconds) string to decimal degrees."""
    if not dms_str or pd.isna(dms_str):
        return None

    dms_str = str(dms_str).strip()

    # Handle plain decimal numbers
    try:
        return float(dms_str)
    except ValueError:
        pass

    # Pattern: 40°42'46"N or 40d42m46sN
    pattern = r"(\d+)[°d]\s*(\d+)[\'m]\s*(\d+(?:\.\d+)?)[\"s]?\s*([NSEW]?)"
    match = re.match(pattern, dms_str)
    if match:
        deg, mins, secs, direction = match.groups()
        decimal = float(deg) + float(mins) / 60 + float(secs) / 3600
        if direction in ("S", "W"):
            decimal = -decimal
        return decimal

    return None


def load_cities(db) -> int:
    path = os.path.join(DATA_DIR, "cities.csv")
    if not os.path.exists(path):
        logger.warning(f"cities.csv not found at {path}")
        return 0

    df = pd.read_csv(path)
    logger.info(f"Loading {len(df)} cities from cities.csv")

    inserted = 0
    for _, row in df.iterrows():
        city_name = str(row.get("city", row.get("City", ""))).strip()
        state = str(row.get("state", row.get("State", ""))).strip()

        lat_raw = row.get("lat", row.get("Lat", row.get("latitude", None)))
        lon_raw = row.get("lon", row.get("Lon", row.get("longitude", None)))

        lat = dms_to_decimal(lat_raw) if lat_raw is not None else None
        lon = dms_to_decimal(lon_raw) if lon_raw is not None else None

        if not city_name or city_name == "nan":
            continue

        city = City(city=city_name, state=state if state != "nan" else None, lat=lat, lon=lon, country="US")
        try:
            db.add(city)
            db.commit()
            inserted += 1
        except IntegrityError:
            db.rollback()

    logger.info(f"Inserted {inserted} cities")
    return inserted


def load_homes(db) -> int:
    path = os.path.join(DATA_DIR, "homes.csv")
    if not os.path.exists(path):
        logger.warning(f"homes.csv not found at {path}")
        return 0

    df = pd.read_csv(path)
    logger.info(f"Loading {len(df)} homes from homes.csv")

    inserted = 0
    col_map = {c.lower().replace(" ", "_"): c for c in df.columns}

    def get_col(names):
        for n in names:
            if n in col_map:
                return col_map[n]
        return None

    for _, row in df.iterrows():
        def val(names, cast=float):
            col = get_col(names)
            if col and not pd.isna(row.get(col)):
                try:
                    return cast(row[col])
                except (ValueError, TypeError):
                    return None
            return None

        prop = Property(
            source="homes",
            list_price=val(["list_price", "listprice", "price"]),
            sell_price=val(["sell_price", "saleprice", "sold_price"]),
            living_sqft=val(["living_sqft", "sqft", "living_area", "area"]),
            beds=val(["beds", "bedrooms", "bedroom"], int),
            baths=val(["baths", "bathrooms", "bath"]),
            rooms=val(["rooms", "total_rooms"], int),
            age=val(["age", "year_built"], int),
            acres=val(["acres", "lot_size"]),
            taxes=val(["taxes", "tax", "annual_tax"]),
        )
        db.add(prop)
        inserted += 1

    db.commit()
    logger.info(f"Inserted {inserted} homes properties")
    return inserted


def load_zillow(db) -> int:
    path = os.path.join(DATA_DIR, "zillow.csv")
    if not os.path.exists(path):
        logger.warning(f"zillow.csv not found at {path}")
        return 0

    df = pd.read_csv(path)
    logger.info(f"Loading {len(df)} rows from zillow.csv")

    inserted = 0
    col_map = {c.lower().replace(" ", "_"): c for c in df.columns}

    def get_col(names):
        for n in names:
            if n in col_map:
                return col_map[n]
        return None

    for _, row in df.iterrows():
        def val(names, cast=float):
            col = get_col(names)
            if col and not pd.isna(row.get(col)):
                try:
                    return cast(row[col])
                except (ValueError, TypeError):
                    return None
            return None

        def str_val(names):
            col = get_col(names)
            if col and not pd.isna(row.get(col)):
                return str(row[col]).strip()
            return None

        prop = Property(
            source="zillow",
            list_price=val(["price", "list_price", "zestimate"]),
            living_sqft=val(["sqft", "living_sqft", "finishedsqft", "finished_sqft"]),
            beds=val(["beds", "bedrooms"], int),
            baths=val(["baths", "bathrooms"]),
            zip=str_val(["zip", "zipcode", "zip_code"]),
            year=val(["year", "year_built", "yearbuilt"], int),
        )
        db.add(prop)
        inserted += 1

    db.commit()
    logger.info(f"Inserted {inserted} zillow properties")
    return inserted


def run() -> dict:
    db = SessionLocal()
    result = {}
    try:
        result["cities"] = load_cities(db)
        result["homes"] = load_homes(db)
        result["zillow"] = load_zillow(db)
    finally:
        db.close()
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = run()
    print(f"CSV loading complete: {result}")
