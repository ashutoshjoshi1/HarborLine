"""Forecasting engines used by HarborLine.

Two approaches share a common interface:

* ``seasonal_naive``  — baseline that repeats the last full seasonal cycle and
  derives confidence bands from holdout residuals.
* ``trend_seasonal``  — OLS regression on a linear trend plus monthly seasonal
  dummies. Implemented by hand (NumPy lstsq) so it is deterministic and has
  no extra dependency edges.

Both approaches accept a long-form monthly frame with ``period`` (datetime),
``segment`` (str) and a ``metric`` column chosen by the caller. Both produce
the same result shape so the UI can render them interchangeably.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class ForecastPoint:
    period: str
    segment: str
    actual: float | None
    yhat: float
    yhat_lower: float
    yhat_upper: float
    phase: str  # "history" | "holdout" | "forecast"


@dataclass
class ForecastOutput:
    approach: str
    target_metric: str
    horizon_months: int
    points: list[dict]
    segment_breakdown: list[dict]
    metrics: dict[str, float]
    holdout_metrics: dict[str, float]
    meta: dict[str, Any] = field(default_factory=dict)


def _ensure_monthly(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["period"] = pd.to_datetime(df["period"]).dt.to_period("M").dt.to_timestamp()
    return df.sort_values(["segment", "period"])


def _metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    if len(actual) == 0:
        return {"mae": 0.0, "rmse": 0.0, "mape": 0.0}
    err = actual - predicted
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err**2)))
    with np.errstate(divide="ignore", invalid="ignore"):
        safe = np.where(np.abs(actual) < 1e-9, np.nan, actual)
        mape = float(np.nanmean(np.abs(err / safe)) * 100)
    return {"mae": round(mae, 4), "rmse": round(rmse, 4), "mape": round(mape, 4)}


def _add_months(dt: datetime, months: int) -> datetime:
    month = dt.month - 1 + months
    year = dt.year + month // 12
    return datetime(year, month % 12 + 1, 1)


def _future_periods(last_period: datetime, horizon: int) -> list[datetime]:
    return [_add_months(last_period, i + 1) for i in range(horizon)]


def _seasonal_naive_segment(
    history: pd.DataFrame, metric: str, horizon: int, holdout: int
) -> tuple[list[ForecastPoint], dict[str, float]]:
    values = history[metric].to_numpy(dtype=float)
    periods = history["period"].tolist()
    segment = history["segment"].iloc[0]

    if len(values) < 12:
        # Fallback: repeat trailing mean.
        mean = float(np.mean(values[-6:])) if len(values) else 0.0
        residual_std = float(np.std(values[-6:])) if len(values) else 0.0
        fitted = np.full_like(values, mean, dtype=float)
    else:
        fitted = np.concatenate([values[:12], values[:-12]])
        residual_std = float(np.std(values - fitted))

    holdout_idx = max(0, len(values) - holdout)
    points: list[ForecastPoint] = []
    for i, p in enumerate(periods):
        phase = "history" if i < holdout_idx else "holdout"
        y = float(fitted[i])
        points.append(
            ForecastPoint(
                period=p.strftime("%Y-%m"),
                segment=segment,
                actual=float(values[i]),
                yhat=round(y, 4),
                yhat_lower=round(y - 1.96 * residual_std, 4),
                yhat_upper=round(y + 1.96 * residual_std, 4),
                phase=phase,
            )
        )

    future = _future_periods(periods[-1], horizon)
    for j, fp in enumerate(future):
        lookup = (len(values) - 12 + (j % 12)) if len(values) >= 12 else -1
        y = float(values[lookup]) if lookup >= 0 else float(np.mean(values))
        points.append(
            ForecastPoint(
                period=fp.strftime("%Y-%m"),
                segment=segment,
                actual=None,
                yhat=round(y, 4),
                yhat_lower=round(y - 1.96 * residual_std, 4),
                yhat_upper=round(y + 1.96 * residual_std, 4),
                phase="forecast",
            )
        )

    holdout_actual = values[holdout_idx:]
    holdout_pred = fitted[holdout_idx:]
    metrics = _metrics(holdout_actual, holdout_pred)
    return points, metrics


def _trend_seasonal_segment(
    history: pd.DataFrame, metric: str, horizon: int, holdout: int
) -> tuple[list[ForecastPoint], dict[str, float]]:
    values = history[metric].to_numpy(dtype=float)
    periods = history["period"].tolist()
    segment = history["segment"].iloc[0]
    n = len(values)
    if n < 6:
        return _seasonal_naive_segment(history, metric, horizon, holdout)

    trend = np.arange(n, dtype=float)
    month_idx = np.array([p.month - 1 for p in periods])
    dummies = np.zeros((n, 12))
    dummies[np.arange(n), month_idx] = 1.0
    X = np.column_stack([np.ones(n), trend, dummies[:, 1:]])
    coef, *_ = np.linalg.lstsq(X, values, rcond=None)
    fitted = X @ coef
    residual_std = float(np.std(values - fitted))

    future = _future_periods(periods[-1], horizon)
    future_trend = np.arange(n, n + horizon, dtype=float)
    future_month_idx = np.array([fp.month - 1 for fp in future])
    future_dummies = np.zeros((horizon, 12))
    future_dummies[np.arange(horizon), future_month_idx] = 1.0
    X_future = np.column_stack([np.ones(horizon), future_trend, future_dummies[:, 1:]])
    future_pred = X_future @ coef

    holdout_idx = max(0, n - holdout)
    points: list[ForecastPoint] = []
    for i, p in enumerate(periods):
        phase = "history" if i < holdout_idx else "holdout"
        y = float(fitted[i])
        points.append(
            ForecastPoint(
                period=p.strftime("%Y-%m"),
                segment=segment,
                actual=float(values[i]),
                yhat=round(y, 4),
                yhat_lower=round(y - 1.96 * residual_std, 4),
                yhat_upper=round(y + 1.96 * residual_std, 4),
                phase=phase,
            )
        )
    for j, fp in enumerate(future):
        y = float(future_pred[j])
        points.append(
            ForecastPoint(
                period=fp.strftime("%Y-%m"),
                segment=segment,
                actual=None,
                yhat=round(y, 4),
                yhat_lower=round(y - 1.96 * residual_std, 4),
                yhat_upper=round(y + 1.96 * residual_std, 4),
                phase="forecast",
            )
        )

    metrics = _metrics(values[holdout_idx:], fitted[holdout_idx:])
    return points, metrics


def run_forecast(
    df: pd.DataFrame,
    *,
    approach: str = "seasonal_naive",
    target_metric: str = "losses",
    horizon_months: int = 12,
    holdout_months: int = 6,
    scenario_adjustments: dict[str, float] | None = None,
) -> ForecastOutput:
    if target_metric not in df.columns:
        raise ValueError(f"target metric '{target_metric}' missing from dataset")
    df = _ensure_monthly(df)
    scenario_adjustments = scenario_adjustments or {}

    engine = _seasonal_naive_segment if approach == "seasonal_naive" else _trend_seasonal_segment

    all_points: list[ForecastPoint] = []
    segment_metrics: list[dict] = []
    global_actual: list[float] = []
    global_pred: list[float] = []

    for segment, chunk in df.groupby("segment", sort=True):
        seg_points, seg_metrics = engine(chunk, target_metric, horizon_months, holdout_months)
        adj = float(scenario_adjustments.get(segment, scenario_adjustments.get("*", 1.0)))
        if adj != 1.0:
            for pt in seg_points:
                if pt.phase == "forecast":
                    pt.yhat = round(pt.yhat * adj, 4)
                    pt.yhat_lower = round(pt.yhat_lower * adj, 4)
                    pt.yhat_upper = round(pt.yhat_upper * adj, 4)
        seg_forecast_total = float(sum(p.yhat for p in seg_points if p.phase == "forecast"))
        segment_metrics.append(
            {
                "segment": segment,
                "mae": seg_metrics["mae"],
                "rmse": seg_metrics["rmse"],
                "mape": seg_metrics["mape"],
                "forecast_total": round(seg_forecast_total, 4),
            }
        )
        all_points.extend(seg_points)
        for pt in seg_points:
            if pt.phase == "holdout" and pt.actual is not None:
                global_actual.append(pt.actual)
                global_pred.append(pt.yhat)

    holdout_metrics = _metrics(np.array(global_actual), np.array(global_pred))
    total_forecast = sum(p.yhat for p in all_points if p.phase == "forecast")
    total_history = sum(p.actual for p in all_points if p.phase == "history" and p.actual is not None)

    metrics = {
        "total_forecast": round(float(total_forecast), 4),
        "total_history": round(float(total_history), 4),
        "segments": len(segment_metrics),
    }

    return ForecastOutput(
        approach=approach,
        target_metric=target_metric,
        horizon_months=horizon_months,
        points=[pt.__dict__ for pt in all_points],
        segment_breakdown=segment_metrics,
        metrics=metrics,
        holdout_metrics=holdout_metrics,
        meta={"scenario_adjustments": scenario_adjustments},
    )
