"""Portfolio and risk service — orchestration layer.

Calls quant/risk.py for computation, db for persistence, audit for logging.
No business formulas in this file.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

import pandas as pd
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.portfolio import Portfolio, PortfolioPosition, RiskMetric, RiskAlert
from app.db.models.asset import Asset, MarketPrice
from app.db.models.user import User
from app.quant.risk import (
    compute_portfolio_risk_metrics,
    evaluate_risk_alerts,
    run_stress_test,
    correlation_matrix,
)
from app.services.audit_service import log_audit


# ── Portfolio CRUD ──

async def list_portfolios(db: AsyncSession, owner_id: uuid.UUID | None = None) -> list[dict]:
    """List all portfolios, optionally filtered by owner."""
    stmt = select(Portfolio).order_by(desc(Portfolio.created_at))
    if owner_id:
        stmt = stmt.where(Portfolio.owner_id == owner_id)
    result = await db.execute(stmt)
    portfolios = result.scalars().all()

    items = []
    for p in portfolios:
        owner_name = None
        if p.owner:
            owner_name = p.owner.username
        items.append({
            "portfolio_id": p.id,
            "portfolio_name": p.portfolio_name,
            "owner_name": owner_name,
            "base_currency": p.base_currency,
            "benchmark": p.benchmark,
            "status": p.status,
            "created_at": p.created_at.isoformat() if p.created_at else "",
        })
    return items


async def get_portfolio(db: AsyncSession, portfolio_id: uuid.UUID) -> dict | None:
    """Get portfolio detail with position count and latest risk date."""
    stmt = select(Portfolio).where(Portfolio.id == portfolio_id)
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        return None

    owner_name = portfolio.owner.username if portfolio.owner else None

    # Position count (latest date)
    pos_count_stmt = (
        select(PortfolioPosition)
        .where(PortfolioPosition.portfolio_id == portfolio_id)
        .order_by(desc(PortfolioPosition.trade_date))
        .limit(1)
    )
    pos_result = await db.execute(pos_count_stmt)
    latest_pos = pos_result.scalars().first()

    position_count = 0
    if latest_pos:
        count_stmt = (
            select(PortfolioPosition)
            .where(and_(
                PortfolioPosition.portfolio_id == portfolio_id,
                PortfolioPosition.trade_date == latest_pos.trade_date,
            ))
        )
        count_result = await db.execute(count_stmt)
        position_count = len(count_result.scalars().all())

    # Latest risk date
    risk_stmt = (
        select(RiskMetric.metric_date)
        .where(RiskMetric.portfolio_id == portfolio_id)
        .order_by(desc(RiskMetric.metric_date))
        .limit(1)
    )
    risk_result = await db.execute(risk_stmt)
    latest_risk_date = risk_result.scalar_one_or_none()

    return {
        "portfolio_id": portfolio.id,
        "portfolio_name": portfolio.portfolio_name,
        "owner_name": owner_name,
        "base_currency": portfolio.base_currency,
        "benchmark": portfolio.benchmark,
        "status": portfolio.status,
        "created_at": portfolio.created_at.isoformat() if portfolio.created_at else "",
        "position_count": position_count,
        "latest_risk_date": latest_risk_date.isoformat() if latest_risk_date else None,
    }


async def create_portfolio(db: AsyncSession, data: dict, user_id: uuid.UUID) -> dict:
    """Create a new portfolio."""
    portfolio = Portfolio(
        portfolio_name=data["portfolio_name"],
        owner_id=data.get("owner_id") or user_id,
        base_currency=data.get("base_currency", "CNY"),
        benchmark=data.get("benchmark"),
    )
    db.add(portfolio)
    await db.commit()
    await db.refresh(portfolio)
    await log_audit(db, user_id=user_id, action="create_portfolio", resource_type="portfolio", resource_id=str(portfolio.id))
    return await get_portfolio(db, portfolio.id)


async def update_portfolio(db: AsyncSession, portfolio_id: uuid.UUID, data: dict, user_id: uuid.UUID) -> dict | None:
    """Update portfolio fields."""
    stmt = select(Portfolio).where(Portfolio.id == portfolio_id)
    result = await db.execute(stmt)
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        return None
    for key, value in data.items():
        if value is not None and hasattr(portfolio, key):
            setattr(portfolio, key, value)
    await db.commit()
    await log_audit(db, user_id=user_id, action="update_portfolio", resource_type="portfolio", resource_id=str(portfolio_id))
    return await get_portfolio(db, portfolio_id)


# ── Portfolio Positions ──

async def get_portfolio_positions(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    trade_date: date | None = None,
) -> dict | None:
    """Get positions for a portfolio, optionally at a specific date."""
    stmt = (
        select(PortfolioPosition, Asset)
        .join(Asset, PortfolioPosition.asset_id == Asset.id)
        .where(PortfolioPosition.portfolio_id == portfolio_id)
    )
    if trade_date:
        stmt = stmt.where(PortfolioPosition.trade_date == trade_date)
    else:
        # Get latest date
        latest_stmt = (
            select(PortfolioPosition.trade_date)
            .where(PortfolioPosition.portfolio_id == portfolio_id)
            .order_by(desc(PortfolioPosition.trade_date))
            .limit(1)
        )
        latest_result = await db.execute(latest_stmt)
        latest_date = latest_result.scalar_one_or_none()
        if latest_date:
            stmt = stmt.where(PortfolioPosition.trade_date == latest_date)
        else:
            return {"portfolio_id": portfolio_id, "trade_date": None, "positions": []}

    stmt = stmt.order_by(desc(PortfolioPosition.weight))
    result = await db.execute(stmt)
    rows = result.all()

    positions = []
    for pos, asset in rows:
        positions.append({
            "asset_id": asset.id,
            "asset_name": asset.asset_name,
            "symbol": asset.symbol,
            "industry": asset.industry,
            "trade_date": pos.trade_date.isoformat() if pos.trade_date else "",
            "quantity": float(pos.quantity) if pos.quantity is not None else None,
            "market_value": float(pos.market_value) if pos.market_value is not None else None,
            "weight": float(pos.weight) if pos.weight is not None else None,
            "cost_basis": float(pos.cost_basis) if pos.cost_basis is not None else None,
        })

    trade_date_str = rows[0][0].trade_date.isoformat() if rows else None
    return {"portfolio_id": portfolio_id, "trade_date": trade_date_str, "positions": positions}


# ── Risk Metrics ──

async def get_risk_metrics(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Get risk metrics history for a portfolio."""
    stmt = select(RiskMetric).where(RiskMetric.portfolio_id == portfolio_id)
    if start_date:
        stmt = stmt.where(RiskMetric.metric_date >= start_date)
    if end_date:
        stmt = stmt.where(RiskMetric.metric_date <= end_date)
    stmt = stmt.order_by(desc(RiskMetric.metric_date))
    result = await db.execute(stmt)
    metrics = result.scalars().all()

    items = []
    for m in metrics:
        items.append({
            "portfolio_id": m.portfolio_id,
            "metric_date": m.metric_date.isoformat() if m.metric_date else "",
            "volatility": float(m.volatility) if m.volatility is not None else None,
            "max_drawdown": float(m.max_drawdown) if m.max_drawdown is not None else None,
            "var_95": float(m.var_95) if m.var_95 is not None else None,
            "cvar_95": float(m.cvar_95) if m.cvar_95 is not None else None,
            "beta": float(m.beta) if m.beta is not None else None,
            "sharpe": float(m.sharpe) if m.sharpe is not None else None,
            "concentration": float(m.concentration) if m.concentration is not None else None,
            "leverage": float(m.leverage) if m.leverage is not None else None,
        })

    return {"portfolio_id": portfolio_id, "metrics": items}


