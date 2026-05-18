"""Strategy and backtest service layer."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.strategy import BacktestNAV, BacktestPosition, BacktestResult, StrategyDefinition
from app.schemas.common import PaginatedResponse
from app.schemas.strategy import (
    BacktestCreate,
    BacktestMetricsResponse,
    BacktestResultResponse,
    BacktestStatusResponse,
    StrategyCreate,
    StrategyDetail,
    StrategyItem,
    StrategyUpdate,
)
from app.services.audit_service import get_risk_level, log_audit
from app.tasks.backtest_tasks import run_backtest_task


def _config_from_create(data: StrategyCreate) -> dict:
    """Build config_json from StrategyCreate fields."""
    return {
        "factors": [{"factor_code": f.factor_code, "weight": f.weight} for f in data.factors],
        "rebalance_frequency": data.rebalance_frequency,
        "top_n": data.top_n,
        "benchmark": data.benchmark,
    }


async def create_strategy(
    db: AsyncSession,
    data: StrategyCreate,
    owner_id: uuid.UUID | None = None,
) -> StrategyItem:
    config = _config_from_create(data)
    strategy = StrategyDefinition(
        strategy_name=data.strategy_name,
        strategy_type=data.strategy_type,
        description=data.description,
        owner_id=owner_id,
        universe=data.universe,
        config_json=config,
        status="draft",
    )
    db.add(strategy)
    await db.commit()
    await db.refresh(strategy)

    owner_name = strategy.owner.name if strategy.owner else None
    return StrategyItem(
        strategy_id=strategy.id,
        strategy_name=strategy.strategy_name,
        strategy_type=strategy.strategy_type,
        description=strategy.description,
        universe=strategy.universe,
        config_json=strategy.config_json,
        status=strategy.status,
        owner_name=owner_name,
        created_at=strategy.created_at.isoformat(),
        updated_at=strategy.updated_at.isoformat(),
    )


async def list_strategies(
    db: AsyncSession,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedResponse:
    query = select(StrategyDefinition)
    if status:
        query = query.where(StrategyDefinition.status == status)

    total_result = await db.execute(select(func.count()).select_from(StrategyDefinition))
    total = total_result.scalar() or 0

    result = await db.execute(
        query.order_by(StrategyDefinition.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    strategies = result.scalars().all()

    items = [
        StrategyItem(
            strategy_id=s.id,
            strategy_name=s.strategy_name,
            strategy_type=s.strategy_type,
            description=s.description,
            universe=s.universe,
            config_json=s.config_json,
            status=s.status,
            owner_name=s.owner.name if s.owner else None,
            created_at=s.created_at.isoformat(),
            updated_at=s.updated_at.isoformat(),
        )
        for s in strategies
    ]
    return PaginatedResponse(items=[i.model_dump() for i in items], total=total, page=page, page_size=page_size)


async def get_strategy_detail(db: AsyncSession, strategy_id: uuid.UUID) -> StrategyDetail | None:
    result = await db.execute(
        select(StrategyDefinition).where(StrategyDefinition.id == strategy_id)
    )
    s = result.scalar_one_or_none()
    if s is None:
        return None

    # Count backtests
    bt_count_result = await db.execute(
        select(func.count()).where(BacktestResult.strategy_id == strategy_id)
    )
    bt_count = bt_count_result.scalar() or 0

    # Latest backtest
    latest_bt = await db.execute(
        select(BacktestResult.id)
        .where(BacktestResult.strategy_id == strategy_id)
        .order_by(BacktestResult.created_at.desc())
        .limit(1)
    )
    latest_bt_id = latest_bt.scalar_one_or_none()

    return StrategyDetail(
        strategy_id=s.id,
        strategy_name=s.strategy_name,
        strategy_type=s.strategy_type,
        description=s.description,
        universe=s.universe,
        config_json=s.config_json,
        status=s.status,
        owner_name=s.owner.name if s.owner else None,
        created_at=s.created_at.isoformat(),
        updated_at=s.updated_at.isoformat(),
        backtest_count=bt_count,
        latest_backtest_id=latest_bt_id,
    )


async def update_strategy(
    db: AsyncSession,
    strategy_id: uuid.UUID,
    data: StrategyUpdate,
) -> StrategyItem | None:
    result = await db.execute(
        select(StrategyDefinition).where(StrategyDefinition.id == strategy_id)
    )
    strategy = result.scalar_one_or_none()
    if strategy is None:
        return None

    if data.strategy_name is not None:
        strategy.strategy_name = data.strategy_name
    if data.description is not None:
        strategy.description = data.description
    if data.universe is not None:
        strategy.universe = data.universe
    if data.status is not None:
        strategy.status = data.status

    # Update config if factors changed
    if data.factors is not None or data.rebalance_frequency is not None or data.top_n is not None:
        config = strategy.config_json or {}
        if data.factors is not None:
            config["factors"] = [{"factor_code": f.factor_code, "weight": f.weight} for f in data.factors]
        if data.rebalance_frequency is not None:
            config["rebalance_frequency"] = data.rebalance_frequency
        if data.top_n is not None:
            config["top_n"] = data.top_n
        if data.benchmark is not None:
            config["benchmark"] = data.benchmark
        strategy.config_json = config

    await db.commit()
    await db.refresh(strategy)

    owner_name = strategy.owner.name if strategy.owner else None
    return StrategyItem(
        strategy_id=strategy.id,
        strategy_name=strategy.strategy_name,
        strategy_type=strategy.strategy_type,
        description=strategy.description,
        universe=strategy.universe,
        config_json=strategy.config_json,
        status=strategy.status,
        owner_name=owner_name,
        created_at=strategy.created_at.isoformat(),
        updated_at=strategy.updated_at.isoformat(),
    )


async def delete_strategy(db: AsyncSession, strategy_id: uuid.UUID) -> bool:
    result = await db.execute(
        select(StrategyDefinition).where(StrategyDefinition.id == strategy_id)
    )
    strategy = result.scalar_one_or_none()
    if strategy is None:
        return False
    await db.delete(strategy)
    await db.commit()
    return True


async def submit_backtest(
    db: AsyncSession,
    data: BacktestCreate,
    created_by: uuid.UUID | None = None,
) -> BacktestResult:
    backtest = BacktestResult(
        strategy_id=data.strategy_id,
        start_date=data.start_date,
        end_date=data.end_date,
        initial_capital=data.initial_capital,
        config_json={
            "transaction_cost": data.transaction_cost,
            "slippage": data.slippage,
            "benchmark": data.benchmark,
        },
        status="queued",
        created_by=created_by,
    )
    db.add(backtest)
    await db.commit()
    await db.refresh(backtest)

    # Get strategy config for the task
    strat_result = await db.execute(
        select(StrategyDefinition).where(StrategyDefinition.id == data.strategy_id)
    )
    strategy = strat_result.scalar_one_or_none()
    config_json = strategy.config_json if strategy else {}

    # Dispatch Celery task
    run_backtest_task.delay(
        str(backtest.id),
        {
            "start_date": data.start_date.isoformat(),
            "end_date": data.end_date.isoformat(),
            "initial_capital": data.initial_capital,
            "transaction_cost": data.transaction_cost,
            "slippage": data.slippage,
            "top_n": config_json.get("top_n", 30),
            "rebalance_frequency": config_json.get("rebalance_frequency", "monthly"),
            "factor_weights": {f["factor_code"]: f["weight"] for f in config_json.get("factors", [])},
            "benchmark": data.benchmark or config_json.get("benchmark"),
        },
    )

    return backtest


async def get_backtest_status(db: AsyncSession, backtest_id: uuid.UUID) -> BacktestStatusResponse | None:
    result = await db.execute(
        select(BacktestResult).where(BacktestResult.id == backtest_id)
    )
    bt = result.scalar_one_or_none()
    if bt is None:
        return None
    return BacktestStatusResponse(
        backtest_id=bt.id,
        status=bt.status,
        error_message=bt.error_message,
    )


async def get_backtest_result(db: AsyncSession, backtest_id: uuid.UUID) -> BacktestResultResponse | None:
    result = await db.execute(
        select(BacktestResult).where(BacktestResult.id == backtest_id)
    )
    bt = result.scalar_one_or_none()
    if bt is None:
        return None

    strategy_name = bt.strategy.strategy_name if bt.strategy else None

    return BacktestResultResponse(
        backtest_id=bt.id,
        strategy_id=bt.strategy_id,
        strategy_name=strategy_name,
        start_date=bt.start_date,
        end_date=bt.end_date,
        initial_capital=float(bt.initial_capital),
        metrics=BacktestMetricsResponse(
            annual_return=float(bt.annual_return) if bt.annual_return is not None else None,
            cumulative_return=float(bt.cumulative_return) if bt.cumulative_return is not None else None,
            max_drawdown=float(bt.max_drawdown) if bt.max_drawdown is not None else None,
            volatility=float(bt.volatility) if bt.volatility is not None else None,
            sharpe=float(bt.sharpe) if bt.sharpe is not None else None,
            sortino=float(bt.sortino) if bt.sortino is not None else None,
            win_rate=float(bt.win_rate) if bt.win_rate is not None else None,
            turnover=float(bt.turnover) if bt.turnover is not None else None,
            var_95=float(bt.var_95) if bt.var_95 is not None else None,
            cvar_95=float(bt.cvar_95) if bt.cvar_95 is not None else None,
        ),
        status=bt.status,
        error_message=bt.error_message,
        created_at=bt.created_at.isoformat(),
    )


async def get_backtest_nav(db: AsyncSession, backtest_id: uuid.UUID) -> list[dict]:
    result = await db.execute(
        select(BacktestNAV)
        .where(BacktestNAV.backtest_id == backtest_id)
        .order_by(BacktestNAV.trade_date)
    )
    records = result.scalars().all()
    return [
        {
            "trade_date": r.trade_date.isoformat(),
            "nav": float(r.nav) if r.nav is not None else None,
            "benchmark_nav": float(r.benchmark_nav) if r.benchmark_nav is not None else None,
            "daily_return": float(r.daily_return) if r.daily_return is not None else None,
            "benchmark_return": float(r.benchmark_return) if r.benchmark_return is not None else None,
            "drawdown": float(r.drawdown) if r.drawdown is not None else None,
        }
        for r in records
    ]


async def get_backtest_positions(
    db: AsyncSession,
    backtest_id: uuid.UUID,
    trade_date: date | None = None,
) -> list[dict]:
    query = select(BacktestPosition).where(BacktestPosition.backtest_id == backtest_id)
    if trade_date:
        query = query.where(BacktestPosition.trade_date == trade_date)

    result = await db.execute(query.order_by(BacktestPosition.trade_date, BacktestPosition.weight.desc()))
    records = result.scalars().all()

    return [
        {
            "trade_date": r.trade_date.isoformat(),
            "asset_id": str(r.asset_id),
            "asset_name": r.asset.name if r.asset else None,
            "symbol": r.asset.symbol if r.asset else None,
            "weight": float(r.weight) if r.weight is not None else None,
            "quantity": float(r.quantity) if r.quantity is not None else None,
            "market_value": float(r.market_value) if r.market_value is not None else None,
        }
        for r in records
    ]
