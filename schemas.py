from datetime import datetime, date
from typing import Optional, Any
from pydantic import BaseModel


# ── Article ──────────────────────────────────────────────────────────────────

class ArticleBase(BaseModel):
    title: str
    source: str
    source_url: Optional[str] = None
    published_date: Optional[date] = None
    category: Optional[str] = None


class ArticleList(ArticleBase):
    id: int
    summary: Optional[str] = None
    entities_json: Optional[dict] = {}
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ArticleDetail(ArticleList):
    content: Optional[str] = None


class ArticleSourceCount(BaseModel):
    source: str
    count: int


class ArticleCategoryCount(BaseModel):
    category: Optional[str]
    count: int


# ── LendingDeal ───────────────────────────────────────────────────────────────

class LendingDealBase(BaseModel):
    lender: Optional[str] = None
    borrower: Optional[str] = None
    loan_size_m: Optional[float] = None
    currency: Optional[str] = None
    asset_description: Optional[str] = None
    notes: Optional[str] = None
    region: Optional[str] = None
    deal_date: Optional[date] = None


class LendingDealOut(LendingDealBase):
    id: int
    model_config = {"from_attributes": True}


class LendingSummary(BaseModel):
    total_volume_uk: float
    total_volume_europe: float
    avg_deal_size_uk: float
    avg_deal_size_europe: float
    deal_count_uk: int
    deal_count_europe: int
    top_lenders: list[dict]


class LenderStats(BaseModel):
    lender: Optional[str]
    deal_count: int
    total_volume: float
    avg_deal_size: float


class RegionStats(BaseModel):
    region: Optional[str]
    deal_count: int
    total_volume: float
    avg_deal_size: float


# ── Property ──────────────────────────────────────────────────────────────────

class PropertyOut(BaseModel):
    id: int
    source: str
    list_price: Optional[float] = None
    sell_price: Optional[float] = None
    living_sqft: Optional[float] = None
    beds: Optional[int] = None
    baths: Optional[float] = None
    rooms: Optional[int] = None
    age: Optional[int] = None
    acres: Optional[float] = None
    taxes: Optional[float] = None
    zip: Optional[str] = None
    year: Optional[int] = None

    model_config = {"from_attributes": True}


class PropertyStats(BaseModel):
    avg_price_homes: Optional[float] = None
    avg_price_zillow: Optional[float] = None
    avg_sqft: Optional[float] = None
    avg_price_per_sqft: Optional[float] = None
    total_homes: int
    total_zillow: int


# ── Company ───────────────────────────────────────────────────────────────────

class CompanyOut(BaseModel):
    symbol: str
    name: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    market_cap: Optional[float] = None
    price: Optional[float] = None
    country: Optional[str] = None
    description: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Insight ───────────────────────────────────────────────────────────────────

class InsightOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    insight_type: Optional[str] = None
    data_json: Optional[dict] = {}
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ── Stats ─────────────────────────────────────────────────────────────────────

class OverviewStats(BaseModel):
    total_articles: int
    total_lending_deals: int
    total_properties: int
    total_companies: int
    articles_by_source: list[dict]
    articles_by_category: list[dict]


class TimelinePoint(BaseModel):
    month: str
    count: int


class GeoPoint(BaseModel):
    city: str
    state: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    article_count: int
    lending_volume: float


# ── Search ────────────────────────────────────────────────────────────────────

class SearchResult(BaseModel):
    id: int
    title: str
    summary: Optional[str] = None
    source: str
    category: Optional[str] = None
    published_date: Optional[date] = None
    entities_json: Optional[dict] = {}
    snippet: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Pagination ────────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    total: int
    page: int
    limit: int
    data: list[Any]
