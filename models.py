from datetime import datetime, date
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Text, Float, Date, DateTime,
    ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from database import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(Text, nullable=False)
    content = Column(Text)
    summary = Column(Text)
    source = Column(String(100), nullable=False)
    source_url = Column(Text, unique=True)
    published_date = Column(Date)
    category = Column(String(50))
    entities_json = Column(JSONB, default={})
    created_at = Column(DateTime, default=datetime.utcnow)

    city_links = relationship("ArticleCityLink", back_populates="article", cascade="all, delete-orphan")
    company_links = relationship("ArticleCompanyLink", back_populates="article", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_articles_source", "source"),
        Index("ix_articles_category", "category"),
        Index("ix_articles_published_date", "published_date"),
    )


class City(Base):
    __tablename__ = "cities"

    id = Column(Integer, primary_key=True, index=True)
    city = Column(String(100), nullable=False)
    state = Column(String(100))
    lat = Column(Float)
    lon = Column(Float)
    country = Column(String(10), default="US")

    article_links = relationship("ArticleCityLink", back_populates="city")

    __table_args__ = (
        UniqueConstraint("city", "state", "country", name="uq_city_state_country"),
    )


class LendingDeal(Base):
    __tablename__ = "lending_deals"

    id = Column(Integer, primary_key=True, index=True)
    lender = Column(String(255))
    borrower = Column(String(255))
    loan_size_m = Column(Float)
    currency = Column(String(10))
    asset_description = Column(Text)
    notes = Column(Text)
    region = Column(String(50))
    deal_date = Column(Date)

    __table_args__ = (
        Index("ix_lending_deals_lender", "lender"),
        Index("ix_lending_deals_region", "region"),
        Index("ix_lending_deals_deal_date", "deal_date"),
    )


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), nullable=False)
    list_price = Column(Float)
    sell_price = Column(Float)
    living_sqft = Column(Float)
    beds = Column(Integer)
    baths = Column(Float)
    rooms = Column(Integer)
    age = Column(Integer)
    acres = Column(Float)
    taxes = Column(Float)
    zip = Column(String(20))
    year = Column(Integer)

    __table_args__ = (
        Index("ix_properties_source", "source"),
        Index("ix_properties_zip", "zip"),
    )


class Company(Base):
    __tablename__ = "companies"

    symbol = Column(String(20), primary_key=True)
    name = Column(String(255))
    sector = Column(String(100))
    industry = Column(String(100))
    market_cap = Column(Float)
    price = Column(Float)
    country = Column(String(10))
    description = Column(Text)

    article_links = relationship("ArticleCompanyLink", back_populates="company")


class ArticleCityLink(Base):
    __tablename__ = "article_city_links"

    article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True)
    city_id = Column(Integer, ForeignKey("cities.id", ondelete="CASCADE"), primary_key=True)

    article = relationship("Article", back_populates="city_links")
    city = relationship("City", back_populates="article_links")


class ArticleCompanyLink(Base):
    __tablename__ = "article_company_links"

    article_id = Column(Integer, ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True)
    company_symbol = Column(String(20), ForeignKey("companies.symbol", ondelete="CASCADE"), primary_key=True)

    article = relationship("Article", back_populates="company_links")
    company = relationship("Company", back_populates="article_links")


class Insight(Base):
    __tablename__ = "insights"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    insight_type = Column(String(50))
    data_json = Column(JSONB, default={})
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_insights_insight_type", "insight_type"),
    )
