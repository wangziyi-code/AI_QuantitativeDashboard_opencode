"""Celery task for backtest execution."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.models.asset import Asset, MarketPrice
from app.db.models.factor import FactorDefinition, FactorValue
from app.db.models.strategy import BacktestNAV, BacktestPosition, BacktestResult
from app.quant.backtest import BacktestConfig, run_backtest
from app.quant.metrics import compute_all_metrics
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

sync_engine = create_engine(settings.DATABASE_URL_SYNC, future=True)
SyncSessionFactory = sessionmaker(bind=sync_engine, autoflush=False, autocommit=False)


@celery_app.task(bind=True, name="run_backtest")
def run_backtest_task(self, backtest_id: str, config_dict: dict):
    """Execute a backtest and write results to DB."""
    bt_uuid = uuid.UUID(backtest_id)

    with SyncSessionFactory() as db:
        # ── Update status to running ──
        bt = db.execute(select(BacktestResult).where(BacktestResult.id == bt_uuid)).scalar_one_or_none()
        if bt is None:
            logger.error("Backtest %s not found", backtest_id)
            return {"status": "failed", "error": "backtest not found"}

        bt.status = "running"
        db.commit()

        try:
            start_date = datetime.strptime(config_dict["start_date"], "%Y-%m-%d").date()
            end_date = datetime.strptime(config_dict["end_date"], "%Y-%m-%d").date()

            # ── Fetch prices ──
            active_assets = db.execute(select(Asset.id).where(Asset.status == "active")).scalars().all()
            price_rows = db.execute(
                select(
                    MarketPrice.asset_id,
                    MarketPrice.trade_date,
                    MarketPrice.open,
                    MarketPrice.high,
                    MarketPrice.low,
                    MarketPrice.close,
                    MarketPrice.adj_close,
                    MarketPrice.volume,
                ).where(
                    MarketPrice.asset_id.in_(active_assets),
                    MarketPrice.trade_date >= start_date,
                    MarketPrice.trade_date <= end_date,
                )
            ).mappings().all()

            prices_df = pd.DataFrame(price_rows)
            if prices_df.empty:
                bt.status = "failed"
                bt.error_message = "No price data available for the given period"
                db.commit()
                return {"status": "failed", "error": bt.error_message}

            prices_df["trade_date"] = pd.to_datetime(prices_df["trade_date"])

            # ── Fetch factor values ──
            factor_codes = list(config_dict.get("factor_weights", {}).keys())
            factor_definitions = db.execute(
                select(FactorDefinition).where(FactorDefinition.factor_code.in_(factor_codes))
            ).scalars().all()

            factor_id_map = {fd.factor_code: fd.id for fd in factor_definitions}
            factor_direction_map = {fd.factor_code: fd.direction for fd in factor_definitions}
            factor_ids = list(factor_id_map.values())

            if factor_ids:
                fv_rows = db.execute(
                    select(
                        FactorValue.asset_id,
                        FactorValue.trade_date,
                        FactorValue.factor_id,
                        FactorValue.standardized_value,
                    ).where(
                        FactorValue.factor_id.in_(factor_ids),
                        FactorValue.trade_date >= start_date,
                        FactorValue.trade_date <= end_date,
                    )
                ).mappings().all()

                fv_df = pd.DataFrame(fv_rows)
                if not fv_df.empty:
                    fv_df["trade_date"] = pd.to_datetime(fv_df["trade_date"])
                    # Map factor_id back to factor_code
                    id_to_code = {v: k for k, v in factor_id_map.items()}
                    fv_df["factor_code"] = fv_df["factor_id"].map(id_to_code)
                else:
                    fv_df = pd.DataFrame(columns=["asset_id", "trade_date", "factor_code", "standardized_value"])
            else:
                fv_df = pd.DataFrame(columns=["asset_id", "trade_date", "factor_code", "standardized_value"])

            # ── Build config ──
            bt_config = BacktestConfig(
                start_date=start_date,
                end_date=end_date,
                initial_capital=float(config_dict["initial_capital"]),
                transaction_cost=float(config_dict.get("transaction_cost", 0.001)),
                slippage=float(config_dict.get("slippage", 0.0005)),
                top_n=int(config_dict.get("top_n", 30)),
                rebalance_frequency=config_dict.get("rebalance_frequency", "monthly"),
                factor_weights=config_dict.get("factor_weights", {}),
                factor_directions=factor_direction_map,
                benchmark_symbol=config_dict.get("benchmark"),
            )

            # ── Run backtest ──
            result = run_backtest(
                prices_df=prices_df,
                factor_values_df=fv_df,
                benchmark_prices_df=None,  # TODO: fetch benchmark prices
                config=bt_config,
            )

            # ── Compute metrics ──
            if result.nav_history.empty:
                bt.status = "failed"
                bt.error_message = "Backtest produced no results"
                db.commit()
                return {"status": "failed", "error": bt.error_message}

            nav_series = result.nav_history.set_index("trade_date")["nav"]
            daily_returns = result.nav_history["daily_return"].fillna(0)

            # Build position weights DF for turnover calculation
            pos_df = result.position_history
            if not pos_df.empty:
                weights_pivot = pos_df.pivot_table(
                    index="trade_date", columns="asset_id", values="weight", aggfunc="sum"
                ).fillna(0)
            else:
                weights_pivot = pd.DataFrame()

            metrics = compute_all_metrics(daily_returns, nav_series, weights_pivot)

            # ── Write metrics to backtest_results ──
            bt.annual_return = metrics["annual_return"]
            bt.cumulative_return = metrics["cumulative_return"]
            bt.max_drawdown = metrics["max_drawdown"]
            bt.volatility = metrics["volatility"]
            bt.sharpe = metrics["sharpe"]
            bt.sortino = metrics["sortino"]
            bt.win_rate = metrics["win_rate"]
            bt.turnover = metrics["turnover"]
            bt.var_95 = metrics["var_95"]
            bt.cvar_95 = metrics["cvar_95"]
            bt.status = "completed"

            # ── Write NAV records ──
            nav_records = []
            for _, row in result.nav_history.iterrows():
                nav_records.append({
                    "backtest_id": bt_uuid,
                    "trade_date": row["trade_date"].date() if hasattr(row["trade_date"], "date") else row["trade_date"],
                    "nav": float(row["nav"]) if pd.notna(row.get("nav")) else None,
                    "benchmark_nav": float(row["benchmark_nav"]) if pd.notna(row.get("benchmark_nav")) else None,
                    "daily_return": float(row["daily_return"]) if pd.notna(row.get("daily_return")) else None,
                    "benchmark_return": float(row["benchmark_return"]) if pd.notna(row.get("benchmark_return")) else None,
                    "drawdown": float(row["drawdown"]) if pd.notna(row.get("drawdown")) else None,
                })

            if nav_records:
                db.execute(pg_insert(BacktestNAV).values(nav_records).on_conflict_do_nothing())

            # ── Write position records (only on rebalance dates for efficiency) ──
            rebalance_dates_set = set(result.rebalance_dates)
            position_records = []
            for _, row in result.position_history.iterrows():
                td = row["trade_date"].date() if hasattr(row["trade_date"], "date") else row["trade_date"]
                if td in rebalance_dates_set:
                    position_records.append({
                        "backtest_id": bt_uuid,
                        "trade_date": td,
                        "asset_id": row["asset_id"],
                        "weight": float(row["weight"]) if pd.notna(row.get("weight")) else None,
                        "quantity": float(row["quantity"]) if pd.notna(row.get("quantity")) else None,
                        "market_value": float(row["market_value"]) if pd.notna(row.get("market_value")) else None,
                    })

            if position_records:
                db.execute(pg_insert(BacktestPosition).values(position_records))

            db.commit()

            return {
                "status": "completed",
                "backtest_id": backtest_id,
                "nav_records": len(nav_records),
                "position_records": len(position_records),
                "metrics": metrics,
            }

        except Exception as exc:
            logger.exception("Backtest %s failed", backtest_id)
            bt.status = "failed"
            bt.error_message = str(exc)[:2000]
            db.commit()
            return {"status": "failed", "error": str(exc)[:500]}
