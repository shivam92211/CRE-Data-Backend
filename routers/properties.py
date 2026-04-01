from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional

from database import get_db
from models import Property
from schemas import PropertyOut, PropertyStats, PaginatedResponse

router = APIRouter()


@router.get("/properties", response_model=PaginatedResponse)
def list_properties(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=200),
    source: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    beds: Optional[int] = None,
    baths: Optional[float] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Property)

    if source:
        q = q.filter(Property.source == source)
    if min_price is not None:
        q = q.filter(Property.list_price >= min_price)
    if max_price is not None:
        q = q.filter(Property.list_price <= max_price)
    if beds is not None:
        q = q.filter(Property.beds == beds)
    if baths is not None:
        q = q.filter(Property.baths >= baths)

    total = q.count()
    props = q.offset((page - 1) * limit).limit(limit).all()

    return PaginatedResponse(
        total=total,
        page=page,
        limit=limit,
        data=[PropertyOut.model_validate(p) for p in props],
    )


@router.get("/properties/stats", response_model=PropertyStats)
def get_property_stats(db: Session = Depends(get_db)):
    def avg_price(source):
        row = (
            db.query(func.avg(Property.list_price))
            .filter(Property.source == source, Property.list_price != None, Property.list_price > 0)
            .scalar()
        )
        return float(row) if row else None

    avg_sqft = db.query(func.avg(Property.living_sqft)).filter(Property.living_sqft != None, Property.living_sqft > 0).scalar()
    avg_price_homes = avg_price("homes")
    avg_price_zillow = avg_price("zillow")

    total_homes = db.query(func.count(Property.id)).filter(Property.source == "homes").scalar() or 0
    total_zillow = db.query(func.count(Property.id)).filter(Property.source == "zillow").scalar() or 0

    avg_sqft_val = float(avg_sqft) if avg_sqft else None
    avg_ppsf = None
    if avg_price_homes and avg_sqft_val and avg_sqft_val > 0:
        avg_ppsf = round(avg_price_homes / avg_sqft_val, 2)

    return PropertyStats(
        avg_price_homes=round(avg_price_homes, 2) if avg_price_homes else None,
        avg_price_zillow=round(avg_price_zillow, 2) if avg_price_zillow else None,
        avg_sqft=round(avg_sqft_val, 2) if avg_sqft_val else None,
        avg_price_per_sqft=avg_ppsf,
        total_homes=total_homes,
        total_zillow=total_zillow,
    )


@router.get("/properties/price-analysis")
def price_analysis(db: Session = Depends(get_db)):
    # Price per sqft distribution (homes)
    homes = (
        db.query(Property.list_price, Property.sell_price, Property.living_sqft)
        .filter(Property.source == "homes", Property.list_price != None, Property.living_sqft != None, Property.living_sqft > 0)
        .limit(1000)
        .all()
    )

    ppsf_data = []
    sell_list_ratios = []
    for h in homes:
        if h.list_price and h.living_sqft:
            ppsf_data.append(round(h.list_price / h.living_sqft, 2))
        if h.sell_price and h.list_price and h.list_price > 0:
            sell_list_ratios.append(round(h.sell_price / h.list_price, 4))

    # Price by zip (zillow)
    zip_prices = (
        db.query(Property.zip, func.avg(Property.list_price).label("avg_price"), func.count(Property.id).label("count"))
        .filter(Property.source == "zillow", Property.zip != None, Property.list_price != None)
        .group_by(Property.zip)
        .order_by(func.avg(Property.list_price).desc())
        .limit(30)
        .all()
    )

    return {
        "price_per_sqft_sample": ppsf_data[:200],
        "avg_price_per_sqft": round(sum(ppsf_data) / len(ppsf_data), 2) if ppsf_data else None,
        "sell_vs_list_ratio": round(sum(sell_list_ratios) / len(sell_list_ratios), 4) if sell_list_ratios else None,
        "price_by_zip": [
            {"zip": r.zip, "avg_price": round(float(r.avg_price), 2), "count": r.count}
            for r in zip_prices
        ],
    }
