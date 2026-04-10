from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class GovernanceReviewCreate(BaseModel):
    model_version_id: str
    reviewer: str
    status: str = "in_review"
    recommendation: str = "hold"
    summary: str
    findings: list[dict[str, Any]] = []


class GovernanceReviewPublic(BaseModel):
    id: str
    workspace_id: str
    model_version_id: str
    reviewer: str
    status: str
    recommendation: str
    summary: str
    findings: list[dict[str, Any]]
    reviewed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}
