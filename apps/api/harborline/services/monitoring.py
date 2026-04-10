"""Monitoring evaluation helpers."""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from harborline.db.models import MonitoringRule


def compute_psi(expected: np.ndarray, actual: np.ndarray, buckets: int = 10) -> float:
    """Population stability index between two numeric distributions."""
    if len(expected) == 0 or len(actual) == 0:
        return 0.0
    quantiles = np.unique(np.quantile(expected, np.linspace(0, 1, buckets + 1)))
    if len(quantiles) < 2:
        return 0.0
    exp_hist, _ = np.histogram(expected, bins=quantiles)
    act_hist, _ = np.histogram(actual, bins=quantiles)
    exp_share = np.where(exp_hist == 0, 1e-6, exp_hist / exp_hist.sum())
    act_share = np.where(act_hist == 0, 1e-6, act_hist / act_hist.sum())
    return float(np.sum((act_share - exp_share) * np.log(act_share / exp_share)))


def compute_null_rate(series: pd.Series) -> float:
    if len(series) == 0:
        return 0.0
    return float(series.isna().mean())


def evaluate_rule(rule: MonitoringRule, observed_value: float) -> str:
    comparator = rule.comparator
    threshold = rule.threshold
    breached = False
    if comparator == ">":
        breached = observed_value > threshold
    elif comparator == ">=":
        breached = observed_value >= threshold
    elif comparator == "<":
        breached = observed_value < threshold
    elif comparator == "<=":
        breached = observed_value <= threshold
    elif comparator == "==":
        breached = abs(observed_value - threshold) < 1e-9
    return "breach" if breached else "ok"


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)
