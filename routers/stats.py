from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, extract

from database import get_db
from models import Article, LendingDeal, Property, Company, City, ArticleCityLink
from schemas import OverviewStats, TimelinePoint, GeoPoint

router = APIRouter()


@router.get("/stats/overview", response_model=OverviewStats)
def get_overview(db: Session = Depends(get_db)):
    total_articles = db.query(func.count(Article.id)).scalar() or 0
    total_lending = db.query(func.count(LendingDeal.id)).scalar() or 0
    total_properties = db.query(func.count(Property.id)).scalar() or 0
    total_companies = db.query(func.count(Company.symbol)).scalar() or 0

    source_rows = (
        db.query(Article.source, func.count(Article.id).label("count"))
        .group_by(Article.source)
        .order_by(func.count(Article.id).desc())
        .all()
    )
    category_rows = (
        db.query(Article.category, func.count(Article.id).label("count"))
        .group_by(Article.category)
        .order_by(func.count(Article.id).desc())
        .all()
    )

    return OverviewStats(
        total_articles=total_articles,
        total_lending_deals=total_lending,
        total_properties=total_properties,
        total_companies=total_companies,
        articles_by_source=[{"source": r.source, "count": r.count} for r in source_rows],
        articles_by_category=[{"category": r.category or "uncategorized", "count": r.count} for r in category_rows],
    )


@router.get("/stats/timeline", response_model=list[TimelinePoint])
def get_timeline(db: Session = Depends(get_db)):
    rows = (
        db.query(
            func.to_char(Article.published_date, "YYYY-MM").label("month"),
            func.count(Article.id).label("count"),
        )
        .filter(Article.published_date != None)
        .group_by(func.to_char(Article.published_date, "YYYY-MM"))
        .order_by(func.to_char(Article.published_date, "YYYY-MM"))
        .all()
    )
    return [TimelinePoint(month=r.month, count=r.count) for r in rows]


@router.get("/stats/geo", response_model=list[GeoPoint])
def get_geo(db: Session = Depends(get_db)):
    # Cities with article counts
    city_counts = (
        db.query(
            City.city,
            City.state,
            City.lat,
            City.lon,
            func.count(ArticleCityLink.article_id).label("article_count"),
        )
        .outerjoin(ArticleCityLink, City.id == ArticleCityLink.city_id)
        .group_by(City.id, City.city, City.state, City.lat, City.lon)
        .order_by(func.count(ArticleCityLink.article_id).desc())
        .limit(100)
        .all()
    )

    return [
        GeoPoint(
            city=r.city,
            state=r.state,
            lat=r.lat,
            lon=r.lon,
            article_count=r.article_count or 0,
            lending_volume=0.0,
        )
        for r in city_counts
    ]
