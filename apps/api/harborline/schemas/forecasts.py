from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class ForecastCreate(BaseModel):
    name: str
    description: Optional[str] = None
    target_metric: str = "losses"
    horizon_months: int = Field(default=12, ge=3, le=36)


class ForecastPublic(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    target_metric: str
    horizon_months: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ForecastRunRequest(BaseModel):
    approach: str = "seasonal_naive"
    scenario_id: Optional[str] = None
    horizon_months: Optional[int] = Field(default=None, ge=3, le=36)
    holdout_months: int = Field(default=6, ge=2, le=18)


class ForecastRunPublic(BaseModel):
    id: str
    forecast_id: str
    scenario_id: Optional[str] = None
    approach: str
    status: str
    metrics: dict[str, Any]
    holdout_metrics: dict[str, Any]
    segment_breakdown: list[dict[str, Any]]
    points: list[dict[str, Any]]
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
