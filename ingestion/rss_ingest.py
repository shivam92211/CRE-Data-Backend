"""Ingest articles from RSS feeds (Property Week etc.)."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import feedparser
from datetime import datetime
from dateutil import parser as dateparser
from sqlalchemy.exc import IntegrityError

from database import SessionLocal
from models import Article
from config import settings

logger = logging.getLogger(__name__)

RSS_FEEDS = [
    ("https://www.propertyweek.com/rss", "rss_propertyweek"),
    ("https://feeds.estategazette.com/estategazette/news", "rss_estategazette"),
    ("https://www.costar.com/rss/news", "rss_costar"),
]


def parse_date(date_str: str):
    try:
        return dateparser.parse(date_str).date()
    except Exception:
        return None


def ingest_feed(url: str, source: str, db) -> int:
    logger.info(f"Fetching RSS feed: {url}")
    feed = feedparser.parse(url)
    inserted = 0

    for entry in feed.entries:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        summary = entry.get("summary", "") or entry.get("description", "")
        published = entry.get("published", "") or entry.get("updated", "")

        if not title or not link:
            continue

        pub_date = parse_date(published) if published else None

        # Strip basic HTML from summary
        from bs4 import BeautifulSoup
        clean_summary = BeautifulSoup(summary, "html.parser").get_text(separator=" ").strip()

        article = Article(
            title=title,
            content=clean_summary,
            source=source,
            source_url=link,
            published_date=pub_date,
        )
        try:
            db.add(article)
            db.commit()
            inserted += 1
        except IntegrityError:
            db.rollback()  # duplicate URL, skip

    logger.info(f"Inserted {inserted} articles from {source}")
    return inserted


def run():
    db = SessionLocal()
    total = 0
    try:
        for url, source in RSS_FEEDS:
            try:
                total += ingest_feed(url, source, db)
            except Exception as e:
                logger.error(f"Failed to ingest {source}: {e}")
    finally:
        db.close()
    return total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"RSS ingestion complete. Total articles inserted: {count}")
