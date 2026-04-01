"""Rule-based keyword classifier for articles."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import SessionLocal
from models import Article

logger = logging.getLogger(__name__)

CATEGORY_KEYWORDS = {
    "market_trend": [
        "market", "growth", "decline", "demand", "supply", "trend", "forecast",
        "outlook", "performance", "index", "survey", "report", "analysis",
        "upturn", "downcycle", "cycle", "momentum", "slowdown", "rebound"
    ],
    "investment": [
        "investment", "fund", "acquisition", "deal", "portfolio", "capital",
        "transaction", "sale", "purchase", "bid", "buyer", "seller", "equity",
        "return", "yield", "asset", "institutional", "private equity", "reit",
        "jv", "joint venture", "development funding"
    ],
    "risk": [
        "risk", "downturn", "recession", "default", "vacancy", "debt",
        "distress", "challenge", "uncertainty", "headwind", "pressure",
        "concern", "threat", "volatility", "inflation", "rate hike", "interest rate"
    ],
    "policy": [
        "regulation", "policy", "tax", "government", "legislation", "zoning",
        "planning", "planning permission", "local authority", "council",
        "reform", "compliance", "esg", "sustainability", "net zero", "carbon"
    ],
    "company_news": [
        "appointed", "ceo", "merger", "revenue", "quarterly", "ipo",
        "chairman", "director", "hire", "restructure", "acquisition",
        "earnings", "results", "profit", "loss", "expansion", "launch",
        "partnership", "joint venture announcement"
    ],
}


def classify_article(title: str, content: str) -> str:
    text = f"{title or ''} {content or ''}".lower()
    scores = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        scores[category] = score

    if not scores or max(scores.values()) == 0:
        return "market_trend"  # default

    return max(scores, key=scores.get)


def run():
    db = SessionLocal()
    updated = 0

    try:
        articles = db.query(Article).filter(Article.category == None).all()
        if not articles:
            # Re-classify all if none are unclassified
            articles = db.query(Article).all()

        for article in articles:
            category = classify_article(article.title or "", article.content or "")
            article.category = category
            updated += 1

        db.commit()
        logger.info(f"Classified {updated} articles")

    except Exception as e:
        logger.error(f"Classification failed: {e}")
        db.rollback()
    finally:
        db.close()

    return updated


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"Classified {count} articles")
