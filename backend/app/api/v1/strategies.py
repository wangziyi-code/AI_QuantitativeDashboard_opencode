"""Strategy and backtest API endpoints."""

import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, Query, status

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.schemas.common import ResponseBase
from app.schemas.strategy import (
    BacktestCreate,
    BacktestSubmitResponse,
    StrategyCreate,
    StrategyUpdate,
)
from app.services.audit_service import get_risk_level, log_audit
from app.services.strategy_service import (
    create_strategy,
    delete_strategy,
    get_backtest_nav,
    get_backtest_positions,
    get_backtest_result,
    get_backtest_status,
    get_strategy_detail,
    list_strategies,
    submit_backtest,
    update_strategy,
)

router = APIRouter(tags=["strategies", "backtests"])


# ── Strategy CRUD ──


@router.get("/strategies", response_model=ResponseBase)
async def get_strategies(
    current_user: CurrentUser,
    db: DbSession,
    status: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    result = await list_strategies(db, status=status, page=page, page_size=page_size)
    return ResponseBase(success=True, data=result.model_dump())


@router.post("/strategies", response_model=ResponseBase, status_code=status.HTTP_201_CREATED)
@require_permission("strategies", "write")
async def create_strategy_endpoint(
    data: StrategyCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    strategy = await create_strategy(db, data, owner_id=current_user.id)
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="create_strategy",
        object_type="strategy",
        object_id=str(strategy.strategy_id),
        risk_level=get_risk_level("create_strategy"),
    )
    return ResponseBase(success=True, data=strategy.model_dump())


@router.get("/strategies/{strategy_id}", response_model=ResponseBase)
async def get_strategy(
    strategy_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    detail = await get_strategy_detail(db, strategy_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")
    return ResponseBase(success=True, data=detail.model_dump())


@router.put("/strategies/{strategy_id}", response_model=ResponseBase)
@require_permission("strategies", "write")
async def update_strategy_endpoint(
    strategy_id: uuid.UUID,
    data: StrategyUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    strategy = await update_strategy(db, strategy_id, data)
    if strategy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="modify_strategy",
        object_type="strategy",
        object_id=str(strategy_id),
        risk_level=get_risk_level("modify_strategy"),
    )
    return ResponseBase(success=True, data=strategy.model_dump())


@router.delete("/strategies/{strategy_id}", response_model=ResponseBase)
@require_permission("strategies", "delete")
async def delete_strategy_endpoint(
    strategy_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    deleted = await delete_strategy(db, strategy_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="delete_strategy",
        object_type="strategy",
        object_id=str(strategy_id),
        risk_level=get_risk_level("delete_strategy"),
    )
    return ResponseBase(success=True, data={"deleted": True})


# ── Backtest ──


@router.post("/backtests", response_model=ResponseBase)
@require_permission("backtests", "write")
async def run_backtest_endpoint(
    data: BacktestCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    backtest = await submit_backtest(db, data, created_by=current_user.id)
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="run_backtest",
        object_type="strategy",
        object_id=str(data.strategy_id),
        risk_level=get_risk_level("run_backtest"),
    )
    return ResponseBase(
        success=True,
        data=BacktestSubmitResponse(backtest_id=backtest.id, status=backtest.status).model_dump(),
    )


@router.get("/backtests/{backtest_id}/status", response_model=ResponseBase)
async def get_backtest_status_endpoint(
    backtest_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    result = await get_backtest_status(db, backtest_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backtest not found")
    return ResponseBase(success=True, data=result.model_dump())


@router.get("/backtests/{backtest_id}", response_model=ResponseBase)
async def get_backtest_result_endpoint(
    backtest_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    result = await get_backtest_result(db, backtest_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backtest not found")
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="view_backtest_result",
        object_type="backtest",
        object_id=str(backtest_id),
        risk_level=get_risk_level("view_backtest_result"),
    )
    return ResponseBase(success=True, data=result.model_dump())


@router.get("/backtests/{backtest_id}/nav", response_model=ResponseBase)
async def get_backtest_nav_endpoint(
    backtest_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    nav_records = await get_backtest_nav(db, backtest_id)
    return ResponseBase(success=True, data=nav_records)


@router.get("/backtests/{backtest_id}/positions", response_model=ResponseBase)
async def get_backtest_positions_endpoint(
    backtest_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
    trade_date: date | None = Query(None),
):
    positions = await get_backtest_positions(db, backtest_id, trade_date=trade_date)
    return ResponseBase(success=True, data=positions)
