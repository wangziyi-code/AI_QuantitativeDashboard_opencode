"""Assets API endpoints: list, detail, prices, financials."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.schemas.common import ResponseBase, PaginatedResponse
from app.schemas.asset import AssetListItem, AssetDetail, PricePoint, FinancialSummary, PriceQueryParams
from app.services.asset_service import (
    search_assets,
    get_asset_detail,
    get_asset_prices,
    get_asset_financials,
)
from app.services.audit_service import log_audit, get_risk_level

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=ResponseBase)
async def list_assets(
    current_user: CurrentUser,
    db: DbSession,
    keyword: str | None = Query(None),
    market: str | None = Query(None),
    asset_type: str | None = Query(None),
    industry: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Search and list assets with filters."""
    items, total = await search_assets(
        db,
        keyword=keyword,
        market=market,
        asset_type=asset_type,
        industry=industry,
        page=page,
        page_size=page_size,
    )

    # Audit: asset query
    role_code = current_user.roles[0].role_code if current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id,
        role_code=role_code,
        action_type="query_assets",
        object_type="asset",
        risk_level=get_risk_level("query_assets"),
    )

    return ResponseBase(
        success=True,
        data=PaginatedResponse(items=[i.model_dump() for i in items], total=total, page=page, page_size=page_size).model_dump(),
    )


@router.get("/{asset_id}", response_model=ResponseBase)
async def get_asset(asset_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    """Get asset detail by ID."""
    detail = await get_asset_detail(db, asset_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return ResponseBase(success=True, data=detail.model_dump())


@router.get("/{asset_id}/prices", response_model=ResponseBase)
async def get_prices(
    asset_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
    start_date: str | None = Query(None, description="YYYY-MM-DD"),
    end_date: str | None = Query(None, description="YYYY-MM-DD"),
    frequency: str = Query("daily", pattern="^(daily|weekly|monthly)$"),
):
    """Get market prices for an asset."""
    from datetime import datetime as dt

    sd = dt.strptime(start_date, "%Y-%m-%d").date() if start_date else None
    ed = dt.strptime(end_date, "%Y-%m-%d").date() if end_date else None

    prices = await get_asset_prices(db, asset_id, start_date=sd, end_date=ed)
    return ResponseBase(success=True, data=[p.model_dump() for p in prices])


@router.get("/{asset_id}/financials", response_model=ResponseBase)
async def get_financials(asset_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    """Get financial statements for an asset."""
    financials = await get_asset_financials(db, asset_id)
    return ResponseBase(success=True, data=[f.model_dump() for f in financials])
