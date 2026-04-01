from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional

from database import get_db
from models import Article, ArticleCityLink, ArticleCompanyLink, City, Company
from schemas import ArticleList, ArticleDetail, ArticleSourceCount, ArticleCategoryCount, PaginatedResponse

router = APIRouter()


@router.get("/articles", response_model=PaginatedResponse)
def list_articles(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    source: Optional[str] = None,
    category: Optional[str] = None,
    city: Optional[str] = None,
    company: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Article)

    if source:
        q = q.filter(Article.source == source)
    if category:
        q = q.filter(Article.category == category)
    if date_from:
        q = q.filter(Article.published_date >= date_from)
    if date_to:
        q = q.filter(Article.published_date <= date_to)
    if city:
        q = (
            q.join(ArticleCityLink, Article.id == ArticleCityLink.article_id)
            .join(City, ArticleCityLink.city_id == City.id)
            .filter(City.city.ilike(f"%{city}%"))
        )
    if company:
        q = (
            q.join(ArticleCompanyLink, Article.id == ArticleCompanyLink.article_id)
            .join(Company, ArticleCompanyLink.company_symbol == Company.symbol)
            .filter(Company.name.ilike(f"%{company}%") | Company.symbol.ilike(f"%{company}%"))
        )

    total = q.count()
    articles = (
        q.order_by(Article.published_date.desc().nullslast(), Article.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return PaginatedResponse(
        total=total,
        page=page,
        limit=limit,
        data=[ArticleList.model_validate(a) for a in articles],
    )


@router.get("/articles/sources", response_model=list[ArticleSourceCount])
def get_article_sources(db: Session = Depends(get_db)):
    rows = (
        db.query(Article.source, func.count(Article.id).label("count"))
        .group_by(Article.source)
        .order_by(func.count(Article.id).desc())
        .all()
    )
    return [ArticleSourceCount(source=r.source, count=r.count) for r in rows]


@router.get("/articles/categories", response_model=list[ArticleCategoryCount])
def get_article_categories(db: Session = Depends(get_db)):
    rows = (
        db.query(Article.category, func.count(Article.id).label("count"))
        .group_by(Article.category)
        .order_by(func.count(Article.id).desc())
        .all()
    )
    return [ArticleCategoryCount(category=r.category, count=r.count) for r in rows]


@router.get("/articles/{article_id}", response_model=ArticleDetail)
def get_article(article_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return ArticleDetail.model_validate(article)