async def compute_and_save_risk_metrics(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    metric_date: date,
) -> dict | None:
    """Compute risk metrics for a portfolio on a given date and persist them.

    This is the orchestration method that:
    1. Loads portfolio positions for the date
    2. Loads market returns for the assets
    3. Calls quant/risk.py for computation
    4. Persists results to risk_metrics table
    5. Evaluates alert thresholds and creates alerts
    """
    # 1. Load positions
    pos_stmt = (
        select(PortfolioPosition)
        .where(and_(
            PortfolioPosition.portfolio_id == portfolio_id,
            PortfolioPosition.trade_date == metric_date,
        ))
    )
    pos_result = await db.execute(pos_stmt)
    positions = pos_result.scalars().all()
    if not positions:
        return None

    # 2. Load returns for assets in the portfolio
    asset_ids = [p.asset_id for p in positions]
    weights = pd.Series(
        {str(p.asset_id): float(p.weight) for p in positions if p.weight is not None}
    )

    # Get recent daily returns (252 trading days) for each asset
    returns_data = {}
    for asset_id in asset_ids:
        price_stmt = (
            select(MarketPrice.trade_date, MarketPrice.adj_close)
            .where(and_(
                MarketPrice.asset_id == asset_id,
                MarketPrice.trade_date <= metric_date,
            ))
            .order_by(desc(MarketPrice.trade_date))
            .limit(260)  # a bit more than 252 for return calc
        )
        price_result = await db.execute(price_stmt)
        prices = price_result.all()
        if len(prices) >= 2:
            price_series = pd.Series(
                {p.trade_date: float(p.adj_close) for p in reversed(prices)}
            )
            returns_data[str(asset_id)] = price_series.pct_change().dropna()

    if not returns_data:
        return None

    returns_df = pd.DataFrame(returns_data)

    # Portfolio returns = weighted sum
    aligned_weights = weights.reindex(returns_df.columns).fillna(0)
    portfolio_returns = returns_df.multiply(aligned_weights, axis=1).sum(axis=1)

    # 3. Compute metrics via quant engine
    metrics = compute_portfolio_risk_metrics(
        portfolio_returns=portfolio_returns,
        position_weights=aligned_weights,
    )

    # 4. Persist
    risk_metric = RiskMetric(
        portfolio_id=portfolio_id,
        metric_date=metric_date,
        volatility=metrics.get("volatility"),
        max_drawdown=metrics.get("max_drawdown"),
        var_95=metrics.get("var_95"),
        cvar_95=metrics.get("cvar_95"),
        beta=metrics.get("beta"),
        sharpe=metrics.get("sharpe"),
        concentration=metrics.get("concentration"),
        leverage=metrics.get("leverage"),
    )
    db.add(risk_metric)

    # 5. Evaluate alerts
    alerts_data = evaluate_risk_alerts(metrics, position_weights=aligned_weights)
    for alert_data in alerts_data:
        alert = RiskAlert(
            portfolio_id=portfolio_id,
            alert_type=alert_data["alert_type"],
            severity=alert_data["severity"],
            title=alert_data["title"],
            message=alert_data.get("message"),
            metric_value=alert_data.get("metric_value"),
            threshold=alert_data.get("threshold"),
        )
        db.add(alert)

    await db.commit()
    return metrics


