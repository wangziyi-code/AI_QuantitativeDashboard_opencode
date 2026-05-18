"""Pure factor computation and standardization utilities."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

FactorCalcFunc = Callable[[pd.DataFrame, pd.DataFrame], pd.Series]

TRADING_DAYS_PER_YEAR = 252


def _safe_copy(frame: pd.DataFrame | None) -> pd.DataFrame:
    if frame is None:
        return pd.DataFrame()
    return frame.copy()


def _prepare_prices(prices_df: pd.DataFrame) -> pd.DataFrame:
    prices = _safe_copy(prices_df)
    if prices.empty:
        return prices

    prices["trade_date"] = pd.to_datetime(prices["trade_date"])
    for column in ("adj_close", "volume"):
        if column in prices.columns:
            prices[column] = pd.to_numeric(prices[column], errors="coerce")

    return prices.sort_values(["asset_id", "trade_date"])


def _prepare_financials(financials_df: pd.DataFrame) -> pd.DataFrame:
    financials = _safe_copy(financials_df)
    if financials.empty:
        return financials

    financials["report_date"] = pd.to_datetime(financials["report_date"])
    if "announcement_date" in financials.columns:
        financials["announcement_date"] = pd.to_datetime(financials["announcement_date"], errors="coerce")
    else:
        financials["announcement_date"] = pd.NaT

    financials["availability_date"] = financials["announcement_date"].fillna(
        financials["report_date"] + pd.Timedelta(days=45)
    )

    numeric_columns = {
        "revenue",
        "net_income",
        "total_assets",
        "total_liabilities",
        "total_equity",
        "gross_margin",
        "roe",
        "eps",
        "bvps",
        "sps",
        "shares_outstanding",
    }
    for column in numeric_columns.intersection(financials.columns):
        financials[column] = pd.to_numeric(financials[column], errors="coerce")

    return financials.sort_values(["asset_id", "availability_date", "report_date"])


def _target_trade_date(prices_df: pd.DataFrame) -> pd.Timestamp | None:
    if prices_df.empty or "trade_date" not in prices_df.columns:
        return None
    return pd.to_datetime(prices_df["trade_date"]).max()


def _latest_prices(prices_df: pd.DataFrame) -> pd.DataFrame:
    prices = _prepare_prices(prices_df)
    if prices.empty:
        return prices

    return prices.dropna(subset=["adj_close"]).groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")


def _available_financials(financials_df: pd.DataFrame, trade_date: pd.Timestamp | None) -> pd.DataFrame:
    financials = _prepare_financials(financials_df)
    if financials.empty or trade_date is None:
        return financials.iloc[0:0]
    return financials[financials["availability_date"] <= trade_date].copy()


def _latest_financials(financials_df: pd.DataFrame, trade_date: pd.Timestamp | None) -> pd.DataFrame:
    available = _available_financials(financials_df, trade_date)
    if available.empty:
        return available
    return available.groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")


def _ttm_sum(financials_df: pd.DataFrame, column: str, trade_date: pd.Timestamp | None) -> pd.Series:
    available = _available_financials(financials_df, trade_date)
    if available.empty or column not in available.columns:
        return pd.Series(dtype=float)

    trailing = available.groupby("asset_id", group_keys=False).tail(4)
    return trailing.groupby("asset_id")[column].sum(min_count=1)


def _average_last_two(financials_df: pd.DataFrame, column: str, trade_date: pd.Timestamp | None) -> pd.Series:
    available = _available_financials(financials_df, trade_date)
    if available.empty or column not in available.columns:
        return pd.Series(dtype=float)

    trailing = available.groupby("asset_id", group_keys=False).tail(2)
    return trailing.groupby("asset_id")[column].mean()


def _per_share_metric(latest_financials: pd.DataFrame, numerator: pd.Series, fallback_column: str) -> pd.Series:
    if latest_financials.empty:
        return pd.Series(dtype=float)

    if fallback_column in latest_financials.columns:
        direct_values = latest_financials[fallback_column].replace(0, np.nan)
        if direct_values.notna().any():
            return direct_values

    if "shares_outstanding" in latest_financials.columns:
        shares = latest_financials["shares_outstanding"].replace(0, np.nan)
        per_share = numerator.reindex(latest_financials.index) / shares
        if per_share.notna().any():
            return per_share

    return numerator.reindex(latest_financials.index).replace(0, np.nan)


def _cross_sectional_percentile(values: pd.Series) -> pd.Series:
    if values.empty:
        return values
    numeric = pd.to_numeric(values, errors="coerce")
    return numeric.rank(pct=True, method="average") * 100


def calc_pe_percentile(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """PE 分位（越低越好）."""
    latest_prices = _latest_prices(prices_df)
    trade_date = _target_trade_date(prices_df)
    latest_financials = _latest_financials(financials_df, trade_date)
    earnings_ttm = _ttm_sum(financials_df, "net_income", trade_date)
    eps = _per_share_metric(latest_financials, earnings_ttm, "eps")
    pe = latest_prices["adj_close"].reindex(eps.index) / eps.replace(0, np.nan)
    pe = pe.replace([np.inf, -np.inf], np.nan)
    return _cross_sectional_percentile(pe)


def calc_pb_percentile(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """PB 分位（越低越好）."""
    latest_prices = _latest_prices(prices_df)
    trade_date = _target_trade_date(prices_df)
    latest_financials = _latest_financials(financials_df, trade_date)
    equity = latest_financials.get("total_equity", pd.Series(dtype=float))
    bvps = _per_share_metric(latest_financials, equity, "bvps")
    pb = latest_prices["adj_close"].reindex(bvps.index) / bvps.replace(0, np.nan)
    pb = pb.replace([np.inf, -np.inf], np.nan)
    return _cross_sectional_percentile(pb)


def calc_ps_percentile(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """PS 分位（越低越好）."""
    latest_prices = _latest_prices(prices_df)
    trade_date = _target_trade_date(prices_df)
    latest_financials = _latest_financials(financials_df, trade_date)
    sales_ttm = _ttm_sum(financials_df, "revenue", trade_date)
    sps = _per_share_metric(latest_financials, sales_ttm, "sps")
    ps = latest_prices["adj_close"].reindex(sps.index) / sps.replace(0, np.nan)
    ps = ps.replace([np.inf, -np.inf], np.nan)
    return _cross_sectional_percentile(ps)


def calc_roe_ttm(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """ROE TTM = 最近4期净利润合计 / 最近两期平均净资产."""
    trade_date = _target_trade_date(prices_df)
    net_income_ttm = _ttm_sum(financials_df, "net_income", trade_date)
    avg_equity = _average_last_two(financials_df, "total_equity", trade_date).replace(0, np.nan)
    roe_ttm = net_income_ttm / avg_equity
    return roe_ttm.replace([np.inf, -np.inf], np.nan)


def calc_gross_margin(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """毛利率."""
    trade_date = _target_trade_date(prices_df)
    latest_financials = _latest_financials(financials_df, trade_date)
    if latest_financials.empty:
        return pd.Series(dtype=float)
    if "gross_margin" in latest_financials.columns:
        return latest_financials["gross_margin"]
    return pd.Series(dtype=float)


def calc_revenue_growth_yoy(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """营收同比增速."""
    trade_date = _target_trade_date(prices_df)
    available = _available_financials(financials_df, trade_date)
    if available.empty or "revenue" not in available.columns:
        return pd.Series(dtype=float)

    available["revenue_prev_year"] = available.groupby("asset_id")["revenue"].shift(4)
    available["revenue_growth_yoy"] = (
        available["revenue"] / available["revenue_prev_year"].replace(0, np.nan) - 1
    )
    latest = available.groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")
    return latest["revenue_growth_yoy"].replace([np.inf, -np.inf], np.nan)


def calc_net_income_growth_yoy(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """净利润同比增速."""
    trade_date = _target_trade_date(prices_df)
    available = _available_financials(financials_df, trade_date)
    if available.empty or "net_income" not in available.columns:
        return pd.Series(dtype=float)

    available["net_income_prev_year"] = available.groupby("asset_id")["net_income"].shift(4)
    available["net_income_growth_yoy"] = (
        available["net_income"] / available["net_income_prev_year"].replace(0, np.nan) - 1
    )
    latest = available.groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")
    return latest["net_income_growth_yoy"].replace([np.inf, -np.inf], np.nan)


def calc_momentum_20d(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """20日动量：adj_close_t / adj_close_t-20 - 1."""
    return _calc_momentum(prices_df, window=20)


def calc_momentum_60d(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """60日动量：adj_close_t / adj_close_t-60 - 1."""
    return _calc_momentum(prices_df, window=60)


def _calc_momentum(prices_df: pd.DataFrame, window: int) -> pd.Series:
    prices = _prepare_prices(prices_df)
    if prices.empty:
        return pd.Series(dtype=float)

    prices["lag_price"] = prices.groupby("asset_id")["adj_close"].shift(window)
    prices["momentum"] = prices["adj_close"] / prices["lag_price"].replace(0, np.nan) - 1
    latest = prices.groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")
    return latest["momentum"].replace([np.inf, -np.inf], np.nan)


def calc_volatility_60d(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """60日年化波动率."""
    prices = _prepare_prices(prices_df)
    if prices.empty:
        return pd.Series(dtype=float)

    prices["daily_return"] = prices.groupby("asset_id")["adj_close"].pct_change()
    prices["volatility_60d"] = (
        prices.groupby("asset_id")["daily_return"].rolling(60, min_periods=20).std().reset_index(level=0, drop=True)
        * np.sqrt(TRADING_DAYS_PER_YEAR)
    )
    latest = prices.groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")
    return latest["volatility_60d"].replace([np.inf, -np.inf], np.nan)


def calc_max_drawdown_120d(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """120日最大回撤."""
    prices = _prepare_prices(prices_df)
    if prices.empty:
        return pd.Series(dtype=float)

    def _asset_drawdown(asset_prices: pd.DataFrame) -> float:
        window_prices = asset_prices.tail(120)
        if window_prices.empty:
            return np.nan
        running_max = window_prices["adj_close"].cummax().replace(0, np.nan)
        drawdowns = window_prices["adj_close"] / running_max - 1
        return float(drawdowns.min()) if not drawdowns.empty else np.nan

    return prices.groupby("asset_id", group_keys=True).apply(_asset_drawdown)


def calc_turnover_20d(prices_df: pd.DataFrame, financials_df: pd.DataFrame) -> pd.Series:
    """20日换手活跃度，用成交量 / 20日平均成交量近似."""
    prices = _prepare_prices(prices_df)
    if prices.empty or "volume" not in prices.columns:
        return pd.Series(dtype=float)

    rolling_avg = (
        prices.groupby("asset_id")["volume"].rolling(20, min_periods=5).mean().reset_index(level=0, drop=True)
    )
    prices["turnover_proxy"] = prices["volume"] / rolling_avg.replace(0, np.nan)
    prices["turnover_20d"] = (
        prices.groupby("asset_id")["turnover_proxy"].rolling(20, min_periods=5).mean().reset_index(level=0, drop=True)
    )
    latest = prices.groupby("asset_id", group_keys=False).tail(1).set_index("asset_id")
    return latest["turnover_20d"].replace([np.inf, -np.inf], np.nan)


def winsorize(series: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """Clip values at 1st/99th percentile."""
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.dropna().empty:
        return numeric

    lower_bound = numeric.quantile(lower)
    upper_bound = numeric.quantile(upper)
    return numeric.clip(lower=lower_bound, upper=upper_bound)


def zscore_standardize(series: pd.Series) -> pd.Series:
    """Z-score: z = (x - mean) / std. Return 0 if std=0."""
    numeric = pd.to_numeric(series, errors="coerce")
    valid = numeric.dropna()
    if valid.empty:
        return numeric

    std = valid.std(ddof=0)
    if std == 0 or pd.isna(std):
        return pd.Series(0.0, index=numeric.index, dtype=float)

    mean = valid.mean()
    return (numeric - mean) / std


def adjust_direction(series: pd.Series, direction: int) -> pd.Series:
    """Multiply by -1 for negative-direction factors."""
    if direction not in (1, -1):
        raise ValueError("direction must be 1 or -1")
    return series * direction


def compute_composite_score(
    factor_values: dict[str, pd.Series],
    weights: dict[str, float],
) -> pd.Series:
    """Composite score = Σ(weight × standardized), then percentile_rank × 100."""
    if not factor_values:
        return pd.Series(dtype=float)

    total_weight = sum(weights.values())
    if not np.isclose(total_weight, 1.0):
        raise ValueError("weights must sum to 1.0")

    factor_frame = pd.DataFrame(factor_values)
    weighted_sum = pd.Series(0.0, index=factor_frame.index, dtype=float)
    for factor_code, weight in weights.items():
        if factor_code not in factor_frame.columns:
            raise ValueError(f"missing factor values for {factor_code}")
        weighted_sum = weighted_sum.add(factor_frame[factor_code].fillna(0.0) * weight, fill_value=0.0)

    return _cross_sectional_percentile(weighted_sum)


def standardize_factor(
    raw_values: pd.Series,
    direction: int = 1,
    winsorize_lower: float = 0.01,
    winsorize_upper: float = 0.99,
) -> tuple[pd.Series, pd.Series]:
    """Full standardization pipeline: winsorize → z-score → adjust direction."""
    clipped = winsorize(raw_values, lower=winsorize_lower, upper=winsorize_upper)
    standardized = adjust_direction(zscore_standardize(clipped), direction)
    percentile_rank = _cross_sectional_percentile(standardized)
    return standardized, percentile_rank


FACTOR_REGISTRY: dict[str, FactorCalcFunc] = {
    "pe_percentile": calc_pe_percentile,
    "pb_percentile": calc_pb_percentile,
    "ps_percentile": calc_ps_percentile,
    "roe_ttm": calc_roe_ttm,
    "gross_margin": calc_gross_margin,
    "revenue_growth_yoy": calc_revenue_growth_yoy,
    "net_income_growth_yoy": calc_net_income_growth_yoy,
    "momentum_20d": calc_momentum_20d,
    "momentum_60d": calc_momentum_60d,
    "volatility_60d": calc_volatility_60d,
    "max_drawdown_120d": calc_max_drawdown_120d,
    "turnover_20d": calc_turnover_20d,
}
