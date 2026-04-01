from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional

from database import get_db
from models import LendingDeal
from schemas import LendingDealOut, LendingSummary, LenderStats, RegionStats, PaginatedResponse

router = APIRouter()


@router.get("/lending", response_model=PaginatedResponse)
def list_lending_deals(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=200),
    region: Optional[str] = None,
    lender: Optional[str] = None,
    borrower: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    db: Session = Depends(get_db),
):
    q = db.query(LendingDeal)

    if region:
        q = q.filter(LendingDeal.region == region)
    if lender:
        q = q.filter(LendingDeal.lender.ilike(f"%{lender}%"))
    if borrower:
        q = q.filter(LendingDeal.borrower.ilike(f"%{borrower}%"))
    if min_amount is not None:
        q = q.filter(LendingDeal.loan_size_m >= min_amount)
    if max_amount is not None:
        q = q.filter(LendingDeal.loan_size_m <= max_amount)

    total = q.count()
    deals = (
        q.order_by(LendingDeal.deal_date.desc().nullslast())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return PaginatedResponse(
        total=total,
        page=page,
        limit=limit,
        data=[LendingDealOut.model_validate(d) for d in deals],
    )


@router.get("/lending/summary", response_model=LendingSummary)
def get_lending_summary(db: Session = Depends(get_db)):
    def region_stats(region):
        row = (
            db.query(
                func.count(LendingDeal.id).label("count"),
                func.avg(LendingDeal.loan_size_m).label("avg"),
                func.sum(LendingDeal.loan_size_m).label("total"),
            )
            .filter(LendingDeal.region == region, LendingDeal.loan_size_m != None)
            .first()
        )
        return row

    uk = region_stats("UK")
    eu = region_stats("Continental Europe")

    top_lenders = (
        db.query(LendingDeal.lender, func.sum(LendingDeal.loan_size_m).label("total"))
        .filter(LendingDeal.lender != None, LendingDeal.loan_size_m != None)
        .group_by(LendingDeal.lender)
        .order_by(func.sum(LendingDeal.loan_size_m).desc())
        .limit(10)
        .all()
    )

    return LendingSummary(
        total_volume_uk=float(uk.total or 0),
        total_volume_europe=float(eu.total or 0),
        avg_deal_size_uk=float(uk.avg or 0),
        avg_deal_size_europe=float(eu.avg or 0),
        deal_count_uk=uk.count or 0,
        deal_count_europe=eu.count or 0,
        top_lenders=[{"lender": r.lender, "total_volume_m": float(r.total or 0)} for r in top_lenders],
    )


@router.get("/lending/by-lender", response_model=list[LenderStats])
def lending_by_lender(db: Session = Depends(get_db)):
    rows = (
        db.query(
            LendingDeal.lender,
            func.count(LendingDeal.id).label("deal_count"),
            func.sum(LendingDeal.loan_size_m).label("total_volume"),
            func.avg(LendingDeal.loan_size_m).label("avg_deal_size"),
        )
        .filter(LendingDeal.lender != None, LendingDeal.loan_size_m != None)
        .group_by(LendingDeal.lender)
        .order_by(func.sum(LendingDeal.loan_size_m).desc())
        .limit(50)
        .all()
    )
    return [
        LenderStats(
            lender=r.lender,
            deal_count=r.deal_count,
            total_volume=float(r.total_volume or 0),
            avg_deal_size=float(r.avg_deal_size or 0),
        )
        for r in rows
    ]


@router.get("/lending/by-region", response_model=list[RegionStats])
def lending_by_region(db: Session = Depends(get_db)):
    rows = (
        db.query(
            LendingDeal.region,
            func.count(LendingDeal.id).label("deal_count"),
            func.sum(LendingDeal.loan_size_m).label("total_volume"),
            func.avg(LendingDeal.loan_size_m).label("avg_deal_size"),
        )
        .filter(LendingDeal.loan_size_m != None)
        .group_by(LendingDeal.region)
        .order_by(func.sum(LendingDeal.loan_size_m).desc())
        .all()
    )
    return [
        RegionStats(
            region=r.region,
            deal_count=r.deal_count,
            total_volume=float(r.total_volume or 0),
            avg_deal_size=float(r.avg_deal_size or 0),
        )
        for r in rows
    ]
