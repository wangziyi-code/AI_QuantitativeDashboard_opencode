"""Factor-related Pydantic schemas."""

import uuid
from datetime import date

from pydantic import BaseModel


class FactorDefinitionItem(BaseModel):
    factor_id: uuid.UUID
    factor_code: str
    factor_name: str
    factor_type: str
    direction: int
    description: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}


class FactorDefinitionDetail(FactorDefinitionItem):
    weight: float | None = None


class FactorValueItem(BaseModel):
    factor_code: str
    factor_name: str
    raw_value: float | None = None
    standardized_value: float | None = None
    percentile: float | None = None

    model_config = {"from_attributes": True}


class AssetFactorScores(BaseModel):
    asset_id: uuid.UUID
    asset_name: str
    total_score: float | None = None
    factor_scores: list[FactorValueItem]


class FactorCalcRequest(BaseModel):
    trade_date: date
    factor_codes: list[str] | None = None


class FactorCalcResponse(BaseModel):
    task_id: str
    status: str
    trade_date: date
