"""Generate data-driven insights from cross-source analysis."""
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from datetime import datetime
from sqlalchemy import text, func

from database import SessionLocal
from models import Article, LendingDeal, Property, City, ArticleCityLink, Insight

logger = logging.getLogger(__name__)


def clear_insights(db):
    db.query(Insight).delete()
    db.commit()


def insight_lending_hotspots(db) -> dict:
    """Insight 1: Lending Hotspots vs News Coverage."""
    # Articles per city
    city_article_counts = (
        db.query(City.city, func.count(ArticleCityLink.article_id).label("article_count"))
        .join(ArticleCityLink, City.id == ArticleCityLink.city_id)
        .group_by(City.city)
        .all()
    )

    # Lending volume by region
    region_volumes = (
        db.query(LendingDeal.region, func.sum(LendingDeal.loan_size_m).label("total_volume"))
        .filter(LendingDeal.loan_size_m != None)
        .group_by(LendingDeal.region)
        .all()
    )

    city_news = {row.city: row.article_count for row in city_article_counts}
    region_lending = {row.region: float(row.total_volume or 0) for row in region_volumes}

    total_articles = sum(city_news.values()) or 1
    total_lending = sum(region_lending.values()) or 1

    correlation_data = []
    for city, count in sorted(city_news.items(), key=lambda x: -x[1])[:20]:
        correlation_data.append({
            "city": city,
            "article_count": count,
            "news_share_pct": round(count / total_articles * 100, 2),
        })

    lending_breakdown = [
        {"region": r, "total_volume_m": v, "lending_share_pct": round(v / total_lending * 100, 2)}
        for r, v in sorted(region_lending.items(), key=lambda x: -x[1])
    ]

    description = (
        f"Analysis of {sum(city_news.values())} city mentions across news articles vs "
        f"£/€{total_lending:.0f}M total lending volume. "
        f"Top covered cities: {', '.join(list(city_news.keys())[:5])}. "
        f"Top lending region: {max(region_lending, key=region_lending.get, default='N/A')}."
    )

    return {
        "title": "Lending Hotspots vs News Coverage",
        "description": description,
        "insight_type": "correlation",
        "data_json": {
            "city_coverage": correlation_data,
            "lending_by_region": lending_breakdown,
        },
    }


def insight_lender_concentration(db) -> dict:
    """Insight 3: Lender Concentration Risk."""
    lender_stats = (
        db.query(
            LendingDeal.lender,
            func.count(LendingDeal.id).label("deal_count"),
            func.sum(LendingDeal.loan_size_m).label("total_volume"),
        )
        .filter(LendingDeal.lender != None, LendingDeal.loan_size_m != None)
        .group_by(LendingDeal.lender)
        .order_by(func.sum(LendingDeal.loan_size_m).desc())
        .all()
    )

    total_volume = sum(float(r.total_volume or 0) for r in lender_stats)
    top5_volume = sum(float(r.total_volume or 0) for r in lender_stats[:5])
    top5_pct = round(top5_volume / total_volume * 100, 1) if total_volume > 0 else 0

    lender_data = [
        {
            "lender": r.lender,
            "deal_count": r.deal_count,
            "total_volume_m": float(r.total_volume or 0),
            "market_share_pct": round(float(r.total_volume or 0) / total_volume * 100, 2) if total_volume > 0 else 0,
        }
        for r in lender_stats[:20]
    ]

    description = (
        f"Top 5 lenders control {top5_pct}% of total CRE lending volume "
        f"({len(lender_stats)} active lenders tracked). "
        f"High concentration indicates systemic risk exposure."
        if lender_stats else "Insufficient lending data available."
    )

    return {
        "title": "Lender Concentration Risk",
        "description": description,
        "insight_type": "anomaly",
        "data_json": {
            "top5_market_share_pct": top5_pct,
            "total_lenders": len(lender_stats),
            "lenders": lender_data,
        },
    }


def insight_uk_vs_europe(db) -> dict:
    """Insight 5: UK vs Continental Europe Lending Comparison."""
    uk_stats = (
        db.query(
            func.count(LendingDeal.id).label("deal_count"),
            func.avg(LendingDeal.loan_size_m).label("avg_size"),
            func.sum(LendingDeal.loan_size_m).label("total_volume"),
        )
        .filter(LendingDeal.region == "UK", LendingDeal.loan_size_m != None)
        .first()
    )

    eu_stats = (
        db.query(
            func.count(LendingDeal.id).label("deal_count"),
            func.avg(LendingDeal.loan_size_m).label("avg_size"),
            func.sum(LendingDeal.loan_size_m).label("total_volume"),
        )
        .filter(LendingDeal.region == "Continental Europe", LendingDeal.loan_size_m != None)
        .first()
    )

    uk_avg = round(float(uk_stats.avg_size or 0), 1)
    eu_avg = round(float(eu_stats.avg_size or 0), 1)

    # Cross-border lenders (appear in both regions)
    uk_lenders = {r[0] for r in db.query(LendingDeal.lender).filter(LendingDeal.region == "UK", LendingDeal.lender != None).distinct()}
    eu_lenders = {r[0] for r in db.query(LendingDeal.lender).filter(LendingDeal.region == "Continental Europe", LendingDeal.lender != None).distinct()}
    cross_border = len(uk_lenders & eu_lenders)

    description = (
        f"UK average deal size: £{uk_avg}M ({uk_stats.deal_count or 0} deals, "
        f"£{float(uk_stats.total_volume or 0):.0f}M total). "
        f"Continental Europe: €{eu_avg}M ({eu_stats.deal_count or 0} deals, "
        f"€{float(eu_stats.total_volume or 0):.0f}M total). "
        f"{cross_border} lenders operate cross-border in both markets."
    )

    return {
        "title": "UK vs Continental Europe Lending Comparison",
        "description": description,
        "insight_type": "correlation",
        "data_json": {
            "uk": {
                "deal_count": uk_stats.deal_count or 0,
                "avg_deal_size_m": uk_avg,
                "total_volume_m": float(uk_stats.total_volume or 0),
                "currency": "GBP",
            },
            "europe": {
                "deal_count": eu_stats.deal_count or 0,
                "avg_deal_size_m": eu_avg,
                "total_volume_m": float(eu_stats.total_volume or 0),
                "currency": "EUR",
            },
            "cross_border_lenders": cross_border,
        },
    }


