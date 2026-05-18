"""Strategy and backtest Pydantic schemas."""

import uuid
from datetime import date

from pydantic import BaseModel, Field, field_validator


# ── Strategy ──

class FactorWeightItem(BaseModel):
    factor_code: str
    weight: float

    @field_validator("weight")
    @classmethod
    def weight_must_be_valid(cls, v: float) -> float:
        if v == 0:
            raise ValueError("weight cannot be zero")
        return v


class StrategyCreate(BaseModel):
    strategy_name: str
    strategy_type: str = "multi_factor"
    description: str | None = None
    universe: str | None = None
    factors: list[FactorWeightItem]
    rebalance_frequency: str = "monthly"
    top_n: int = Field(default=30, gt=0)
    benchmark: str | None = None

    @field_validator("factors")
    @classmethod
    def weights_must_sum_to_one(cls, v: list[FactorWeightItem]) -> list[FactorWeightItem]:
        total = sum(abs(fw.weight) for fw in v)
        if not abs(total - 1.0) < 1e-6:
            raise ValueError(f"Factor weights must sum to 1.0, got {total:.6f}")
        return v


class StrategyUpdate(BaseModel):
    strategy_name: str | None = None
    description: str | None = None
    universe: str | None = None
    factors: list[FactorWeightItem] | None = None
    rebalance_frequency: str | None = None
    top_n: int | None = Field(default=None, gt=0)
    benchmark: str | None = None
    status: str | None = None

    @field_validator("factors")
    @classmethod
    def weights_must_sum_to_one(cls, v: list[FactorWeightItem] | None) -> list[FactorWeightItem] | None:
        if v is None:
            return v
        total = sum(abs(fw.weight) for fw in v)
        if not abs(total - 1.0) < 1e-6:
            raise ValueError(f"Factor weights must sum to 1.0, got {total:.6f}")
        return v


class StrategyItem(BaseModel):
    strategy_id: uuid.UUID
    strategy_name: str
    strategy_type: str
    description: str | None = None
    universe: str | None = None
    config_json: dict | None = None
    status: str
    owner_name: str | None = None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class StrategyDetail(StrategyItem):
    backtest_count: int = 0
    latest_backtest_id: uuid.UUID | None = None


# ── Backtest ──

class BacktestCreate(BaseModel):
    strategy_id: uuid.UUID
    start_date: date
    end_date: date
    initial_capital: float = Field(default=10_000_000, gt=0)
    transaction_cost: float = Field(default=0.001, ge=0)
    slippage: float = Field(default=0.0005, ge=0)
    benchmark: str | None = None

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: date, info) -> date:
        if info.data and "start_date" in info.data and v <= info.data["start_date"]:
            raise ValueError("end_date must be after start_date")
        return v


class BacktestSubmitResponse(BaseModel):
    backtest_id: uuid.UUID
    status: str


class BacktestStatusResponse(BaseModel):
    backtest_id: uuid.UUID
    status: str
    progress: float | None = None
    error_message: str | None = None


class BacktestMetricsResponse(BaseModel):
    annual_return: float | None = None
    cumulative_return: float | None = None
    max_drawdown: float | None = None
    volatility: float | None = None
    sharpe: float | None = None
    sortino: float | None = None
    win_rate: float | None = None
    turnover: float | None = None
    var_95: float | None = None
    cvar_95: float | None = None


class BacktestResultResponse(BaseModel):
    backtest_id: uuid.UUID
    strategy_id: uuid.UUID
    strategy_name: str | None = None
    start_date: date
    end_date: date
    initial_capital: float
    metrics: BacktestMetricsResponse
    status: str
    error_message: str | None = None
    created_at: str

    model_config = {"from_attributes": True}


class NavRecord(BaseModel):
    trade_date: str
    nav: float | None = None
    benchmark_nav: float | None = None
    daily_return: float | None = None
    benchmark_return: float | None = None
    drawdown: float | None = None


class PositionRecord(BaseModel):
    trade_date: str
    asset_id: uuid.UUID
    asset_name: str | None = None
    symbol: str | None = None
    weight: float | None = None
    quantity: float | None = None
    market_value: float | None = None
