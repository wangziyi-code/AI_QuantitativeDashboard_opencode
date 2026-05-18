"""Seed script: import sample asset data (stocks + 2 years of prices + financials).

Run with: python -m scripts.import_assets
"""

import asyncio
import csv
import io
import uuid
import random
from datetime import date, timedelta, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_factory
from app.db.models.asset import Asset, MarketPrice, FinancialStatement


# ── Sample stocks ──
SAMPLE_STOCKS = [
    ("600519.SH", "贵州茅台", "stock", "CN", "CNY", "白酒", "消费", date(2001, 8, 27)),
    ("000858.SZ", "五粮液", "stock", "CN", "CNY", "白酒", "消费", date(1998, 4, 21)),
    ("601318.SH", "中国平安", "stock", "CN", "CNY", "保险", "金融", date(2007, 3, 1)),
    ("600036.SH", "招商银行", "stock", "CN", "CNY", "银行", "金融", date(2002, 4, 9)),
    ("000333.SZ", "美的集团", "stock", "CN", "CNY", "家电", "制造", date(2013, 9, 18)),
    ("002415.SZ", "海康威视", "stock", "CN", "CNY", "安防", "科技", date(2010, 5, 28)),
    ("300750.SZ", "宁德时代", "stock", "CN", "CNY", "新能源", "制造", date(2018, 6, 11)),
    ("601012.SH", "隆基绿能", "stock", "CN", "CNY", "光伏", "能源", date(2012, 4, 11)),
    ("AAPL.US", "Apple Inc.", "stock", "US", "USD", "Technology", "Technology", date(1980, 12, 12)),
    ("MSFT.US", "Microsoft Corp.", "stock", "US", "USD", "Technology", "Technology", date(1986, 3, 13)),
    ("GOOGL.US", "Alphabet Inc.", "stock", "US", "USD", "Technology", "Technology", date(2004, 8, 19)),
    ("AMZN.US", "Amazon.com Inc.", "stock", "US", "USD", "Consumer", "Consumer", date(1997, 5, 15)),
    ("510300.SH", "沪深300ETF", "ETF", "CN", "CNY", "指数", "指数", date(2012, 5, 28)),
    ("510500.SH", "中证500ETF", "ETF", "CN", "CNY", "指数", "指数", date(2013, 5, 28)),
    ("SPY.US", "SPDR S&P 500 ETF", "ETF", "US", "USD", "Index", "Index", date(1993, 1, 22)),
]


def _generate_prices(base_price: float, days: int, end_date: date, volatility: float = 0.02) -> list[dict]:
    """Generate synthetic daily OHLCV data for `days` trading days."""
    prices = []
    price = base_price
    current = end_date
    trading_days = []

    # Build list of trading days (skip weekends)
    d = end_date
    while len(trading_days) < days:
        if d.weekday() < 5:  # Mon-Fri
            trading_days.append(d)
        d -= timedelta(days=1)
    trading_days.reverse()

    for td in trading_days:
        daily_return = random.gauss(0.0003, volatility)
        price *= (1 + daily_return)
        high = price * (1 + random.uniform(0, 0.015))
        low = price * (1 - random.uniform(0, 0.015))
        open_p = price * (1 + random.uniform(-0.005, 0.005))
        volume = random.randint(500_000, 50_000_000)

        prices.append({
            "trade_date": td,
            "open": round(open_p, 4),
            "high": round(high, 4),
            "low": round(low, 4),
            "close": round(price, 4),
            "adj_close": round(price, 4),  # Simplified: adj_close = close
            "volume": volume,
            "amount": round(price * volume, 2),
        })

    return prices


def _generate_financials(asset_id: uuid.UUID, base_revenue: float) -> list[dict]:
    """Generate 8 quarters of financial data."""
    records = []
    end_year = 2025
    end_q = 1
    for i in range(8):
        q = end_q - i
        y = end_year
        while q <= 0:
            q += 4
            y -= 1
        report_date = date(y, q * 3, 30)  # End of quarter
        growth = 1 + random.uniform(-0.05, 0.15)
        base_revenue *= growth
        revenue = round(base_revenue, 2)
        net_margin = random.uniform(0.08, 0.35)
        net_income = round(revenue * net_margin, 2)

        records.append({
            "asset_id": asset_id,
            "report_date": report_date,
            "announcement_date": report_date + timedelta(days=random.randint(20, 45)),
            "fiscal_year": y,
            "fiscal_quarter": q,
            "revenue": revenue,
            "net_income": net_income,
            "total_assets": round(revenue * random.uniform(2, 5), 2),
            "total_liabilities": round(revenue * random.uniform(1, 3), 2),
            "total_equity": round(revenue * random.uniform(1, 2), 2),
            "operating_cash_flow": round(net_income * random.uniform(0.8, 1.3), 2),
            "free_cash_flow": round(net_income * random.uniform(0.5, 1.0), 2),
            "gross_margin": round(random.uniform(0.2, 0.6), 4),
            "roe": round(random.uniform(0.05, 0.25), 4),
            "source": "sample",
        })

    return records


async def import_assets():
    async with async_session_factory() as db:
        asset_count = 0
        price_count = 0
        fin_count = 0

        for symbol, name, atype, market, currency, industry, sector, listing in SAMPLE_STOCKS:
            # Check if already exists
            result = await db.execute(select(Asset).where(Asset.symbol == symbol))
            existing = result.scalar_one_or_none()
            if existing:
                print(f"  Skip (exists): {symbol}")
                continue

            asset = Asset(
                symbol=symbol,
                name=name,
                asset_type=atype,
                market=market,
                currency=currency,
                industry=industry,
                sector=sector,
                listing_date=listing,
                status="active",
            )
            db.add(asset)
            await db.flush()
            asset_count += 1

            # Generate 2 years of prices
            base = random.uniform(50, 1800) if "US" in symbol else random.uniform(15, 2000)
            vol = 0.025 if "ETF" not in atype else 0.015
            prices = _generate_prices(base, 500, date(2025, 5, 16), vol)
            for p in prices:
                db.add(MarketPrice(asset_id=asset.id, source="sample", **p))
            price_count += len(prices)

            # Generate financials (stocks only, not ETFs)
            if atype == "stock":
                base_rev = random.uniform(1e9, 5e10) if "US" in symbol else random.uniform(1e8, 5e10)
                fins = _generate_financials(asset.id, base_rev)
                for f in fins:
                    db.add(FinancialStatement(**f))
                fin_count += len(fins)

            print(f"  Created: {symbol} ({name}) — {len(prices)} prices")

        await db.commit()

    print(f"\nImport complete!")
    print(f"  Assets: {asset_count}")
    print(f"  Price records: {price_count}")
    print(f"  Financial records: {fin_count}")


if __name__ == "__main__":
    asyncio.run(import_assets())
