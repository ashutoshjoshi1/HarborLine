from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MonitoringRuleCreate(BaseModel):
    name: str
    metric: str
    comparator: str = ">"
    threshold: float
    severity: str = "warn"
    owner: Optional[str] = None


class MonitoringRulePublic(BaseModel):
    id: str
    name: str
    metric: str
    comparator: str
    threshold: float
    severity: str
    owner: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class MonitoringRunPublic(BaseModel):
    id: str
    rule_id: str
    observed_value: float
    status: str
    notes: Optional[str] = None
    observed_at: datetime

    model_config = {"from_attributes": True}
