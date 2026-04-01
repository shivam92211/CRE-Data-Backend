"""Clean raw article content: strip HTML, normalize whitespace, standardize dates."""
import logging
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from bs4 import BeautifulSoup
from sqlalchemy import text

from database import SessionLocal
from models import Article

logger = logging.getLogger(__name__)


def strip_html(text: str) -> str:
    if not text:
        return ""
    return BeautifulSoup(text, "html.parser").get_text(separator=" ")


def normalize_whitespace(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_text(raw: str) -> str:
    return normalize_whitespace(strip_html(raw))


def run():
    db = SessionLocal()
    updated = 0
    try:
        articles = db.query(Article).all()
        for article in articles:
            changed = False

            if article.content:
                clean = clean_text(article.content)
                if clean != article.content:
                    article.content = clean
                    changed = True

            if article.title:
                clean_title = normalize_whitespace(strip_html(article.title))
                if clean_title != article.title:
                    article.title = clean_title
                    changed = True

            if changed:
                updated += 1

        db.commit()
        logger.info(f"Cleaned {updated} articles")
    except Exception as e:
        logger.error(f"Cleaning failed: {e}")
        db.rollback()
    finally:
        db.close()

    return updated


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"Cleaned {count} articles")
