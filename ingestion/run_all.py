"""Orchestrator: runs all ingestion and processing steps."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import init_db

logger = logging.getLogger(__name__)


def run_ingestion():
    logger.info("=" * 60)
    logger.info("STEP 1: Initializing database")
    logger.info("=" * 60)
    init_db()

    logger.info("=" * 60)
    logger.info("STEP 2: Loading CSV data (cities, homes, zillow)")
    logger.info("=" * 60)
    from ingestion.csv_loader import run as csv_run
    csv_result = csv_run()
    logger.info(f"CSV result: {csv_result}")

    logger.info("=" * 60)
    logger.info("STEP 3: Loading XLSX lending data")
    logger.info("=" * 60)
    from ingestion.xlsx_loader import run as xlsx_run
    xlsx_count = xlsx_run()
    logger.info(f"XLSX result: {xlsx_count} deals")

    logger.info("=" * 60)
    logger.info("STEP 4: Fetching FMP company data")
    logger.info("=" * 60)
    from ingestion.fmp_api import run as fmp_run
    fmp_count = fmp_run()
    logger.info(f"FMP result: {fmp_count} companies")

    logger.info("=" * 60)
    logger.info("STEP 5: Ingesting RSS feeds")
    logger.info("=" * 60)
    from ingestion.rss_ingest import run as rss_run
    rss_count = rss_run()
    logger.info(f"RSS result: {rss_count} articles")

    logger.info("=" * 60)
    logger.info("STEP 6: Scraping JLL insights")
    logger.info("=" * 60)
    from ingestion.scraper_jll import run as jll_run
    jll_count = jll_run()
    logger.info(f"JLL result: {jll_count} articles")

    logger.info("=" * 60)
    logger.info("STEP 7: Scraping Altus Group insights")
    logger.info("=" * 60)
    from ingestion.scraper_altus import run as altus_run
    altus_count = altus_run()
    logger.info(f"Altus result: {altus_count} articles")


def run_processing():
    logger.info("=" * 60)
    logger.info("STEP 8: Cleaning articles")
    logger.info("=" * 60)
    from processing.cleaner import run as clean_run
    clean_run()

    logger.info("=" * 60)
    logger.info("STEP 9: Extracting entities")
    logger.info("=" * 60)
    from processing.entity_extractor import run as entity_run
    entity_run()

    logger.info("=" * 60)
    logger.info("STEP 10: Classifying articles")
    logger.info("=" * 60)
    from processing.classifier import run as classify_run
    classify_run()

    logger.info("=" * 60)
    logger.info("STEP 11: Summarizing articles")
    logger.info("=" * 60)
    from processing.summarizer import run as summarize_run
    summarize_run()

    logger.info("=" * 60)
    logger.info("STEP 12: Linking entities across sources")
    logger.info("=" * 60)
    from processing.linker import run as link_run
    link_run()

    logger.info("=" * 60)
    logger.info("STEP 13: Generating insights")
    logger.info("=" * 60)
    from processing.insight_generator import run as insight_run
    insight_run()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    logger.info("CRE Pipeline: Starting full ingestion and processing run")

    try:
        run_ingestion()
    except Exception as e:
        logger.error(f"Ingestion failed: {e}", exc_info=True)

    try:
        run_processing()
    except Exception as e:
        logger.error(f"Processing failed: {e}", exc_info=True)

    logger.info("CRE Pipeline: All steps complete")
