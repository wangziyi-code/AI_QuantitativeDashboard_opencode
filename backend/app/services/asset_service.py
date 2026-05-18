"""Asset service — search, detail, prices, financials."""

import uuid
from datetime import date
from typing import Optional

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.asset import Asset, MarketPrice, FinancialStatement
from app.schemas.asset import AssetListItem, AssetDetail, PricePoint, FinancialSummary


async def search_assets(
    db: AsyncSession,
    *,
    keyword: Optional[str] = None,
    market: Optional[str] = None,
    asset_type: Optional[str] = None,
    industry: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[AssetListItem], int]:
    """Search assets with filters. Returns (items, total_count)."""
    query = select(Asset).where(Asset.status == "active")

    if keyword:
        query = query.where(
            or_(
                Asset.symbol.ilike(f"%{keyword}%"),
                Asset.name.ilike(f"%{keyword}%"),
            )
        )
    if market:
        query = query.where(Asset.market == market)
    if asset_type:
        query = query.where(Asset.asset_type == asset_type)
    if industry:
        query = query.where(Asset.industry == industry)

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    query = query.order_by(Asset.symbol).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    assets = result.scalars().all()

    items = [
        AssetListItem(
            asset_id=a.id,
            symbol=a.symbol,
            name=a.name,
            asset_type=a.asset_type,
            market=a.market,
            industry=a.industry,
        )
        for a in assets
    ]

    return items, total


async def get_asset_detail(db: AsyncSession, asset_id: uuid.UUID) -> AssetDetail | None:
    """Get full asset detail by ID."""
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if asset is None:
        return None

    return AssetDetail(
        asset_id=asset.id,
        symbol=asset.symbol,
        name=asset.name,
        asset_type=asset.asset_type,
        market=asset.market,
        currency=asset.currency,
        industry=asset.industry,
        sector=asset.sector,
        listing_date=asset.listing_date,
        status=asset.status,
    )


async def get_asset_prices(
    db: AsyncSession,
    asset_id: uuid.UUID,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> list[PricePoint]:
    """Get market prices for an asset."""
    query = select(MarketPrice).where(MarketPrice.asset_id == asset_id)

    if start_date:
        query = query.where(MarketPrice.trade_date >= start_date)
    if end_date:
        query = query.where(MarketPrice.trade_date <= end_date)

    # Default to last 1 year if no date range
    if not start_date and not end_date:
        query = query.order_by(MarketPrice.trade_date.desc()).limit(365)
    else:
        query = query.order_by(MarketPrice.trade_date)

    result = await db.execute(query)
    prices = result.scalars().all()

    return [
        PricePoint(
            trade_date=p.trade_date,
            open=float(p.open) if p.open else None,
            high=float(p.high) if p.high else None,
            low=float(p.low) if p.low else None,
            close=float(p.close) if p.close else None,
            adj_close=float(p.adj_close) if p.adj_close else None,
            volume=float(p.volume) if p.volume else None,
            amount=float(p.amount) if p.amount else None,
        )
        for p in prices
    ]


async def get_asset_financials(
    db: AsyncSession,
    asset_id: uuid.UUID,
    limit: int = 8,
) -> list[FinancialSummary]:
    """Get recent financial statements for an asset."""
    query = (
        select(FinancialStatement)
        .where(FinancialStatement.asset_id == asset_id)
        .order_by(FinancialStatement.report_date.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    financials = result.scalars().all()

    return [
        FinancialSummary(
            report_date=f.report_date,
            fiscal_year=f.fiscal_year,
            fiscal_quarter=f.fiscal_quarter,
            revenue=float(f.revenue) if f.revenue else None,
            net_income=float(f.net_income) if f.net_income else None,
            gross_margin=float(f.gross_margin) if f.gross_margin else None,
            roe=float(f.roe) if f.roe else None,
            operating_cash_flow=float(f.operating_cash_flow) if f.operating_cash_flow else None,
        )
        for f in financials
    ]
