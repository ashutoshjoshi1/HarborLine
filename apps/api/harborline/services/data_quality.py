"""Data quality checks for ingested portfolio datasets.

The checks are intentionally explicit and deterministic so a reviewer can
read the output and understand exactly what was evaluated.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd

REQUIRED_PORTFOLIO_COLUMNS = [
    "period",
    "segment",
    "accounts",
    "balance",
    "delinquent_balance",
    "losses",
]

REQUIRED_RISK_COLUMNS = [
    "account_id",
    "segment",
    "tenure_months",
    "utilization",
    "income",
    "is_delinquent",
]


@dataclass
class CheckResult:
    name: str
    status: str  # "passed" | "warn" | "failed"
    message: str
    details: dict[str, Any]


def _col_null_rate(df: pd.DataFrame, column: str) -> float:
    return float(df[column].isna().mean()) if column in df.columns else 1.0


def _summary_stats(df: pd.DataFrame) -> dict[str, Any]:
    numeric = df.select_dtypes(include="number")
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "numeric_columns": list(numeric.columns),
        "null_rates": {c: _col_null_rate(df, c) for c in df.columns},
        "numeric_summary": {
            col: {
                "mean": float(np.nanmean(numeric[col])) if len(numeric[col]) else 0.0,
                "std": float(np.nanstd(numeric[col])) if len(numeric[col]) else 0.0,
                "min": float(np.nanmin(numeric[col])) if len(numeric[col]) else 0.0,
                "max": float(np.nanmax(numeric[col])) if len(numeric[col]) else 0.0,
            }
            for col in numeric.columns
        },
    }


def run_portfolio_checks(df: pd.DataFrame) -> tuple[float, list[dict], dict]:
    checks: list[CheckResult] = []

    missing = [c for c in REQUIRED_PORTFOLIO_COLUMNS if c not in df.columns]
    checks.append(
        CheckResult(
            name="required_columns_present",
            status="passed" if not missing else "failed",
            message="all required columns are present" if not missing else f"missing columns: {missing}",
            details={"missing": missing},
        )
    )

    # period parseable
    parseable = True
    if "period" in df.columns:
        try:
            pd.to_datetime(df["period"])
        except Exception:
            parseable = False
    checks.append(
        CheckResult(
            name="period_parseable",
            status="passed" if parseable else "failed",
            message="period column parses as date" if parseable else "period column fails date parsing",
            details={},
        )
    )

    # non-negative numeric fields
    non_neg_fields = ["accounts", "balance", "delinquent_balance", "losses"]
    neg_counts = {}
    for col in non_neg_fields:
        if col in df.columns:
            neg_counts[col] = int((df[col] < 0).sum())
    total_neg = sum(neg_counts.values())
    checks.append(
        CheckResult(
            name="non_negative_values",
            status="passed" if total_neg == 0 else "warn",
            message="all portfolio metrics are non-negative"
            if total_neg == 0
            else f"found {total_neg} negative values",
            details=neg_counts,
        )
    )

    # null rate
    null_rates = {c: _col_null_rate(df, c) for c in REQUIRED_PORTFOLIO_COLUMNS if c in df.columns}
    worst = max(null_rates.values()) if null_rates else 0.0
    checks.append(
        CheckResult(
            name="null_rate_under_threshold",
            status="passed" if worst <= 0.05 else ("warn" if worst <= 0.15 else "failed"),
            message=f"highest null rate among required columns is {worst:.1%}",
            details=null_rates,
        )
    )

    # delinquency consistency
    if {"delinquent_balance", "balance"}.issubset(df.columns):
        invalid = int((df["delinquent_balance"] > df["balance"]).sum())
        checks.append(
            CheckResult(
                name="delinquent_balance_within_balance",
                status="passed" if invalid == 0 else "warn",
                message="delinquent balance is within total balance"
                if invalid == 0
                else f"{invalid} rows have delinquent balance exceeding total balance",
                details={"invalid_rows": invalid},
            )
        )

    score = _score_checks(checks)
    summary = _summary_stats(df)
    return score, [asdict(c) for c in checks], summary


def run_risk_checks(df: pd.DataFrame) -> tuple[float, list[dict], dict]:
    checks: list[CheckResult] = []
    missing = [c for c in REQUIRED_RISK_COLUMNS if c not in df.columns]
    checks.append(
        CheckResult(
            name="required_columns_present",
            status="passed" if not missing else "failed",
            message="all required columns are present" if not missing else f"missing columns: {missing}",
            details={"missing": missing},
        )
    )
    if "is_delinquent" in df.columns:
        positive_rate = float(df["is_delinquent"].mean())
        checks.append(
            CheckResult(
                name="target_balance",
                status="passed" if 0.01 <= positive_rate <= 0.5 else "warn",
                message=f"positive class rate is {positive_rate:.1%}",
                details={"positive_rate": positive_rate},
            )
        )
    if "utilization" in df.columns:
        out_of_range = int(((df["utilization"] < 0) | (df["utilization"] > 1.5)).sum())
        checks.append(
            CheckResult(
                name="utilization_range",
                status="passed" if out_of_range == 0 else "warn",
                message="utilization within expected 0-1.5 range"
                if out_of_range == 0
                else f"{out_of_range} utilization values outside 0-1.5",
                details={"out_of_range": out_of_range},
            )
        )
    score = _score_checks(checks)
    summary = _summary_stats(df)
    return score, [asdict(c) for c in checks], summary


def _score_checks(checks: list[CheckResult]) -> float:
    if not checks:
        return 0.0
    weights = {"passed": 1.0, "warn": 0.5, "failed": 0.0}
    total = sum(weights[c.status] for c in checks)
    return round(total / len(checks), 3)
