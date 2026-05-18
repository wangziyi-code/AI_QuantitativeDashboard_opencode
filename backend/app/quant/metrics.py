"""Backtest metrics calculation — pure computation, no HTTP or DB dependencies."""

from __future__ import annotations

import numpy as np
import pandas as pd


TRADING_DAYS_PER_YEAR = 252


def annualized_return(daily_returns: pd.Series, trading_days: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualized return from daily returns: (1 + r1)(1 + r2)...^(252/N) - 1."""
    if daily_returns.empty or daily_returns.isna().all():
        return 0.0
    cumulative = (1 + daily_returns.fillna(0)).prod()
    n = len(daily_returns)
    if n == 0 or cumulative <= 0:
        return 0.0
    return float(cumulative ** (trading_days / n) - 1)


def cumulative_return(daily_returns: pd.Series) -> float:
    """Cumulative return: (1+r1)(1+r2)... - 1."""
    if daily_returns.empty or daily_returns.isna().all():
        return 0.0
    return float((1 + daily_returns.fillna(0)).prod() - 1)


def annualized_volatility(daily_returns: pd.Series, trading_days: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualized volatility: std(daily_returns) * sqrt(252)."""
    if daily_returns.empty:
        return 0.0
    std = daily_returns.std(ddof=1)
    if pd.isna(std):
        return 0.0
    return float(std * np.sqrt(trading_days))


def sharpe_ratio(daily_returns: pd.Series, risk_free_rate: float = 0.0, trading_days: int = TRADING_DAYS_PER_YEAR) -> float:
    """Sharpe = (annualized_return - risk_free) / annualized_volatility."""
    vol = annualized_volatility(daily_returns, trading_days)
    if vol == 0:
        return 0.0
    ann_ret = annualized_return(daily_returns, trading_days)
    return float((ann_ret - risk_free_rate) / vol)


def sortino_ratio(daily_returns: pd.Series, risk_free_rate: float = 0.0, trading_days: int = TRADING_DAYS_PER_YEAR) -> float:
    """Sortino = (annualized_return - risk_free) / downside_deviation_annualized."""
    if daily_returns.empty:
        return 0.0
    ann_ret = annualized_return(daily_returns, trading_days)
    downside = daily_returns[daily_returns < 0]
    if downside.empty:
        return float("inf") if ann_ret > risk_free_rate else 0.0
    downside_std = downside.std(ddof=1)
    if pd.isna(downside_std) or downside_std == 0:
        return 0.0
    downside_annual = downside_std * np.sqrt(trading_days)
    return float((ann_ret - risk_free_rate) / downside_annual)


def max_drawdown(nav_series: pd.Series) -> float:
    """Maximum drawdown from a NAV series (negative number)."""
    if nav_series.empty:
        return 0.0
    cumulative_max = nav_series.cummax()
    drawdowns = nav_series / cumulative_max - 1
    min_dd = drawdowns.min()
    return float(min_dd) if not pd.isna(min_dd) else 0.0


def value_at_risk(daily_returns: pd.Series, confidence: float = 0.95) -> float:
    """Historical VaR at given confidence level (negative number)."""
    if daily_returns.empty:
        return 0.0
    return float(daily_returns.quantile(1 - confidence))


def conditional_var(daily_returns: pd.Series, confidence: float = 0.95) -> float:
    """CVaR (Expected Shortfall) at given confidence (negative number)."""
    if daily_returns.empty:
        return 0.0
    var = value_at_risk(daily_returns, confidence)
    tail = daily_returns[daily_returns <= var]
    if tail.empty:
        return var
    return float(tail.mean())


def win_rate(daily_returns: pd.Series) -> float:
    """Fraction of positive return days."""
    if daily_returns.empty:
        return 0.0
    positive = (daily_returns > 0).sum()
    non_zero = (daily_returns != 0).sum()
    return float(positive / non_zero) if non_zero > 0 else 0.0


def turnover_ratio(position_weights_df: pd.DataFrame) -> float:
    """Average absolute weight change per rebalance period.

    position_weights_df: DataFrame indexed by trade_date, columns are asset_ids,
    values are weights. Each row is a rebalance snapshot.
    """
    if position_weights_df.empty or len(position_weights_df) < 2:
        return 0.0
    weight_changes = position_weights_df.diff().abs().sum(axis=1)
    # Skip first row (NaN diff)
    valid = weight_changes.iloc[1:]
    if valid.empty:
        return 0.0
    return float(valid.mean() / 2)  # /2 because buy+sell double-count


def compute_all_metrics(
    daily_returns: pd.Series,
    nav_series: pd.Series,
    position_weights_df: pd.DataFrame | None = None,
) -> dict[str, float | None]:
    """Compute all backtest metrics in one call."""
    metrics = {
        "annual_return": annualized_return(daily_returns),
        "cumulative_return": cumulative_return(daily_returns),
        "max_drawdown": max_drawdown(nav_series),
        "volatility": annualized_volatility(daily_returns),
        "sharpe": sharpe_ratio(daily_returns),
        "sortino": sortino_ratio(daily_returns),
        "win_rate": win_rate(daily_returns),
        "turnover": turnover_ratio(position_weights_df) if position_weights_df is not None else None,
        "var_95": value_at_risk(daily_returns, 0.95),
        "cvar_95": conditional_var(daily_returns, 0.95),
    }
    # Convert numpy types to plain float for JSON serialization
    return {k: (None if v is None else (float("inf") if v == float("inf") else round(float(v), 6))) for k, v in metrics.items()}
