from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class WorkspaceCreate(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    region: str = "global"


class WorkspacePublic(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str] = None
    region: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceSummary(BaseModel):
    workspace: WorkspacePublic
    portfolio_balance: float
    delinquency_rate: float
    loss_rate: float
    segment_count: int
    dataset_count: int
    model_count: int
    open_reviews: int
    open_decisions: int
    rollouts_in_flight: int
    monitoring_alerts: int
    forecast_headline: dict[str, Any]


class DatasetPublic(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    kind: str
    status: str
    row_count: int
    column_count: int
    last_quality_score: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetQualityPublic(BaseModel):
    id: str
    dataset_id: str
    status: str
    score: float
    checks: list[dict[str, Any]]
    findings: list[dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class SegmentPublic(BaseModel):
    id: str
    code: str
    name: str
    description: Optional[str] = None
    segment_type: str
    health: Optional[float] = None
    balance: Optional[float] = None
    delinquency_rate: Optional[float] = None

    model_config = {"from_attributes": True}
