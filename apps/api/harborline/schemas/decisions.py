from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel


class InitiativeCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: str = "proposed"
    impact: Optional[float] = None
    effort: Optional[float] = None
    cost: Optional[float] = None
    timeline_weeks: Optional[int] = None
    owner: Optional[str] = None
    evidence: list[dict[str, Any]] = []


class InitiativePublic(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    status: str
    impact: Optional[float] = None
    effort: Optional[float] = None
    cost: Optional[float] = None
    timeline_weeks: Optional[int] = None
    owner: Optional[str] = None
    evidence: list[dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class RolloutPlanCreate(BaseModel):
    initiative_id: str
    phase: int = 1
    name: str
    description: Optional[str] = None
    start_on: Optional[date] = None
    end_on: Optional[date] = None
    status: str = "planned"
    checkpoints: list[dict[str, Any]] = []


class RolloutPlanPublic(BaseModel):
    id: str
    initiative_id: str
    phase: int
    name: str
    description: Optional[str] = None
    start_on: Optional[date] = None
    end_on: Optional[date] = None
    status: str
    checkpoints: list[dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class SuccessMetricCreate(BaseModel):
    initiative_id: str
    name: str
    description: Optional[str] = None
    baseline: Optional[float] = None
    target: Optional[float] = None
    unit: str = "pct"
    owner: Optional[str] = None


class SuccessMetricPublic(BaseModel):
    id: str
    initiative_id: str
    name: str
    description: Optional[str] = None
    baseline: Optional[float] = None
    target: Optional[float] = None
    unit: str
    owner: Optional[str] = None

    model_config = {"from_attributes": True}


class DecisionCreate(BaseModel):
    title: str
    rationale: str
    status: str = "draft"
    decided_by: Optional[str] = None
    decided_on: Optional[date] = None
    initiative_id: Optional[str] = None
    evidence: list[dict[str, Any]] = []
    outcome: Optional[str] = None


class DecisionUpdate(BaseModel):
    title: Optional[str] = None
    rationale: Optional[str] = None
    status: Optional[str] = None
    decided_by: Optional[str] = None
    decided_on: Optional[date] = None
    evidence: Optional[list[dict[str, Any]]] = None
    outcome: Optional[str] = None


class DecisionNoteCreate(BaseModel):
    author: str
    body: str


class DecisionNotePublic(BaseModel):
    id: str
    decision_id: str
    author: str
    body: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DecisionPublic(BaseModel):
    id: str
    workspace_id: str
    initiative_id: Optional[str] = None
    title: str
    rationale: str
    status: str
    decided_by: Optional[str] = None
    decided_on: Optional[date] = None
    evidence: list[dict[str, Any]]
    outcome: Optional[str] = None
    created_at: datetime
    notes: list[DecisionNotePublic] = []

    model_config = {"from_attributes": True}