# ── Stress Test ──

async def run_portfolio_stress_test(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    scenario_type: str | None = None,
    custom_shocks: dict[str, float] | None = None,
) -> dict:
    """Run stress test on portfolio positions."""
    # Get latest positions
    positions_data = await get_portfolio_positions(db, portfolio_id)
    if not positions_data or not positions_data.get("positions"):
        return {"scenario": "none", "portfolio_impact": 0.0, "description": "无持仓数据"}

    weights = pd.Series({
        str(p["asset_id"]): p["weight"]
        for p in positions_data["positions"]
        if p.get("weight") is not None
    })

    result = run_stress_test(
        portfolio_weights=weights,
        asset_returns_df=pd.DataFrame(),  # not needed for predefined/custom shocks
        scenario_name=scenario_type,
        custom_shocks=custom_shocks,
    )

    await log_audit(
        db, user_id=None, action="run_stress_test",
        resource_type="portfolio", resource_id=str(portfolio_id),
        details=f"scenario={result.get('scenario')}, impact={result.get('portfolio_impact')}",
    )

    return result


# ── Risk Alerts ──

async def list_risk_alerts(
    db: AsyncSession,
    portfolio_id: uuid.UUID | None = None,
    severity: str | None = None,
    status: str | None = None,
) -> dict:
    """List risk alerts with optional filters."""
    stmt = select(RiskAlert, Portfolio, User).outerjoin(
        Portfolio, RiskAlert.portfolio_id == Portfolio.id
    ).outerjoin(
        User, RiskAlert.resolved_by == User.id
    )

    if portfolio_id:
        stmt = stmt.where(RiskAlert.portfolio_id == portfolio_id)
    if severity:
        stmt = stmt.where(RiskAlert.severity == severity)
    if status:
        stmt = stmt.where(RiskAlert.status == status)

    stmt = stmt.order_by(desc(RiskAlert.created_at))
    result = await db.execute(stmt)
    rows = result.all()

    alerts = []
    for alert, portfolio, resolver in rows:
        alerts.append({
            "alert_id": alert.id,
            "portfolio_id": alert.portfolio_id,
            "portfolio_name": portfolio.portfolio_name if portfolio else None,
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "title": alert.title,
            "message": alert.message,
            "metric_value": float(alert.metric_value) if alert.metric_value is not None else None,
            "threshold": float(alert.threshold) if alert.threshold is not None else None,
            "status": alert.status,
            "resolved_by_name": resolver.username if resolver else None,
            "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
            "created_at": alert.created_at.isoformat() if alert.created_at else "",
        })

    return {"alerts": alerts, "total": len(alerts)}


