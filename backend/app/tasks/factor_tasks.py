"""Celery tasks for factor calculation."""

from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
from sqlalchemy import select
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.models.asset import Asset, FinancialStatement, MarketPrice
from app.db.models.factor import FactorDefinition, FactorValue
from app.quant.factors import FACTOR_REGISTRY, standardize_factor
from app.tasks.celery_app import celery_app

sync_engine = create_engine(settings.DATABASE_URL_SYNC, future=True)
SyncSessionFactory = sessionmaker(bind=sync_engine, autoflush=False, autocommit=False)


def _to_float(value: object) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)


@celery_app.task(bind=True, name="calculate_factors")
def calculate_factors_task(self, trade_date: str, factor_codes: list[str] | None = None):
    """Batch calculate factor values for a given trade_date."""
    target_date = datetime.strptime(trade_date, "%Y-%m-%d").date()
    price_start_date = target_date - timedelta(days=400)

    with SyncSessionFactory() as db:
        active_asset_rows = db.execute(select(Asset.id).where(Asset.status == "active")).all()
        asset_ids = [row[0] for row in active_asset_rows]
        if not asset_ids:
            return {
                "status": "completed",
                "date": trade_date,
                "assets_processed": 0,
                "factors_calculated": 0,
            }

        factor_query = select(FactorDefinition).where(FactorDefinition.is_active.is_(True))
        if factor_codes:
            factor_query = factor_query.where(FactorDefinition.factor_code.in_(factor_codes))

        factor_definitions = list(db.execute(factor_query.order_by(FactorDefinition.factor_code)).scalars().all())
        factor_definitions = [fd for fd in factor_definitions if fd.factor_code in FACTOR_REGISTRY]
        if not factor_definitions:
            return {
                "status": "completed",
                "date": trade_date,
                "assets_processed": len(asset_ids),
                "factors_calculated": 0,
            }

        price_rows = db.execute(
            select(
                MarketPrice.asset_id,
                MarketPrice.trade_date,
                MarketPrice.adj_close,
                MarketPrice.volume,
            ).where(
                MarketPrice.asset_id.in_(asset_ids),
                MarketPrice.trade_date >= price_start_date,
                MarketPrice.trade_date <= target_date,
            )
        ).mappings().all()

        financial_rows = db.execute(
            select(
                FinancialStatement.asset_id,
                FinancialStatement.report_date,
                FinancialStatement.announcement_date,
                FinancialStatement.revenue,
                FinancialStatement.net_income,
                FinancialStatement.total_assets,
                FinancialStatement.total_liabilities,
                FinancialStatement.total_equity,
                FinancialStatement.gross_margin,
                FinancialStatement.roe,
            ).where(
                FinancialStatement.asset_id.in_(asset_ids),
                FinancialStatement.report_date <= target_date,
            )
        ).mappings().all()

        prices_df = pd.DataFrame(price_rows)
        financials_df = pd.DataFrame(financial_rows)

        if not prices_df.empty and "trade_date" in prices_df.columns:
            prices_df["trade_date"] = pd.to_datetime(prices_df["trade_date"])
        if not financials_df.empty:
            financials_df["report_date"] = pd.to_datetime(financials_df["report_date"])
            if "announcement_date" in financials_df.columns:
                financials_df["announcement_date"] = pd.to_datetime(
                    financials_df["announcement_date"], errors="coerce"
                )

        for factor_definition in factor_definitions:
            calc_func = FACTOR_REGISTRY[factor_definition.factor_code]
            raw_values = calc_func(prices_df, financials_df)
            standardized_values, percentile_values = standardize_factor(
                raw_values,
                direction=factor_definition.direction,
            )

            rows_to_upsert: list[dict[str, object]] = []
            for asset_id, raw_value in raw_values.items():
                standardized_value = standardized_values.get(asset_id)
                percentile = percentile_values.get(asset_id)
                if _to_float(raw_value) is None and _to_float(standardized_value) is None:
                    continue

                rows_to_upsert.append(
                    {
                        "factor_id": factor_definition.id,
                        "asset_id": asset_id,
                        "trade_date": target_date,
                        "raw_value": _to_float(raw_value),
                        "standardized_value": _to_float(standardized_value),
                        "percentile": _to_float(percentile),
                    }
                )

            if not rows_to_upsert:
                continue

            insert_stmt = pg_insert(FactorValue).values(rows_to_upsert)
            upsert_stmt = insert_stmt.on_conflict_do_update(
                index_elements=["factor_id", "asset_id", "trade_date"],
                set_={
                    "raw_value": insert_stmt.excluded.raw_value,
                    "standardized_value": insert_stmt.excluded.standardized_value,
                    "percentile": insert_stmt.excluded.percentile,
                },
            )
            db.execute(upsert_stmt)

        db.commit()

    return {
        "status": "completed",
        "date": trade_date,
        "assets_processed": len(asset_ids),
        "factors_calculated": len(factor_definitions),
    }
