# CRE Data Intelligence Pipeline - Backend

A **FastAPI**-powered backend that ingests, processes, and serves Commercial Real Estate (CRE) data from multiple sources. It combines news articles, lending deal data, property listings, and public company profiles into a unified intelligence platform with AI-driven entity extraction, classification, summarization, and cross-source insight generation.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Data Models](#data-models)
- [Data Ingestion Pipeline](#data-ingestion-pipeline)
- [Processing Pipeline](#processing-pipeline)
- [API Endpoints](#api-endpoints)
- [Configuration & Environment Variables](#configuration--environment-variables)
- [Getting Started](#getting-started)
- [Docker](#docker)
- [Running the Pipeline](#running-the-pipeline)

---

## Architecture Overview

```
                    ┌─────────────────────────────────────────┐
                    │            Data Sources                  │
                    ├──────┬──────┬───────┬───────┬───────────┤
                    │ RSS  │ JLL  │ Altus │  FMP  │ CSV/XLSX  │
                    │Feeds │Scrape│Scrape │  API  │  Uploads  │
                    └──┬───┴──┬───┴───┬───┴───┬───┴─────┬─────┘
                       │      │       │       │         │
                       ▼      ▼       ▼       ▼         ▼
                    ┌─────────────────────────────────────────┐
                    │         Ingestion Layer                  │
                    │  rss_ingest · scraper_jll · scraper_altus│
                    │  fmp_api · csv_loader · xlsx_loader      │
                    └────────────────┬────────────────────────┘
                                     │
                                     ▼
                    ┌─────────────────────────────────────────┐
                    │         Processing Pipeline              │
                    │  cleaner → entity_extractor → classifier │
                    │  → summarizer → linker → insight_generator│
                    └────────────────┬────────────────────────┘
                                     │
                                     ▼
                    ┌─────────────────────────────────────────┐
                    │         PostgreSQL Database              │
                    │  articles · cities · properties          │
                    │  lending_deals · companies · insights    │
                    └────────────────┬────────────────────────┘
                                     │
                                     ▼
                    ┌─────────────────────────────────────────┐
                    │         FastAPI REST API                 │
                    │  /api/articles · /api/lending            │
                    │  /api/properties · /api/insights         │
                    │  /api/search · /api/stats · /api/upload  │
                    └─────────────────────────────────────────┘
```

---

## Tech Stack

| Layer        | Technology                                                    |
|--------------|---------------------------------------------------------------|
| Framework    | FastAPI 0.111, Uvicorn                                        |
| Database     | PostgreSQL with SQLAlchemy 2.0 ORM                            |
| Migrations   | Alembic                                                       |
| Validation   | Pydantic v2, pydantic-settings                                |
| NLP          | spaCy (`en_core_web_sm`) for NER                              |
| AI/LLM       | Google Gemini 2.5 Flash for article summarization             |
| Scraping     | BeautifulSoup4, lxml, feedparser, requests                    |
| Data Loading | pandas, openpyxl                                              |
| Runtime      | Python 3.11+, Docker                                          |

---

## Project Structure

```
backend/
├── main.py                    # FastAPI app entrypoint
├── config.py                  # Settings (env vars, tickers, feeds)
├── database.py                # SQLAlchemy engine, session, init_db
├── models.py                  # ORM models (Article, City, Property, etc.)
├── schemas.py                 # Pydantic request/response schemas
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Container build config
├── .env                       # Environment variables (not committed)
│
├── ingestion/                 # Data ingestion modules
│   ├── run_all.py             # Orchestrator: runs all ingestion + processing
│   ├── csv_loader.py          # Loads cities.csv, homes.csv, zillow.csv
│   ├── xlsx_loader.py         # Loads CRE lending deals from Excel
│   ├── fmp_api.py             # Fetches company profiles from FMP API
│   ├── rss_ingest.py          # Ingests articles from RSS feeds
│   ├── scraper_jll.py         # Scrapes JLL Trends & Insights articles
│   └── scraper_altus.py       # Scrapes Altus Group Insights articles
│
├── processing/                # NLP & analytics processing modules
│   ├── cleaner.py             # Strips HTML, normalizes whitespace
│   ├── entity_extractor.py    # spaCy NER for cities, orgs, sectors
│   ├── classifier.py          # Rule-based article categorization
│   ├── summarizer.py          # Gemini LLM or extractive summarization
│   ├── linker.py              # Cross-source entity linking
│   └── insight_generator.py   # Generates data-driven insights
│
├── routers/                   # API route handlers
│   ├── articles.py            # Article CRUD & filtering
│   ├── lending.py             # Lending deals & analytics
│   ├── properties.py          # Property listings & price analysis
│   ├── insights.py            # Generated insights
│   ├── search.py              # Full-text article search
│   ├── stats.py               # Dashboard stats, timeline, geo data
│   └── upload.py              # File upload & pipeline trigger
│
└── data/                      # Data directory (auto-created)
    ├── cities.csv             # US cities with coordinates
    ├── homes.csv              # Home sale listings
    ├── zillow.csv             # Zillow property data
    └── cre_lending.xlsx       # UK & Europe CRE lending deals
```

---

## Data Models

### Core Tables

| Model               | Table                  | Description                                             |
|----------------------|------------------------|---------------------------------------------------------|
| `Article`            | `articles`             | News articles from RSS feeds and web scrapers           |
| `City`               | `cities`               | US cities with lat/lon coordinates                      |
| `LendingDeal`        | `lending_deals`        | CRE lending deals (UK & Continental Europe)             |
| `Property`           | `properties`           | Property listings from homes.csv and zillow.csv         |
| `Company`            | `companies`            | Public CRE companies from FMP (keyed by ticker symbol)  |
| `Insight`            | `insights`             | Auto-generated cross-source analytical insights         |

### Link Tables (Many-to-Many)

| Model                | Table                  | Description                                             |
|----------------------|------------------------|---------------------------------------------------------|
| `ArticleCityLink`    | `article_city_links`   | Associates articles with mentioned cities               |
| `ArticleCompanyLink` | `article_company_links`| Associates articles with mentioned companies            |

### Key Fields

**Article**: `title`, `content`, `summary`, `source`, `source_url` (unique), `published_date`, `category`, `entities_json` (JSONB)

**LendingDeal**: `lender`, `borrower`, `loan_size_m` (millions), `currency` (GBP/EUR), `asset_description`, `region` (UK / Continental Europe), `deal_date`

**Property**: `source` (homes/zillow), `list_price`, `sell_price`, `living_sqft`, `beds`, `baths`, `zip`, `year`

**Company**: `symbol` (PK), `name`, `sector`, `industry`, `market_cap`, `price`, `description`

---

## Data Ingestion Pipeline

The ingestion layer collects data from 6 source types:

### 1. CSV Loader (`ingestion/csv_loader.py`)
- Loads **cities.csv** into the `cities` table (with DMS-to-decimal coordinate conversion)
- Loads **homes.csv** into `properties` (source=`homes`)
- Loads **zillow.csv** into `properties` (source=`zillow`)
- Flexible column mapping handles varying CSV header formats

### 2. XLSX Loader (`ingestion/xlsx_loader.py`)
- Parses **cre_lending.xlsx** with two sheets: "UK deals" (GBP) and "Continental Europe deals" (EUR)
- Handles date marker rows that apply to subsequent deals
- Extracts lender, borrower, loan size, asset description, and notes

### 3. FMP API (`ingestion/fmp_api.py`)
- Fetches company profiles from the **Financial Modeling Prep** stable API
- Tracks 10 CRE tickers by default: `CBRE`, `JLL`, `SPG`, `PLD`, `AMT`, `DLR`, `WELL`, `BXP`, `VNO`, `SLG`
- Upserts company data (symbol, name, sector, market cap, price, etc.)

### 4. RSS Feeds (`ingestion/rss_ingest.py`)
- Ingests articles from CRE news RSS feeds:
  - Property Week
  - Estate Gazette
  - CoStar News
- Strips HTML from summaries, deduplicates by URL

### 5. JLL Scraper (`ingestion/scraper_jll.py`)
- Scrapes articles from JLL UK Trends & Insights
- Extracts title, content, publication date from article pages
- Falls back to local JSON cache if scraping is blocked

### 6. Altus Group Scraper (`ingestion/scraper_altus.py`)
- Scrapes articles from Altus Group Insights
- Same extraction and fallback pattern as JLL scraper

---

## Processing Pipeline

After ingestion, articles go through a 6-step processing pipeline:

### Step 1: Cleaner (`processing/cleaner.py`)
Strips residual HTML tags and normalizes whitespace in article titles and content.

### Step 2: Entity Extractor (`processing/entity_extractor.py`)
- Uses **spaCy NER** (`en_core_web_sm`) to extract:
  - **Cities** (GPE entities)
  - **Organizations** (ORG entities)
  - **CRE Sectors** via keyword matching (office, retail, industrial, residential, hospitality, healthcare, data centre, mixed use)
- Falls back to keyword-only extraction if spaCy is unavailable
- Stores extracted entities in `entities_json` (JSONB column)
- Creates `ArticleCityLink` and `ArticleCompanyLink` records

### Step 3: Classifier (`processing/classifier.py`)
Rule-based keyword classifier that categorizes articles into:
- `market_trend` - market performance, forecasts, indices
- `investment` - deals, acquisitions, fund activity
- `risk` - downturns, defaults, economic headwinds
- `policy` - regulations, ESG, planning, government
- `company_news` - appointments, earnings, mergers

### Step 4: Summarizer (`processing/summarizer.py`)
- **Primary**: Uses **Google Gemini 2.5 Flash** to generate 2-3 sentence summaries focused on key facts, market implications, and entities
- **Fallback**: Extractive summarization (first 2-3 meaningful sentences) when Gemini API key is not configured
- Processes articles in batches of 10

### Step 5: Linker (`processing/linker.py`)
Cross-source entity linking that connects articles to cities and companies by:
- Matching entities from `entities_json`
- Scanning article text for city names and company names/symbols
- Creates `ArticleCityLink` and `ArticleCompanyLink` records

### Step 6: Insight Generator (`processing/insight_generator.py`)
Generates 5 data-driven insights from cross-source analysis:

| Insight                                  | Type          | Description                                                     |
|------------------------------------------|---------------|-----------------------------------------------------------------|
| Lending Hotspots vs News Coverage        | `correlation` | Compares city-level news coverage with regional lending volume  |
| Property Price vs Lending Correlation    | `correlation` | Cross-references property prices with CRE lending activity     |
| Lender Concentration Risk                | `anomaly`     | Identifies market share concentration among top lenders         |
| Sector Sentiment from News               | `trend`       | Derives market sentiment from risk vs investment article ratios |
| UK vs Continental Europe Lending         | `correlation` | Compares deal sizes, volumes, and cross-border lender activity  |

---

## API Endpoints

All endpoints are prefixed with `/api` unless noted otherwise.

### Root & Health

| Method | Path       | Description             |
|--------|------------|-------------------------|
| `GET`  | `/`        | API status check        |
| `GET`  | `/health`  | Health check endpoint   |

### Articles

| Method | Path                     | Description                                    |
|--------|--------------------------|------------------------------------------------|
| `GET`  | `/api/articles`          | List articles (paginated, filterable)          |
| `GET`  | `/api/articles/{id}`     | Get article detail by ID                       |
| `GET`  | `/api/articles/sources`  | Count of articles grouped by source            |
| `GET`  | `/api/articles/categories`| Count of articles grouped by category         |

**Query Parameters** for `GET /api/articles`:
- `page` (int, default 1)
- `limit` (int, 1-100, default 20)
- `source` - filter by source name
- `category` - filter by category
- `city` - filter by city name (partial match)
- `company` - filter by company name or symbol (partial match)
- `date_from`, `date_to` - date range filter

### Lending Deals

| Method | Path                      | Description                                   |
|--------|---------------------------|-----------------------------------------------|
| `GET`  | `/api/lending`            | List deals (paginated, filterable)            |
| `GET`  | `/api/lending/summary`    | UK vs Europe volume, avg deal size, top lenders|
| `GET`  | `/api/lending/by-lender`  | Deal count, volume, avg size per lender       |
| `GET`  | `/api/lending/by-region`  | Deal count, volume, avg size per region       |

**Query Parameters** for `GET /api/lending`:
- `page`, `limit` (1-200)
- `region` - filter by region
- `lender` - partial match on lender name
- `borrower` - partial match on borrower name
- `min_amount`, `max_amount` - loan size filter (millions)

### Properties

| Method | Path                           | Description                                 |
|--------|--------------------------------|---------------------------------------------|
| `GET`  | `/api/properties`              | List properties (paginated, filterable)     |
| `GET`  | `/api/properties/stats`        | Avg prices, sqft, counts by source          |
| `GET`  | `/api/properties/price-analysis`| Price/sqft distribution, sell/list ratios, by zip |

**Query Parameters** for `GET /api/properties`:
- `page`, `limit` (1-200)
- `source` - `homes` or `zillow`
- `min_price`, `max_price`
- `beds`, `baths`

### Insights

| Method | Path                          | Description                                |
|--------|-------------------------------|--------------------------------------------|
| `GET`  | `/api/insights`               | List all insights (filterable by type)     |
| `GET`  | `/api/insights/{id}`          | Get insight detail by ID                   |
| `POST` | `/api/insights/regenerate`    | Trigger insight regeneration (background)  |

### Search

| Method | Path            | Description                                       |
|--------|-----------------|---------------------------------------------------|
| `GET`  | `/api/search`   | Full-text search across article title, content, summary |

**Query Parameters**:
- `q` (required) - search query
- `source` - filter by source
- `category` - filter by category
- `limit` (1-100, default 20)

### Stats & Dashboard

| Method | Path                  | Description                                          |
|--------|-----------------------|------------------------------------------------------|
| `GET`  | `/api/stats/overview` | Total counts, articles by source/category            |
| `GET`  | `/api/stats/timeline` | Monthly article count timeline                       |
| `GET`  | `/api/stats/geo`      | City-level article counts with coordinates (for maps)|

### Upload & Pipeline

| Method | Path                  | Description                                          |
|--------|-----------------------|------------------------------------------------------|
| `POST` | `/api/upload/file`    | Upload a CSV or XLSX data file                       |
| `GET`  | `/api/upload/files`   | List uploaded data files                             |
| `POST` | `/api/pipeline/run`   | Trigger full ingestion + processing pipeline         |
| `GET`  | `/api/pipeline/status`| Get pipeline run status and log output               |

**Accepted upload files**: `cities.csv`, `homes.csv`, `zillow.csv`, any `.xlsx` (saved as `cre_lending.xlsx`)

---

## Configuration & Environment Variables

Configuration is managed via `config.py` using **pydantic-settings**, loading from a `.env` file.

| Variable         | Description                                    | Default                                              |
|------------------|------------------------------------------------|------------------------------------------------------|
| `DATABASE_URL`   | PostgreSQL connection string                   | `postgresql://cre_user:cre_pass@localhost:5432/cre_pipeline` |
| `FMP_API_KEY`    | Financial Modeling Prep API key                | `""` (skips FMP ingestion if empty)                  |
| `GEMINI_API_KEY` | Google Gemini API key for summarization         | `""` (falls back to extractive summaries if empty)   |

### Tracked CRE Tickers (configurable in `config.py`)

`CBRE`, `JLL`, `SPG`, `PLD`, `AMT`, `DLR`, `WELL`, `BXP`, `VNO`, `SLG`

---

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- (Optional) FMP API key for company data
- (Optional) Google Gemini API key for AI summarization

### Installation

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm
```

### Environment Setup

Create a `.env` file in the `backend/` directory:

```env
DATABASE_URL=postgresql://cre_user:cre_pass@localhost:5432/cre_pipeline
FMP_API_KEY=your_fmp_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
```

### Run the API Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

---

## Docker

### Build and Run

```bash
docker build -t cre-backend .
docker run -p 8000:8000 --env-file .env cre-backend
```

The Dockerfile uses `python:3.11-slim`, installs system dependencies (`gcc`, `libpq-dev`), installs Python packages, downloads the spaCy model, and starts Uvicorn on port 8000.

---

## Running the Pipeline

### Via API (recommended)

```bash
# Trigger the full pipeline
curl -X POST http://localhost:8000/api/pipeline/run

# Check status
curl http://localhost:8000/api/pipeline/status
```

### Via CLI

```bash
cd backend
python -m ingestion.run_all
```

### Pipeline Steps (in order)

1. **Initialize database** - create/verify all tables
2. **Load CSV data** - cities, homes, zillow
3. **Load XLSX lending data** - UK & Continental Europe deals
4. **Fetch FMP company data** - CRE company profiles
5. **Ingest RSS feeds** - Property Week, Estate Gazette, CoStar
6. **Scrape JLL insights** - with fallback to cached data
7. **Scrape Altus Group insights** - with fallback to cached data
8. **Clean articles** - HTML stripping, whitespace normalization
9. **Extract entities** - spaCy NER for cities, orgs, sectors
10. **Classify articles** - rule-based categorization
11. **Summarize articles** - Gemini LLM or extractive fallback
12. **Link entities** - cross-source city & company linking
13. **Generate insights** - 5 data-driven analytical insights

The pipeline runs in a background thread when triggered via API. Status and logs are available at `/api/pipeline/status`.