def insight_sector_sentiment(db) -> dict:
    """Insight 4: Sector Sentiment from News."""
    category_counts = (
        db.query(Article.category, func.count(Article.id).label("count"))
        .filter(Article.category != None)
        .group_by(Article.category)
        .order_by(func.count(Article.id).desc())
        .all()
    )

    total = sum(r.count for r in category_counts) or 1
    breakdown = [
        {
            "category": r.category,
            "count": r.count,
            "pct": round(r.count / total * 100, 1),
        }
        for r in category_counts
    ]

    risk_count = next((r.count for r in category_counts if r.category == "risk"), 0)
    investment_count = next((r.count for r in category_counts if r.category == "investment"), 0)

    if investment_count > 0:
        ratio = round(risk_count / investment_count, 2)
        sentiment = "bearish" if ratio > 1.2 else "bullish" if ratio < 0.8 else "neutral"
    else:
        ratio = 0
        sentiment = "neutral"

    description = (
        f"News sentiment analysis across {total} articles. "
        f"Risk-related: {risk_count} articles ({round(risk_count/total*100,1)}%), "
        f"Investment-related: {investment_count} articles ({round(investment_count/total*100,1)}%). "
        f"Risk/Investment ratio: {ratio} — overall market sentiment is {sentiment}."
    )

    return {
        "title": "Sector Sentiment from News Coverage",
        "description": description,
        "insight_type": "trend",
        "data_json": {
            "sentiment": sentiment,
            "risk_investment_ratio": ratio,
            "breakdown": breakdown,
        },
    }


def insight_property_lending_correlation(db) -> dict:
    """Insight 2: Property Price vs Lending Volume Correlation."""
    # Average property prices
    prop_stats = (
        db.query(
            Property.source,
            func.avg(Property.list_price).label("avg_price"),
            func.count(Property.id).label("count"),
        )
        .filter(Property.list_price != None, Property.list_price > 0)
        .group_by(Property.source)
        .all()
    )

    # Lending volume by region
    region_stats = (
        db.query(
            LendingDeal.region,
            func.sum(LendingDeal.loan_size_m).label("total_volume"),
            func.count(LendingDeal.id).label("deal_count"),
        )
        .filter(LendingDeal.loan_size_m != None)
        .group_by(LendingDeal.region)
        .all()
    )

    property_data = [
        {"source": r.source, "avg_price": round(float(r.avg_price or 0), 0), "count": r.count}
        for r in prop_stats
    ]

    lending_data = [
        {"region": r.region, "total_volume_m": float(r.total_volume or 0), "deal_count": r.deal_count}
        for r in region_stats
    ]

    avg_prices = [r.avg_price for r in prop_stats if r.avg_price]
    overall_avg = round(sum(avg_prices) / len(avg_prices), 0) if avg_prices else 0

    description = (
        f"Property market analysis: avg list price across {sum(r['count'] for r in property_data)} properties: "
        f"${overall_avg:,.0f}. Cross-referenced with CRE lending: "
        f"{sum(r['deal_count'] for r in lending_data)} deals totalling "
        f"£/€{sum(r['total_volume_m'] for r in lending_data):.0f}M."
    )

    return {
        "title": "Property Price vs Lending Volume Correlation",
        "description": description,
        "insight_type": "correlation",
        "data_json": {
            "property_stats": property_data,
            "lending_stats": lending_data,
        },
    }


def run():
    db = SessionLocal()
    try:
        clear_insights(db)

        insight_fns = [
            insight_lending_hotspots,
            insight_property_lending_correlation,
            insight_lender_concentration,
            insight_sector_sentiment,
            insight_uk_vs_europe,
        ]

        for fn in insight_fns:
            try:
                data = fn(db)
                insight = Insight(
                    title=data["title"],
                    description=data["description"],
                    insight_type=data["insight_type"],
                    data_json=data["data_json"],
                    created_at=datetime.utcnow(),
                )
                db.add(insight)
            except Exception as e:
                logger.error(f"Failed to generate insight {fn.__name__}: {e}", exc_info=True)

        db.commit()
        count = db.query(Insight).count()
        logger.info(f"Generated {count} insights")
        return count

    except Exception as e:
        logger.error(f"Insight generation failed: {e}")
        db.rollback()
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = run()
    print(f"Generated {count} insights")
