"""Factor service layer."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.asset import Asset
from app.db.models.factor import FactorDefinition, FactorValue
from app.schemas.common import PaginatedResponse
from app.schemas.factor import (
    AssetFactorScores,
    FactorCalcResponse,
    FactorDefinitionDetail,
    FactorDefinitionItem,
    FactorValueItem,
)
from app.services.audit_service import get_risk_level, log_audit
from app.tasks.factor_tasks import calculate_factors_task


async def get_factor_definitions(
    db: AsyncSession,
    factor_type: str | None = None,
    active_only: bool = True,
) -> list[FactorDefinitionItem]:
    query = select(FactorDefinition)
    if factor_type:
        query = query.where(FactorDefinition.factor_type == factor_type)
    if active_only:
        query = query.where(FactorDefinition.is_active.is_(True))

    result = await db.execute(query.order_by(FactorDefinition.factor_type, FactorDefinition.factor_code))
    factors = result.scalars().all()
    return [
        FactorDefinitionItem(
            factor_id=factor.id,
            factor_code=factor.factor_code,
            factor_name=factor.factor_name,
            factor_type=factor.factor_type,
            direction=factor.direction,
            description=factor.description,
            is_active=factor.is_active,
        )
        for factor in factors
    ]


async def get_factor_detail(db: AsyncSession, factor_id: uuid.UUID) -> FactorDefinitionDetail | None:
    result = await db.execute(select(FactorDefinition).where(FactorDefinition.id == factor_id))
    factor = result.scalar_one_or_none()
    if factor is None:
        return None

    return FactorDefinitionDetail(
        factor_id=factor.id,
        factor_code=factor.factor_code,
        factor_name=factor.factor_name,
        factor_type=factor.factor_type,
        direction=factor.direction,
        description=factor.description,
        is_active=factor.is_active,
        weight=None,
    )


async def trigger_factor_calculation(
    db: AsyncSession,
    trade_date: date,
    factor_codes: list[str] | None = None,
    current_user=None,
) -> FactorCalcResponse:
    task = calculate_factors_task.delay(str(trade_date), factor_codes)
    role_code = current_user.roles[0].role_code if current_user and current_user.roles else None
    await log_audit(
        db,
        user_id=current_user.id if current_user else None,
        role_code=role_code,
        action_type="calculate_factors",
        object_type="factor",
        request_payload={"trade_date": str(trade_date), "factor_codes": factor_codes},
        risk_level=get_risk_level("calculate_factors"),
    )
    return FactorCalcResponse(task_id=task.id, status="queued", trade_date=trade_date)


async def get_asset_factor_scores(
    db: AsyncSession,
    asset_id: uuid.UUID,
    trade_date: date | None = None,
) -> AssetFactorScores:
    asset_result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = asset_result.scalar_one_or_none()
    if asset is None:
        raise ValueError("Asset not found")

    target_trade_date = trade_date
    if target_trade_date is None:
        latest_result = await db.execute(
            select(func.max(FactorValue.trade_date)).where(FactorValue.asset_id == asset_id)
        )
        target_trade_date = latest_result.scalar_one_or_none()

    if target_trade_date is None:
        return AssetFactorScores(asset_id=asset.id, asset_name=asset.name, total_score=None, factor_scores=[])

    result = await db.execute(
        select(FactorValue, FactorDefinition)
        .join(FactorDefinition, FactorDefinition.id == FactorValue.factor_id)
        .where(FactorValue.asset_id == asset_id, FactorValue.trade_date == target_trade_date)
        .order_by(FactorDefinition.factor_type, FactorDefinition.factor_code)
    )
    rows = result.all()

    factor_scores = [
        FactorValueItem(
            factor_code=factor_definition.factor_code,
            factor_name=factor_definition.factor_name,
            raw_value=float(factor_value.raw_value) if factor_value.raw_value is not None else None,
            standardized_value=(
                float(factor_value.standardized_value) if factor_value.standardized_value is not None else None
            ),
            percentile=float(factor_value.percentile) if factor_value.percentile is not None else None,
        )
        for factor_value, factor_definition in rows
    ]

    percentile_values = [item.percentile for item in factor_scores if item.percentile is not None]
    total_score = sum(percentile_values) / len(percentile_values) if percentile_values else None
    return AssetFactorScores(
        asset_id=asset.id,
        asset_name=asset.name,
        total_score=total_score,
        factor_scores=factor_scores,
    )


async def get_factor_analysis(
    db: AsyncSession,
    trade_date: date,
    factor_code: str,
    page: int,
    page_size: int,
) -> PaginatedResponse:
    factor_result = await db.execute(
        select(FactorDefinition).where(FactorDefinition.factor_code == factor_code)
    )
    factor_definition = factor_result.scalar_one_or_none()
    if factor_definition is None:
        raise ValueError("Factor not found")

    base_query = (
        select(FactorValue, Asset)
        .join(Asset, Asset.id == FactorValue.asset_id)
        .where(FactorValue.factor_id == factor_definition.id, FactorValue.trade_date == trade_date)
    )
    total_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = total_result.scalar() or 0

    result = await db.execute(
        base_query.order_by(FactorValue.percentile.desc().nullslast(), Asset.symbol)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = result.all()
    items = [
        {
            "asset_id": asset.id,
            "symbol": asset.symbol,
            "asset_name": asset.name,
            "factor_code": factor_definition.factor_code,
            "factor_name": factor_definition.factor_name,
            "raw_value": float(factor_value.raw_value) if factor_value.raw_value is not None else None,
            "standardized_value": (
                float(factor_value.standardized_value) if factor_value.standardized_value is not None else None
            ),
            "percentile": float(factor_value.percentile) if factor_value.percentile is not None else None,
            "trade_date": trade_date.isoformat(),
        }
        for factor_value, asset in rows
    ]

    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)
