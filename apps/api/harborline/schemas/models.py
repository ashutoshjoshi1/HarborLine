from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class ModelTrainRequest(BaseModel):
    algorithm: str = "logistic_regression"
    role: str = "baseline"
    threshold: float = 0.5
    notes: Optional[str] = None


class ModelPublic(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    family: str
    owner: Optional[str] = None
    created_at: datetime
    versions: list["ModelVersionPublic"] = []

    model_config = {"from_attributes": True}


class ModelVersionPublic(BaseModel):
    id: str
    model_id: str
    version: int
    role: str
    algorithm: str
    feature_list: list[str]
    hyperparameters: dict[str, Any]
    status: str
    trained_at: Optional[datetime] = None
    metrics: dict[str, Any] = {}
    card: Optional["ModelCardPublic"] = None

    model_config = {"from_attributes": True}


class ModelCardPublic(BaseModel):
    id: str
    model_version_id: str
    purpose: str
    inputs: list[dict[str, Any]]
    outputs: list[dict[str, Any]]
    assumptions: list[str]
    limitations: list[str]
    ethical_considerations: list[str]
    performance_summary: dict[str, Any]
    training_data: str
    owner: str
    reviewers: list[str]

    model_config = {"from_attributes": True}


class ModelComparePublic(BaseModel):
    baseline: ModelVersionPublic
    challenger: ModelVersionPublic
    deltas: dict[str, Any]


ModelPublic.model_rebuild()
ModelVersionPublic.model_rebuild()
