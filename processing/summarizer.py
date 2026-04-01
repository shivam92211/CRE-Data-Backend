"""Summarize articles using Google Gemini API or extractive fallback."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import SessionLocal
from models import Article
from config import settings

logger = logging.getLogger(__name__)

BATCH_SIZE = 10
MAX_CONTENT_CHARS = 3000


def extractive_summary(content: str) -> str:
    """Extract first 2-3 meaningful sentences as fallback summary."""
    if not content:
        return ""

    import re
    sentences = re.split(r"(?<=[.!?])\s+", content.strip())
    sentences = [s.strip() for s in sentences if len(s.strip()) > 30]

    if not sentences:
        return content[:300]

    return " ".join(sentences[:3])


def get_gemini_client():
    if not settings.gemini_api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.gemini_api_key)
        return genai.GenerativeModel("gemini-2.5-flash")
    except ImportError:
        logger.warning("google-generativeai package not installed")
        return None
    except Exception as e:
        logger.warning(f"Failed to initialize Gemini client: {e}")
        return None


def gemini_summarize(model, article) -> str | None:
    """Summarize a single article using Gemini."""
    content = (article.content or "")[:MAX_CONTENT_CHARS]
    if not content:
        return None

    prompt = (
        "Summarize this commercial real estate article in 2-3 sentences. "
        "Focus on key facts, market implications, and any specific locations or companies mentioned.\n\n"
        f"Title: {article.title}\n\n"
        f"Content: {content}"
    )

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        logger.warning(f"Gemini summarization failed for article {article.id}: {e}")
        return None


def run():
    db = SessionLocal()
    summarized = 0

    try:
        articles = db.query(Article).filter(Article.summary == None).all()
        logger.info(f"Articles to summarize: {len(articles)}")

        if not articles:
            logger.info("All articles already have summaries")
            return 0

        model = get_gemini_client()
        use_llm = model is not None

        if not use_llm:
            logger.info("Gemini not available — using extractive summaries")

        for i in range(0, len(articles), BATCH_SIZE):
            batch = articles[i:i + BATCH_SIZE]

            for article in batch:
                summary = None
                if use_llm:
                    summary = gemini_summarize(model, article)

                article.summary = summary or extractive_summary(article.content or "")
                summarized += 1

            db.commit()
            logger.info(f"Summarized {min(i + BATCH_SIZE, len(articles))}/{len(articles)} articles")

        logger.info(f"Summarization complete: {summarized} articles")

    except Exception as e:
        logger.error(f"Summarization failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()

    return summarized


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"Summarized {count} articles")
