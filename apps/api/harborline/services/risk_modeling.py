"""Supervised risk classification engines.

The baseline is ``LogisticRegression`` and the challenger is
``GradientBoostingClassifier``. Both consume the same engineered feature
matrix so that governance can compare them honestly.
"""

from __future__ import annotations

import json
import pickle
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "tenure_months",
    "utilization",
    "income",
    "prior_delinquencies",
    "credit_inquiries",
    "balance_to_limit",
]


@dataclass
class RiskMetrics:
    roc_auc: float
    precision: float
    recall: float
    f1: float
    accuracy: float
    confusion_matrix: list[list[int]]
    threshold_sweep: list[dict[str, float]]
    segment_breakdown: list[dict[str, Any]]
    feature_importance: list[dict[str, Any]]
    roc_curve: list[dict[str, float]]
    error_analysis: dict[str, Any] = field(default_factory=dict)


@dataclass
class RiskTrainingOutput:
    algorithm: str
    metrics: RiskMetrics
    artifact_path: str
    hyperparameters: dict[str, Any]
    training_rows: int
    holdout_rows: int
    threshold: float


def _prepare_features(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.Series]:
    missing = [c for c in FEATURE_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"risk dataset missing feature columns: {missing}")
    if "is_delinquent" not in df.columns:
        raise ValueError("risk dataset missing 'is_delinquent' target column")
    df = df.dropna(subset=FEATURE_COLUMNS + ["is_delinquent"]).copy()
    X = df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y = df["is_delinquent"].to_numpy(dtype=int)
    segments = df.get("segment", pd.Series(["all"] * len(df)))
    return df, X, y, segments


def _sweep_thresholds(y_true: np.ndarray, y_proba: np.ndarray) -> list[dict[str, float]]:
    out = []
    for thr in np.linspace(0.1, 0.9, 9):
        y_pred = (y_proba >= thr).astype(int)
        out.append(
            {
                "threshold": round(float(thr), 2),
                "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
                "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
            }
        )
    return out


def _segment_breakdown(
    segments: pd.Series, y_true: np.ndarray, y_proba: np.ndarray, threshold: float
) -> list[dict[str, Any]]:
    segments = segments.reset_index(drop=True)
    results = []
    for code in sorted(segments.unique()):
        mask = (segments == code).to_numpy()
        if int(mask.sum()) < 5:
            continue
        seg_y = y_true[mask]
        seg_p = y_proba[mask]
        seg_pred = (seg_p >= threshold).astype(int)
        try:
            auc = float(roc_auc_score(seg_y, seg_p)) if len(np.unique(seg_y)) > 1 else 0.0
        except ValueError:
            auc = 0.0
        results.append(
            {
                "segment": str(code),
                "count": int(mask.sum()),
                "positive_rate": round(float(np.mean(seg_y)), 4),
                "roc_auc": round(auc, 4),
                "precision": round(float(precision_score(seg_y, seg_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(seg_y, seg_pred, zero_division=0)), 4),
            }
        )
    return results


def _importance(pipeline: Pipeline, algorithm: str) -> list[dict[str, Any]]:
    model = pipeline.named_steps["model"]
    if algorithm == "logistic_regression":
        coefs = model.coef_.ravel().tolist()
        return [
            {"feature": f, "importance": round(float(abs(c)), 4), "direction": "+" if c >= 0 else "-"}
            for f, c in zip(FEATURE_COLUMNS, coefs)
        ]
    importances = model.feature_importances_.tolist()
    return [
        {"feature": f, "importance": round(float(v), 4), "direction": "+"}
        for f, v in zip(FEATURE_COLUMNS, importances)
    ]


def train_risk_model(
    df: pd.DataFrame,
    *,
    algorithm: str = "logistic_regression",
    threshold: float = 0.5,
    random_state: int = 42,
    storage_dir: Path | None = None,
) -> RiskTrainingOutput:
    df, X, y, _ = _prepare_features(df)
    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X, y, np.arange(len(X)), test_size=0.25, random_state=random_state, stratify=y
    )

    if algorithm == "logistic_regression":
        pipeline = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    LogisticRegression(max_iter=500, C=1.0, random_state=random_state),
                ),
            ]
        )
        hyperparameters = {"C": 1.0, "max_iter": 500}
    elif algorithm == "gradient_boosting":
        pipeline = Pipeline(
            [
                ("scaler", StandardScaler(with_mean=False)),
                (
                    "model",
                    GradientBoostingClassifier(
                        n_estimators=200,
                        max_depth=3,
                        learning_rate=0.05,
                        random_state=random_state,
                    ),
                ),
            ]
        )
        hyperparameters = {"n_estimators": 200, "max_depth": 3, "learning_rate": 0.05}
    else:
        raise ValueError(f"unknown risk algorithm '{algorithm}'")

    pipeline.fit(X_train, y_train)
    y_proba = pipeline.predict_proba(X_test)[:, 1]
    y_pred = (y_proba >= threshold).astype(int)

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    roc_points = [{"fpr": round(float(a), 4), "tpr": round(float(b), 4)} for a, b in zip(fpr, tpr)]
    # Downsample to keep payload small.
    if len(roc_points) > 50:
        step = len(roc_points) // 50
        roc_points = roc_points[::step]

    segments_test = df.iloc[idx_test]["segment"].reset_index(drop=True) if "segment" in df.columns else pd.Series(["all"] * len(idx_test))
    segment_breakdown = _segment_breakdown(segments_test, y_test, y_proba, threshold)

    error_idx = np.where(y_pred != y_test)[0]
    false_positive_rate = float((y_pred[error_idx] == 1).mean()) if len(error_idx) else 0.0
    false_negative_rate = float((y_pred[error_idx] == 0).mean()) if len(error_idx) else 0.0

    metrics = RiskMetrics(
        roc_auc=round(float(roc_auc_score(y_test, y_proba)), 4),
        precision=round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        recall=round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        f1=round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        accuracy=round(float(accuracy_score(y_test, y_pred)), 4),
        confusion_matrix=confusion_matrix(y_test, y_pred).tolist(),
        threshold_sweep=_sweep_thresholds(y_test, y_proba),
        segment_breakdown=segment_breakdown,
        feature_importance=_importance(pipeline, algorithm),
        roc_curve=roc_points,
        error_analysis={
            "errors": int(len(error_idx)),
            "false_positive_share": round(false_positive_rate, 4),
            "false_negative_share": round(false_negative_rate, 4),
        },
    )

    artifact_path = ""
    if storage_dir is not None:
        storage_dir = Path(storage_dir)
        storage_dir.mkdir(parents=True, exist_ok=True)
        artifact_file = storage_dir / f"{algorithm}.pkl"
        with artifact_file.open("wb") as f:
            pickle.dump({"pipeline": pipeline, "feature_list": FEATURE_COLUMNS}, f)
        card_file = storage_dir / f"{algorithm}.metrics.json"
        card_file.write_text(json.dumps(asdict(metrics), indent=2))
        artifact_path = str(artifact_file)

    return RiskTrainingOutput(
        algorithm=algorithm,
        metrics=metrics,
        artifact_path=artifact_path,
        hyperparameters=hyperparameters,
        training_rows=int(len(X_train)),
        holdout_rows=int(len(X_test)),
        threshold=float(threshold),
    )
