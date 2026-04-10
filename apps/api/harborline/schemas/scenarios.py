from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class ScenarioCreate(BaseModel):
    name: str
    description: Optional[str] = None
    kind: str = "base"
    assumptions: dict[str, Any] = {}
    notes: Optional[str] = None


class ScenarioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    kind: Optional[str] = None
    assumptions: Optional[dict[str, Any]] = None
    notes: Optional[str] = None


class ScenarioPublic(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    kind: str
    assumptions: dict[str, Any]
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
