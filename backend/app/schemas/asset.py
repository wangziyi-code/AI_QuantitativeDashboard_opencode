"""Asset-related Pydantic schemas."""

import uuid
from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


# ── Asset ──

class AssetListItem(BaseModel):
    """Asset row in list/search results."""
    asset_id: uuid.UUID
    symbol: str
    name: str
    asset_type: str
    market: str
    industry: Optional[str] = None
    last_price: Optional[float] = None
    daily_return: Optional[float] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    roe: Optional[float] = None
    total_score: Optional[float] = None
    risk_level: Optional[str] = None

    model_config = {"from_attributes": True}


class AssetDetail(BaseModel):
    """Full asset detail."""
    asset_id: uuid.UUID
    symbol: str
    name: str
    asset_type: str
    market: str
    currency: str
    industry: Optional[str] = None
    sector: Optional[str] = None
    listing_date: Optional[date] = None
    status: str

    model_config = {"from_attributes": True}


class AssetListParams(BaseModel):
    """Query params for asset list."""
    keyword: Optional[str] = None
    market: Optional[str] = None
    asset_type: Optional[str] = None
    industry: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


# ── Market Price ──

class PricePoint(BaseModel):
    """Single price data point."""
    trade_date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    adj_close: Optional[float] = None
    volume: Optional[float] = None
    amount: Optional[float] = None

    model_config = {"from_attributes": True}


class PriceQueryParams(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    frequency: str = Field(default="daily", pattern="^(daily|weekly|monthly)$")


# ── Financial Statement ──

class FinancialSummary(BaseModel):
    """Financial data for asset detail page."""
    report_date: date
    fiscal_year: Optional[int] = None
    fiscal_quarter: Optional[int] = None
    revenue: Optional[float] = None
    net_income: Optional[float] = None
    gross_margin: Optional[float] = None
    roe: Optional[float] = None
    operating_cash_flow: Optional[float] = None

    model_config = {"from_attributes": True}