async def resolve_risk_alert(
    db: AsyncSession,
    alert_id: uuid.UUID,
    user_id: uuid.UUID,
    resolution: str | None = None,
    status: str = "resolved",
) -> dict | None:
    """Resolve a risk alert."""
    stmt = select(RiskAlert).where(RiskAlert.id == alert_id)
    result = await db.execute(stmt)
    alert = result.scalar_one_or_none()
    if not alert:
        return None

    alert.status = status
    alert.resolved_by = user_id
    alert.resolved_at = datetime.utcnow()
    await db.commit()

    await log_audit(
        db, user_id=user_id, action="resolve_risk_alert",
        resource_type="risk_alert", resource_id=str(alert_id),
        risk_level="high",
        details=resolution or "已处理",
    )

    return {"alert_id": alert.id, "status": alert.status}


# ── Correlation Matrix ──

async def get_correlation_matrix(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    trade_date: date | None = None,
) -> dict:
    """Get correlation matrix for portfolio assets."""
    positions_data = await get_portfolio_positions(db, portfolio_id, trade_date)
    if not positions_data or not positions_data.get("positions"):
        return {"portfolio_id": portfolio_id, "asset_ids": [], "matrix": []}

    asset_ids = [str(p["asset_id"]) for p in positions_data["positions"]]
    actual_date = positions_data.get("trade_date")

    # Load returns for correlation
    returns_data = {}
    for asset_id in asset_ids:
        price_stmt = (
            select(MarketPrice.trade_date, MarketPrice.adj_close)
            .where(MarketPrice.asset_id == uuid.UUID(asset_id))
            .order_by(desc(MarketPrice.trade_date))
            .limit(60)
        )
        price_result = await db.execute(price_stmt)
        prices = price_result.all()
        if len(prices) >= 2:
            price_series = pd.Series(
                {p.trade_date: float(p.adj_close) for p in reversed(prices)}
            )
            returns_data[asset_id] = price_series.pct_change().dropna()

    if len(returns_data) < 2:
        return {"portfolio_id": portfolio_id, "trade_date": actual_date, "asset_ids": asset_ids, "matrix": []}

    returns_df = pd.DataFrame(returns_data)
    corr = correlation_matrix(returns_df)

    asset_ids_ordered = [str(c) for c in corr.columns]
    matrix = []
    for _, row in corr.iterrows():
        matrix.append([float(v) if not pd.isna(v) else None for v in row])

    return {
        "portfolio_id": portfolio_id,
        "trade_date": actual_date,
        "asset_ids": asset_ids_ordered,
        "matrix": matrix,
    }
