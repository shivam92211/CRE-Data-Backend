from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    import time
    import logging
    logger = logging.getLogger(__name__)

    from models import (  # noqa: F401 - import to register models
        Article, City, LendingDeal, Property, Company,
        ArticleCityLink, ArticleCompanyLink, Insight
    )

    # Retry loop — DB container may not be fully ready when backend starts
    for attempt in range(1, 11):
        try:
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables created/verified.")
            return
        except Exception as e:
            logger.warning(f"DB not ready (attempt {attempt}/10): {e}")
            time.sleep(3)

    raise RuntimeError("Could not connect to the database after 10 attempts.")
