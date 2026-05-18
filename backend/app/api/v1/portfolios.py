"""Portfolio and risk API endpoints."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.schemas.portfolio import (
    PortfolioCreate,
    PortfolioUpdate,
    PortfolioItem,
    PortfolioDetail,
    PositionListResponse,
    RiskMetricsHistoryResponse,
    StressTestRequest,
    StressTestResponse,
    RiskAlertListResponse,
    RiskAlertResolveRequest,
    CorrelationMatrixResponse,
)
from app.services import risk_service

router = APIRouter(prefix="/portfolios", tags=["portfolios"])
risk_alert_router = APIRouter(prefix="/risk-alerts", tags=["risk-alerts"])


# ── Portfolio CRUD ──

@router.get("", response_model=list[PortfolioItem])
async def list_portfolios(
    db: DbSession,
    current_user: CurrentUser,
    owner_id: uuid.UUID | None = None,
):
    """List all portfolios."""
    items = await risk_service.list_portfolios(db, owner_id)
    return items


@router.post("", response_model=PortfolioDetail)
@require_permission("portfolios:create")
async def create_portfolio(
    data: PortfolioCreate,
    db: DbSession,
    current_user: CurrentUser,
):
    """Create a new portfolio."""
    result = await risk_service.create_portfolio(db, data.model_dump(), current_user.id)
    return result


@router.get("/{portfolio_id}", response_model=PortfolioDetail)
async def get_portfolio(
    portfolio_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get portfolio detail."""
    result = await risk_service.get_portfolio(db, portfolio_id)
    if not result:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return result


@router.put("/{portfolio_id}", response_model=PortfolioDetail)
@require_permission("portfolios:update")
async def update_portfolio(
    portfolio_id: uuid.UUID,
    data: PortfolioUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    """Update portfolio."""
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    result = await risk_service.update_portfolio(db, portfolio_id, update_data, current_user.id)
    if not result:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return result


# ── Portfolio Positions ──

@router.get("/{portfolio_id}/positions", response_model=PositionListResponse)
async def get_portfolio_positions(
    portfolio_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    trade_date: date | None = None,
):
    """Get portfolio positions."""
    result = await risk_service.get_portfolio_positions(db, portfolio_id, trade_date)
    if not result:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return result


# ── Risk Metrics ──

@router.get("/{portfolio_id}/risk-metrics", response_model=RiskMetricsHistoryResponse)
async def get_risk_metrics(
    portfolio_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Get risk metrics history for a portfolio."""
    return await risk_service.get_risk_metrics(db, portfolio_id, start_date, end_date)


@router.post("/{portfolio_id}/compute-risk")
@require_permission("risk:compute")
async def compute_risk_metrics(
    portfolio_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    metric_date: date = Query(..., description="Date to compute metrics for"),
):
    """Compute and save risk metrics for a portfolio on a given date."""
    result = await risk_service.compute_and_save_risk_metrics(db, portfolio_id, metric_date)
    if not result:
        raise HTTPException(status_code=404, detail="No positions found for this date")
    return result


# ── Stress Test ──

@router.post("/{portfolio_id}/stress-test", response_model=StressTestResponse)
@require_permission("risk:stress_test")
async def run_stress_test(
    portfolio_id: uuid.UUID,
    data: StressTestRequest,
    db: DbSession,
    current_user: CurrentUser,
):
    """Run stress test on a portfolio."""
    return await risk_service.run_portfolio_stress_test(
        db, portfolio_id,
        scenario_type=data.scenario_type,
        custom_shocks=data.custom_shocks,
    )


# ── Correlation Matrix ──

@router.get("/{portfolio_id}/correlation", response_model=CorrelationMatrixResponse)
async def get_correlation_matrix(
    portfolio_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    trade_date: date | None = None,
):
    """Get correlation matrix for portfolio assets."""
    return await risk_service.get_correlation_matrix(db, portfolio_id, trade_date)


# ── Risk Alerts (separate router) ──

@risk_alert_router.get("", response_model=RiskAlertListResponse)
async def list_risk_alerts(
    db: DbSession,
    current_user: CurrentUser,
    portfolio_id: uuid.UUID | None = None,
    severity: str | None = None,
    status: str | None = None,
):
    """List risk alerts."""
    return await risk_service.list_risk_alerts(db, portfolio_id, severity, status)


@risk_alert_router.post("/{alert_id}/resolve")
@require_permission("risk:resolve_alert")
async def resolve_risk_alert(
    alert_id: uuid.UUID,
    data: RiskAlertResolveRequest,
    db: DbSession,
    current_user: CurrentUser,
):
    """Resolve a risk alert."""
    result = await risk_service.resolve_risk_alert(
        db, alert_id, current_user.id,
        resolution=data.resolution,
        status=data.status,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Alert not found")
    return result
