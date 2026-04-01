import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://cre_user:cre_pass@localhost:5432/cre_pipeline"
    fmp_api_key: str = ""
    gemini_api_key: str = ""

    # FMP base URL — stable replaces deprecated /api/v3/
    fmp_base_url: str = "https://financialmodelingprep.com/stable"

    # CRE tickers to track
    cre_tickers: list = ["CBRE", "JLL", "SPG", "PLD", "AMT", "DLR", "WELL", "BXP", "VNO", "SLG"]

    # RSS feeds
    rss_feeds: list = [
        "https://www.propertyweek.com/rss",
        "https://www.estategazette.com/rss",
    ]

    # Data directory
    data_dir: str = os.path.join(os.path.dirname(__file__), "data")

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
os.makedirs(settings.data_dir, exist_ok=True)
