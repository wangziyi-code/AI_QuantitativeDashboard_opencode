"""Portfolio and risk Pydantic schemas."""

import uuid
from datetime import date

from pydantic import BaseModel, Field


# ── Portfolio ──

class PortfolioCreate(BaseModel):
    portfolio_name: str
    owner_id: uuid.UUID | None = None
    base_currency: str = "CNY"
    benchmark: str | None = None


class PortfolioUpdate(BaseModel):
    portfolio_name: str | None = None
    benchmark: str | None = None
    status: str | None = None


class PortfolioItem(BaseModel):
    portfolio_id: uuid.UUID
    portfolio_name: str
    owner_name: str | None = None
    base_currency: str
    benchmark: str | None = None
    status: str
    created_at: str

    model_config = {"from_attributes": True}


class PortfolioDetail(PortfolioItem):
    position_count: int = 0
    latest_risk_date: str | None = None


# ── Portfolio Positions ──

class PositionItem(BaseModel):
    asset_id: uuid.UUID
    asset_name: str | None = None
    symbol: str | None = None
    industry: str | None = None
    trade_date: str
    quantity: float | None = None
    market_value: float | None = None
    weight: float | None = None
    cost_basis: float | None = None

    model_config = {"from_attributes": True}


class PositionListResponse(BaseModel):
    portfolio_id: uuid.UUID
    trade_date: str | None = None
    positions: list[PositionItem]


# ── Risk Metrics ──

class RiskMetricsResponse(BaseModel):
    portfolio_id: uuid.UUID
    metric_date: str
    volatility: float | None = None
    max_drawdown: float | None = None
    var_95: float | None = None
    cvar_95: float | None = None
    beta: float | None = None
    sharpe: float | None = None
    concentration: float | None = None
    leverage: float | None = None

    model_config = {"from_attributes": True}


class RiskMetricsHistoryResponse(BaseModel):
    portfolio_id: uuid.UUID
    metrics: list[RiskMetricsResponse]


# ── Stress Test ──

class StressTestRequest(BaseModel):
    scenario_type: str | None = None  # predefined scenario name
    custom_shocks: dict[str, float] | None = None  # asset_id -> shock return


class StressTestResponse(BaseModel):
    scenario: str
    description: str | None = None
    equity_shock_per_day: float | None = None
    duration_days: int | None = None
    portfolio_impact: float
    shocked_assets: list[str] | None = None


# ── Risk Alerts ──

class RiskAlertItem(BaseModel):
    alert_id: uuid.UUID
    portfolio_id: uuid.UUID
    portfolio_name: str | None = None
    alert_type: str
    severity: str
    title: str
    message: str | None = None
    metric_value: float | None = None
    threshold: float | None = None
    status: str
    resolved_by_name: str | None = None
    resolved_at: str | None = None
    created_at: str

    model_config = {"from_attributes": True}


class RiskAlertResolveRequest(BaseModel):
    resolution: str | None = None
    status: str = "resolved"


class RiskAlertListResponse(BaseModel):
    alerts: list[RiskAlertItem]
    total: int


# ── Correlation Matrix ──

class CorrelationMatrixResponse(BaseModel):
    portfolio_id: uuid.UUID
    trade_date: str | None = None
    asset_ids: list[str]
    matrix: list[list[float | None]]
