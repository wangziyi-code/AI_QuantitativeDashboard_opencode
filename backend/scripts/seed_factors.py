"""Seed built-in factor definitions.

Run with: python scripts/seed_factors.py
"""

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.models.factor import FactorDefinition

BUILTIN_FACTORS = [
    {"factor_code": "pe_percentile", "factor_name": "PE 分位", "factor_type": "valuation", "direction": -1, "description": "市盈率历史分位数，越低越有投资价值"},
    {"factor_code": "pb_percentile", "factor_name": "PB 分位", "factor_type": "valuation", "direction": -1, "description": "市净率历史分位数"},
    {"factor_code": "ps_percentile", "factor_name": "PS 分位", "factor_type": "valuation", "direction": -1, "description": "市销率历史分位数"},
    {"factor_code": "roe_ttm", "factor_name": "ROE TTM", "factor_type": "quality", "direction": 1, "description": "滚动12个月净资产收益率"},
    {"factor_code": "gross_margin", "factor_name": "毛利率", "factor_type": "quality", "direction": 1, "description": "毛利润占营业收入比例"},
    {"factor_code": "revenue_growth_yoy", "factor_name": "营收同比增速", "factor_type": "growth", "direction": 1, "description": "营业收入同比增长率"},
    {"factor_code": "net_income_growth_yoy", "factor_name": "净利润同比增速", "factor_type": "growth", "direction": 1, "description": "净利润同比增长率"},
    {"factor_code": "momentum_20d", "factor_name": "20日动量", "factor_type": "momentum", "direction": 1, "description": "过去20个交易日累计收益率"},
    {"factor_code": "momentum_60d", "factor_name": "60日动量", "factor_type": "momentum", "direction": 1, "description": "过去60个交易日累计收益率"},
    {"factor_code": "volatility_60d", "factor_name": "60日波动率", "factor_type": "risk", "direction": -1, "description": "过去60个交易日年化波动率"},
    {"factor_code": "max_drawdown_120d", "factor_name": "120日最大回撤", "factor_type": "risk", "direction": -1, "description": "过去120个交易日最大回撤"},
    {"factor_code": "turnover_20d", "factor_name": "20日换手活跃度", "factor_type": "liquidity", "direction": 1, "description": "过去20个交易日平均换手率"},
]

engine = create_engine(settings.DATABASE_URL_SYNC, future=True)
SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def seed_factors() -> None:
    with SessionFactory() as db:
        for factor_data in BUILTIN_FACTORS:
            existing = db.execute(
                select(FactorDefinition).where(FactorDefinition.factor_code == factor_data["factor_code"])
            ).scalar_one_or_none()
            if existing is not None:
                print(f"Skip existing factor: {factor_data['factor_code']}")
                continue

            db.add(FactorDefinition(**factor_data))
            print(f"Created factor: {factor_data['factor_code']}")

        db.commit()


if __name__ == "__main__":
    seed_factors()
