"""Cross-source linking: connect articles to cities and companies via entities."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import SessionLocal
from models import Article, City, Company, ArticleCityLink, ArticleCompanyLink

logger = logging.getLogger(__name__)


def run():
    db = SessionLocal()
    city_links = 0
    company_links = 0

    try:
        # Build lookup maps
        all_cities = db.query(City).all()
        city_map = {c.city.lower(): c for c in all_cities}
        # Also index by common abbreviations and aliases
        for city in all_cities:
            if city.city:
                city_map[city.city.lower()] = city

        all_companies = db.query(Company).all()
        company_map = {}
        for co in all_companies:
            if co.name:
                company_map[co.name.lower()] = co
            if co.symbol:
                company_map[co.symbol.lower()] = co

        articles = db.query(Article).all()
        logger.info(f"Linking {len(articles)} articles against {len(city_map)} cities and {len(company_map)} companies")

        for article in articles:
            text = f"{article.title or ''} {article.content or ''}".lower()
            entities = article.entities_json or {}

            # Link via entities_json cities
            for city_name in entities.get("cities", []):
                city = city_map.get(city_name.lower())
                if city:
                    existing = db.get(ArticleCityLink, (article.id, city.id))
                    if not existing:
                        db.add(ArticleCityLink(article_id=article.id, city_id=city.id))
                        city_links += 1

            # Also scan text for city names directly
            for city_name, city in city_map.items():
                if len(city_name) > 3 and city_name in text:
                    existing = db.get(ArticleCityLink, (article.id, city.id))
                    if not existing:
                        db.add(ArticleCityLink(article_id=article.id, city_id=city.id))
                        city_links += 1

            # Link via entities_json companies
            for company_name in entities.get("companies", []):
                company = company_map.get(company_name.lower())
                if company:
                    existing = db.get(ArticleCompanyLink, (article.id, company.symbol))
                    if not existing:
                        db.add(ArticleCompanyLink(article_id=article.id, company_symbol=company.symbol))
                        company_links += 1

            # Scan text for company names/symbols
            for company_key, company in company_map.items():
                if len(company_key) > 2 and company_key in text:
                    existing = db.get(ArticleCompanyLink, (article.id, company.symbol))
                    if not existing:
                        db.add(ArticleCompanyLink(article_id=article.id, company_symbol=company.symbol))
                        company_links += 1

        db.commit()
        logger.info(f"Linking complete: {city_links} city links, {company_links} company links created")

    except Exception as e:
        logger.error(f"Linking failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()

    return {"city_links": city_links, "company_links": company_links}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = run()
    print(f"Linking complete: {result}")
