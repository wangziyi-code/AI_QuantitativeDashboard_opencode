"""Factors API endpoints."""

import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, Query, status

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.schemas.common import ResponseBase
from app.schemas.factor import FactorCalcRequest
from app.services.audit_service import get_risk_level, log_audit
from app.services.factor_service import (
    get_asset_factor_scores,
    get_factor_analysis,
    get_factor_definitions,
    get_factor_detail,
    trigger_factor_calculation,
)

router = APIRouter(tags=["factors"])


@router.get("/factors", response_model=ResponseBase)
async def list_factors(
    current_user: CurrentUser,
    db: DbSession,
    factor_type: str | None = Query(None),
    active_only: bool = Query(True),
):
    items = await get_factor_definitions(db, factor_type=factor_type, active_only=active_only)
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="query_factors",
        object_type="factor",
        risk_level=get_risk_level("query_factors"),
    )
    return ResponseBase(success=True, data=[item.model_dump() for item in items])


@router.get("/factors/{factor_id}", response_model=ResponseBase)
async def factor_detail(factor_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    detail = await get_factor_detail(db, factor_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factor not found")
    return ResponseBase(success=True, data=detail.model_dump())


@router.post("/factors/calculate", response_model=ResponseBase)
@require_permission("factors", "write")
async def calculate_factors(
    request: FactorCalcRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    response = await trigger_factor_calculation(
        db,
        trade_date=request.trade_date,
        factor_codes=request.factor_codes,
        current_user=current_user,
    )
    return ResponseBase(success=True, data=response.model_dump())


@router.get("/factors/{factor_id}/analysis", response_model=ResponseBase)
async def factor_analysis(
    factor_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
    trade_date: date = Query(...),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    detail = await get_factor_detail(db, factor_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factor not found")

    analysis = await get_factor_analysis(
        db,
        trade_date=trade_date,
        factor_code=detail.factor_code,
        page=page,
        page_size=page_size,
    )
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="query_factor_analysis",
        object_type="factor",
        object_id=str(factor_id),
        request_payload={"trade_date": trade_date.isoformat()},
        risk_level=get_risk_level("query_factor_analysis"),
    )
    return ResponseBase(success=True, data=analysis.model_dump())


@router.get("/assets/{asset_id}/factor-scores", response_model=ResponseBase)
async def asset_factor_scores(
    asset_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
    trade_date: date | None = Query(None),
):
    try:
        scores = await get_asset_factor_scores(db, asset_id, trade_date=trade_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="query_asset_factor_scores",
        object_type="asset",
        object_id=str(asset_id),
        request_payload={"trade_date": trade_date.isoformat() if trade_date else None},
        risk_level=get_risk_level("query_asset_factor_scores"),
    )
    return ResponseBase(success=True, data=scores.model_dump())
