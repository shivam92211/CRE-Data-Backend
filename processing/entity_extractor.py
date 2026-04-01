"""Extract entities (cities, companies, sectors) from articles using spaCy NER."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import SessionLocal
from models import Article, City, Company, ArticleCityLink, ArticleCompanyLink

logger = logging.getLogger(__name__)

# CRE sector keywords for classification
SECTOR_KEYWORDS = {
    "office": ["office", "workspace", "coworking", "co-working", "flexible workspace"],
    "retail": ["retail", "shopping", "mall", "high street", "store", "shop"],
    "industrial": ["industrial", "warehouse", "logistics", "distribution", "manufacturing"],
    "residential": ["residential", "apartment", "housing", "multifamily", "resi"],
    "hospitality": ["hotel", "hospitality", "leisure", "resort", "serviced apartment"],
    "healthcare": ["healthcare", "medical", "hospital", "care home", "life science"],
    "data_centre": ["data centre", "data center", "colocation", "hyperscale"],
    "mixed_use": ["mixed use", "mixed-use", "urban regeneration"],
}


def load_spacy():
    try:
        import spacy
        try:
            return spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("en_core_web_sm not found. Run: python -m spacy download en_core_web_sm")
            return None
    except ImportError:
        logger.warning("spaCy not installed")
        return None


def extract_sectors(text: str) -> list[str]:
    text_lower = text.lower()
    found = []
    for sector, keywords in SECTOR_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            found.append(sector)
    return found


def extract_entities_spacy(nlp, text: str) -> dict:
    doc = nlp(text[:5000])  # Limit to 5000 chars for performance
    cities = list({ent.text for ent in doc.ents if ent.label_ == "GPE"})
    orgs = list({ent.text for ent in doc.ents if ent.label_ == "ORG"})
    sectors = extract_sectors(text)
    return {"cities": cities, "companies": orgs, "sectors": sectors}


def extract_entities_fallback(text: str) -> dict:
    """Simple fallback when spaCy is not available."""
    sectors = extract_sectors(text)
    return {"cities": [], "companies": [], "sectors": sectors}


def run():
    nlp = load_spacy()

    db = SessionLocal()
    processed = 0

    try:
        # Build lookup sets for normalization
        db_cities = {c.city.lower(): c for c in db.query(City).all()}
        db_companies = {c.name.lower(): c for c in db.query(Company).all() if c.name}

        articles = db.query(Article).all()

        for article in articles:
            text = f"{article.title or ''} {article.content or ''}"

            if nlp:
                entities = extract_entities_spacy(nlp, text)
            else:
                entities = extract_entities_fallback(text)

            article.entities_json = entities

            # Create city links
            for city_name in entities["cities"]:
                city = db_cities.get(city_name.lower())
                if city:
                    existing = db.get(ArticleCityLink, (article.id, city.id))
                    if not existing:
                        db.add(ArticleCityLink(article_id=article.id, city_id=city.id))

            # Create company links
            for company_name in entities["companies"]:
                company = db_companies.get(company_name.lower())
                if company:
                    existing = db.get(ArticleCompanyLink, (article.id, company.symbol))
                    if not existing:
                        db.add(ArticleCompanyLink(article_id=article.id, company_symbol=company.symbol))

            processed += 1

        db.commit()
        logger.info(f"Entity extraction complete for {processed} articles")

    except Exception as e:
        logger.error(f"Entity extraction failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()

    return processed


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"Entity extraction complete: {count} articles processed")
