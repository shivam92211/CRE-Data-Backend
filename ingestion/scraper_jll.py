"""Scrape articles from JLL Insights. Falls back to local JSON if blocked."""
import logging
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import requests
from bs4 import BeautifulSoup
from datetime import datetime
from dateutil import parser as dateparser
from sqlalchemy.exc import IntegrityError

from database import SessionLocal
from models import Article

logger = logging.getLogger(__name__)

SOURCE = "scrape_jll"
BASE_URL = "https://www.jll.co.uk"
LISTING_URL = "https://www.jll.co.uk/en/trends-and-insights"
FALLBACK_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "fallback", "jll_articles.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def scrape_article(url: str) -> dict:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    title = ""
    title_tag = soup.find("h1")
    if title_tag:
        title = title_tag.get_text(strip=True)

    # Extract main content
    content_tags = soup.find_all(["p", "h2", "h3"], limit=50)
    content = " ".join(t.get_text(separator=" ", strip=True) for t in content_tags)

    # Try to find date
    date_str = ""
    time_tag = soup.find("time")
    if time_tag:
        date_str = time_tag.get("datetime", "") or time_tag.get_text(strip=True)
    if not date_str:
        meta_date = soup.find("meta", {"property": "article:published_time"})
        if meta_date:
            date_str = meta_date.get("content", "")

    pub_date = None
    if date_str:
        try:
            pub_date = dateparser.parse(date_str).date().isoformat()
        except Exception:
            pass

    return {"title": title, "content": content, "url": url, "date": pub_date}


def scrape_listing() -> list[dict]:
    resp = requests.get(LISTING_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/trends-and-insights/" in href and href != LISTING_URL:
            full_url = href if href.startswith("http") else BASE_URL + href
            if full_url not in links:
                links.append(full_url)
        if len(links) >= 15:
            break

    articles = []
    for url in links:
        try:
            art = scrape_article(url)
            if art["title"]:
                articles.append(art)
        except Exception as e:
            logger.warning(f"Failed to scrape {url}: {e}")

    return articles


def load_fallback() -> list[dict]:
    if os.path.exists(FALLBACK_PATH):
        with open(FALLBACK_PATH) as f:
            return json.load(f)
    return []


def insert_articles(articles: list[dict], db) -> int:
    inserted = 0
    for art in articles:
        pub_date = None
        if art.get("date"):
            try:
                pub_date = dateparser.parse(art["date"]).date()
            except Exception:
                pass

        article = Article(
            title=art["title"],
            content=art.get("content", ""),
            source=SOURCE,
            source_url=art["url"],
            published_date=pub_date,
        )
        try:
            db.add(article)
            db.commit()
            inserted += 1
        except IntegrityError:
            db.rollback()

    return inserted


def run() -> int:
    db = SessionLocal()
    try:
        articles = []
        try:
            logger.info("Attempting to scrape JLL insights...")
            articles = scrape_listing()
            logger.info(f"Scraped {len(articles)} articles from JLL")
        except Exception as e:
            logger.warning(f"JLL scraping failed ({e}), loading fallback data")
            articles = load_fallback()

        if not articles:
            logger.warning("No JLL articles found (live or fallback)")
            return 0

        return insert_articles(articles, db)
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"JLL ingestion complete. Total articles inserted: {count}")
