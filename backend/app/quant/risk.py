"""Portfolio risk calculation engine — pure computation, no HTTP or DB dependencies.

Provides portfolio-level risk metrics that go beyond single-strategy backtest metrics:
- Beta (vs benchmark)
- Concentration (HHI index)
- Correlation matrix
- Stress testing (historical and custom scenarios)
- Risk alert evaluation against thresholds
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.quant.metrics import (
    TRADING_DAYS_PER_YEAR,
    annualized_volatility,
    conditional_var,
    max_drawdown,
    sharpe_ratio,
    value_at_risk,
)


# ---------------------------------------------------------------------------
# Default risk alert thresholds (from AGENTS.md / PRD)
# ---------------------------------------------------------------------------

DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
    "max_drawdown": {"yellow": -0.08, "orange": -0.12, "red": -0.15},
    "single_asset_weight": {"yellow": 0.08, "orange": 0.10, "red": 0.12},
    "single_industry_weight": {"yellow": 0.25, "orange": 0.30, "red": 0.35},
    "var_95": {"yellow": -0.02, "orange": -0.03, "red": -0.04},
    "annual_volatility": {"yellow": 0.18, "orange": 0.22, "red": 0.25},
}


# ---------------------------------------------------------------------------
# Portfolio-level risk metrics
# ---------------------------------------------------------------------------

def portfolio_beta(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series,
) -> float:
    """Portfolio Beta vs benchmark: cov(portfolio, benchmark) / var(benchmark)."""
    if portfolio_returns.empty or benchmark_returns.empty:
        return 0.0
    aligned = pd.DataFrame({"port": portfolio_returns, "bench": benchmark_returns}).dropna()
    if len(aligned) < 2:
        return 0.0
    cov_matrix = aligned.cov()
    bench_var = cov_matrix.loc["bench", "bench"]
    if bench_var == 0 or pd.isna(bench_var):
        return 0.0
    return float(cov_matrix.loc["port", "bench"] / bench_var)


def concentration_hhi(weights: pd.Series) -> float:
    """Herfindahl-Hirschman Index for portfolio concentration.

    weights: Series of asset weights (should sum to ~1.0).
    HHI = sum(w_i^2). Range: [1/N, 1.0]. Higher = more concentrated.
    """
    if weights.empty:
        return 0.0
    w = weights.fillna(0).clip(lower=0)
    total = w.sum()
    if total == 0:
        return 0.0
    w = w / total  # normalize
    return float((w ** 2).sum())


def industry_concentration_hhi(industry_weights: pd.Series) -> float:
    """HHI at the industry level. Same formula, just grouped by industry."""
    return concentration_hhi(industry_weights)


def correlation_matrix(returns_df: pd.DataFrame) -> pd.DataFrame:
    """Correlation matrix of asset returns.

    returns_df: DataFrame where columns are asset IDs and rows are daily returns.
    """
    if returns_df.empty:
        return pd.DataFrame()
    return returns_df.corr()


def compute_portfolio_risk_metrics(
    portfolio_returns: pd.Series,
    benchmark_returns: pd.Series | None = None,
    nav_series: pd.Series | None = None,
    position_weights: pd.Series | None = None,
    industry_weights: pd.Series | None = None,
) -> dict[str, float | None]:
    """Compute all portfolio-level risk metrics in one call.

    Returns a dict matching RiskMetric DB model fields.
    """
    if portfolio_returns.empty:
        return {
            "volatility": None,
            "max_drawdown": None,
            "var_95": None,
            "cvar_95": None,
            "beta": None,
            "sharpe": None,
            "concentration": None,
            "leverage": None,
        }

    vol = annualized_volatility(portfolio_returns)
    mdd = max_drawdown(nav_series) if nav_series is not None else None
    var95 = value_at_risk(portfolio_returns, 0.95)
    cvar95 = conditional_var(portfolio_returns, 0.95)
    beta = portfolio_beta(portfolio_returns, benchmark_returns) if benchmark_returns is not None else None
    sharpe = sharpe_ratio(portfolio_returns)

    conc = None
    if position_weights is not None and not position_weights.empty:
        # Use industry-level concentration if available, else asset-level
        if industry_weights is not None and not industry_weights.empty:
            conc = industry_concentration_hhi(industry_weights)
        else:
            conc = concentration_hhi(position_weights)

    # Leverage: for now, simple metric = sum of absolute weights
    # (equal to 1.0 for unleveraged long-only)
    leverage = None
    if position_weights is not None and not position_weights.empty:
        leverage = float(position_weights.fillna(0).abs().sum())

    def _round(v: float | None) -> float | None:
        if v is None:
            return None
        v = float(v)
        if v == float("inf") or v == float("-inf"):
            return v
        return round(v, 6)

    return {
        "volatility": _round(vol),
        "max_drawdown": _round(mdd),
        "var_95": _round(var95),
        "cvar_95": _round(cvar95),
        "beta": _round(beta),
        "sharpe": _round(sharpe),
        "concentration": _round(conc),
        "leverage": _round(leverage),
    }


# ---------------------------------------------------------------------------
# Stress testing
# ---------------------------------------------------------------------------

# Historical stress scenarios (approximate daily return shocks)
HISTORICAL_SCENARIOS: dict[str, dict[str, float]] = {
    "2008_financial_crisis": {
        "description": "2008年金融危机",
        "equity_shock": -0.035,  # daily ~3.5% decline peak
        "duration_days": 30,
    },
    "2015_china_crash": {
        "description": "2015年A股暴跌",
        "equity_shock": -0.06,  # daily ~6% decline peak
        "duration_days": 15,
    },
    "2020_covid_crash": {
        "description": "2020年新冠暴跌",
        "equity_shock": -0.04,
        "duration_days": 10,
    },
}


def run_stress_test(
    portfolio_weights: pd.Series,
    asset_returns_df: pd.DataFrame,
    scenario_name: str | None = None,
    custom_shocks: dict[str, float] | None = None,
) -> dict:
    """Run stress test on a portfolio.

    Args:
        portfolio_weights: Series of asset weights (index = asset_id)
        asset_returns_df: DataFrame of historical daily returns (columns = asset_id)
        scenario_name: Name of a predefined scenario (from HISTORICAL_SCENARIOS)
        custom_shocks: Dict of asset_id -> shock return for custom scenario

    Returns:
        Dict with scenario info and portfolio impact
    """
    if custom_shocks is not None:
        # Custom scenario: apply specific shocks to specific assets
        shocked_assets = set(custom_shocks.keys()) & set(portfolio_weights.index)
        portfolio_impact = sum(
            portfolio_weights.get(asset_id, 0) * custom_shocks.get(asset_id, 0)
            for asset_id in shocked_assets
        )
        return {
            "scenario": "custom",
            "portfolio_impact": round(float(portfolio_impact), 6),
            "shocked_assets": list(shocked_assets),
            "description": "自定义压力测试场景",
        }

    # Historical scenario
    scenario = HISTORICAL_SCENARIOS.get(scenario_name) if scenario_name else HISTORICAL_SCENARIOS["2008_financial_crisis"]
    shock = scenario["equity_shock"]
    duration = scenario["duration_days"]

    # Apply uniform equity shock weighted by portfolio positions
    total_impact = float(portfolio_weights.fillna(0).sum()) * shock * duration

    return {
        "scenario": scenario_name or "2008_financial_crisis",
        "description": scenario["description"],
        "equity_shock_per_day": shock,
        "duration_days": duration,
        "portfolio_impact": round(total_impact, 6),
    }


# ---------------------------------------------------------------------------
# Risk alert evaluation
# ---------------------------------------------------------------------------

def evaluate_risk_alerts(
    metrics: dict[str, float | None],
    position_weights: pd.Series | None = None,
    industry_weights: pd.Series | None = None,
    thresholds: dict[str, dict[str, float]] | None = None,
) -> list[dict]:
    """Evaluate current metrics against alert thresholds.

    Returns a list of alert dicts suitable for RiskAlert creation.
    """
    th = thresholds or DEFAULT_THRESHOLDS
    alerts: list[dict] = []

    # --- Max drawdown ---
    mdd = metrics.get("max_drawdown")
    if mdd is not None:
        th_mdd = th.get("max_drawdown", {})
        severity = _check_threshold(mdd, th_mdd, direction="below")
        if severity:
            alerts.append({
                "alert_type": "max_drawdown",
                "severity": severity,
                "title": "最大回撤预警",
                "message": f"当前最大回撤 {mdd:.2%}，超过 {severity} 阈值 {th_mdd[severity]:.2%}",
                "metric_value": mdd,
                "threshold": th_mdd[severity],
            })

    # --- VaR 95 ---
    var95 = metrics.get("var_95")
    if var95 is not None:
        th_var = th.get("var_95", {})
        severity = _check_threshold(var95, th_var, direction="below")
        if severity:
            alerts.append({
                "alert_type": "var_95",
                "severity": severity,
                "title": "VaR预警",
                "message": f"当前VaR(95%) {var95:.2%}，超过 {severity} 阈值 {th_var[severity]:.2%}",
                "metric_value": var95,
                "threshold": th_var[severity],
            })

    # --- Annual volatility ---
    vol = metrics.get("volatility")
    if vol is not None:
        th_vol = th.get("annual_volatility", {})
        severity = _check_threshold(vol, th_vol, direction="above")
        if severity:
            alerts.append({
                "alert_type": "annual_volatility",
                "severity": severity,
                "title": "波动率预警",
                "message": f"当前年化波动率 {vol:.2%}，超过 {severity} 阈值 {th_vol[severity]:.2%}",
                "metric_value": vol,
                "threshold": th_vol[severity],
            })

    # --- Single asset weight ---
    if position_weights is not None and not position_weights.empty:
        th_saw = th.get("single_asset_weight", {})
        max_weight = position_weights.max()
        max_asset = position_weights.idxmax()
        severity = _check_threshold(max_weight, th_saw, direction="above")
        if severity:
            alerts.append({
                "alert_type": "single_asset_weight",
                "severity": severity,
                "title": "个股集中度预警",
                "message": f"资产 {max_asset} 权重 {max_weight:.2%}，超过 {severity} 阈值 {th_saw[severity]:.2%}",
                "metric_value": float(max_weight),
                "threshold": th_saw[severity],
            })

    # --- Single industry weight ---
    if industry_weights is not None and not industry_weights.empty:
        th_siw = th.get("single_industry_weight", {})
        max_ind_weight = industry_weights.max()
        max_industry = industry_weights.idxmax()
        severity = _check_threshold(max_ind_weight, th_siw, direction="above")
        if severity:
            alerts.append({
                "alert_type": "single_industry_weight",
                "severity": severity,
                "title": "行业集中度预警",
                "message": f"行业 {max_industry} 权重 {max_ind_weight:.2%}，超过 {severity} 阈值 {th_siw[severity]:.2%}",
                "metric_value": float(max_ind_weight),
                "threshold": th_siw[severity],
            })

    return alerts


def _check_threshold(
    value: float,
    threshold_dict: dict[str, float],
    direction: str = "above",
) -> str | None:
    """Check if value breaches any threshold level.

    direction="above": value > threshold triggers (for volatility, weight)
    direction="below": value < threshold triggers (for drawdown, VaR)

    Returns the most severe level breached, or None.
    """
    # Check from most severe to least
    for level in ("red", "orange", "yellow"):
        if level not in threshold_dict:
            continue
        th_val = threshold_dict[level]
        if direction == "above" and value >= th_val:
            return level
        if direction == "below" and value <= th_val:
            return level
    return None
