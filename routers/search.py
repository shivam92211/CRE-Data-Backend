from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from typing import Optional

from database import get_db
from models import Article
from schemas import SearchResult

router = APIRouter()


def make_snippet(content: str, query: str, max_len: int = 200) -> str:
    if not content or not query:
        return (content or "")[:max_len]
    idx = content.lower().find(query.lower())
    if idx == -1:
        return content[:max_len]
    start = max(0, idx - 80)
    end = min(len(content), idx + max_len - 80)
    snippet = content[start:end]
    if start > 0:
        snippet = "..." + snippet
    if end < len(content):
        snippet = snippet + "..."
    return snippet


@router.get("/search", response_model=list[SearchResult])
def search_articles(
    q: str = Query(..., min_length=1),
    source: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Article).filter(
        or_(
            Article.title.ilike(f"%{q}%"),
            Article.content.ilike(f"%{q}%"),
            Article.summary.ilike(f"%{q}%"),
        )
    )

    if source:
        query = query.filter(Article.source == source)
    if category:
        query = query.filter(Article.category == category)

    articles = (
        query.order_by(Article.published_date.desc().nullslast())
        .limit(limit)
        .all()
    )

    results = []
    for article in articles:
        result = SearchResult(
            id=article.id,
            title=article.title,
            summary=article.summary,
            source=article.source,
            category=article.category,
            published_date=article.published_date,
            entities_json=article.entities_json or {},
            snippet=make_snippet(article.content or "", q),
        )
        results.append(result)

    return results
