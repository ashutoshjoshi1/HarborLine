"""SQLAlchemy ORM models for HarborLine.

The schema is intentionally production-shaped: each subsystem has its own
entities, foreign keys are explicit, and enum-like fields use constrained
strings so a reviewer can read the tables directly.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from harborline.db.base import Base, TimestampMixin, UUIDPKMixin


# ---- users & workspaces -------------------------------------------------


class User(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="analyst")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    memberships: Mapped[list["WorkspaceMember"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Workspace(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "workspaces"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)
    region: Mapped[str] = mapped_column(String(80), default="global")
    created_by_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL")
    )

    members: Mapped[list["WorkspaceMember"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    datasets: Mapped[list["Dataset"]] = relationship(back_populates="workspace")
    segments: Mapped[list["Segment"]] = relationship(back_populates="workspace")
    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="workspace")
    forecasts: Mapped[list["Forecast"]] = relationship(back_populates="workspace")
    models: Mapped[list["Model"]] = relationship(back_populates="workspace")
    monitoring_rules: Mapped[list["MonitoringRule"]] = relationship(back_populates="workspace")
    initiatives: Mapped[list["Initiative"]] = relationship(back_populates="workspace")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="workspace")


class WorkspaceMember(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "workspace_members"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member"),)

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(32), default="analyst", nullable=False)

    workspace: Mapped[Workspace] = relationship(back_populates="members")
    user: Mapped[User] = relationship(back_populates="memberships")


# ---- datasets & data quality -------------------------------------------


class Dataset(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "datasets"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="portfolio")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_quality_score: Mapped[Optional[float]] = mapped_column(Float)

    workspace: Mapped[Workspace] = relationship(back_populates="datasets")
    versions: Mapped[list["DatasetVersion"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    quality_runs: Mapped[list["DataQualityRun"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class DatasetVersion(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "dataset_versions"

    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    column_schema: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    dataset: Mapped[Dataset] = relationship(back_populates="versions")


class DataQualityRun(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "data_quality_runs"

    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(32), default="passed", nullable=False)
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    checks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    findings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    dataset: Mapped[Dataset] = relationship(back_populates="quality_runs")


# ---- segments -----------------------------------------------------------


class Segment(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "segments"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    segment_type: Mapped[str] = mapped_column(String(64), default="portfolio")
    health: Mapped[Optional[float]] = mapped_column(Float)
    balance: Mapped[Optional[float]] = mapped_column(Float)
    delinquency_rate: Mapped[Optional[float]] = mapped_column(Float)

    workspace: Mapped[Workspace] = relationship(back_populates="segments")

    __table_args__ = (UniqueConstraint("workspace_id", "code", name="uq_segment_code"),)


# ---- scenarios ----------------------------------------------------------


class Scenario(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "scenarios"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(32), default="base")
    assumptions: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    workspace: Mapped[Workspace] = relationship(back_populates="scenarios")


# ---- forecasts ----------------------------------------------------------


class Forecast(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "forecasts"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    target_metric: Mapped[str] = mapped_column(String(64), nullable=False, default="losses")
    horizon_months: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ready")

    workspace: Mapped[Workspace] = relationship(back_populates="forecasts")
    runs: Mapped[list["ForecastRun"]] = relationship(
        back_populates="forecast", cascade="all, delete-orphan"
    )


class ForecastRun(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "forecast_runs"

    forecast_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("forecasts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scenario_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("scenarios.id", ondelete="SET NULL")
    )
    approach: Mapped[str] = mapped_column(String(64), default="seasonal_naive", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="succeeded", nullable=False)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    holdout_metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    segment_breakdown: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    points: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    forecast: Mapped[Forecast] = relationship(back_populates="runs")


# ---- models, versions, metrics, cards -----------------------------------


class Model(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "models"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    family: Mapped[str] = mapped_column(String(64), default="risk_classification")
    owner: Mapped[Optional[str]] = mapped_column(String(160))

    workspace: Mapped[Workspace] = relationship(back_populates="models")
    versions: Mapped[list["ModelVersion"]] = relationship(
        back_populates="model", cascade="all, delete-orphan"
    )


class ModelVersion(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "model_versions"

    model_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    role: Mapped[str] = mapped_column(String(32), default="challenger", nullable=False)
    algorithm: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("dataset_versions.id", ondelete="SET NULL")
    )
    feature_list: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    hyperparameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    artifact_path: Mapped[Optional[str]] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)
    trained_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    model: Mapped[Model] = relationship(back_populates="versions")
    metrics: Mapped[list["ModelMetric"]] = relationship(
        back_populates="model_version", cascade="all, delete-orphan"
    )
    card: Mapped[Optional["ModelCard"]] = relationship(
        back_populates="model_version", cascade="all, delete-orphan", uselist=False
    )


class ModelMetric(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "model_metrics"

    model_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scope: Mapped[str] = mapped_column(String(64), default="overall", nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    extra: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    model_version: Mapped[ModelVersion] = relationship(back_populates="metrics")


class ModelCard(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "model_cards"

    model_version_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("model_versions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    inputs: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    outputs: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    assumptions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    limitations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ethical_considerations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    performance_summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    training_data: Mapped[str] = mapped_column(Text, nullable=False, default="")
    owner: Mapped[str] = mapped_column(String(160), default="")
    reviewers: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    model_version: Mapped[ModelVersion] = relationship(back_populates="card")


# ---- governance ---------------------------------------------------------


class GovernanceReview(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "governance_reviews"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False
    )
    reviewer: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="in_review", nullable=False)
    recommendation: Mapped[str] = mapped_column(String(32), default="hold", nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    findings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


# ---- monitoring ---------------------------------------------------------


class MonitoringRule(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "monitoring_rules"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    metric: Mapped[str] = mapped_column(String(80), nullable=False)
    comparator: Mapped[str] = mapped_column(String(8), nullable=False, default=">")
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), default="warn", nullable=False)
    owner: Mapped[Optional[str]] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    workspace: Mapped[Workspace] = relationship(back_populates="monitoring_rules")
    runs: Mapped[list["MonitoringRun"]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )


class MonitoringRun(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "monitoring_runs"

    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("monitoring_rules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="ok", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    rule: Mapped[MonitoringRule] = relationship(back_populates="runs")


# ---- initiatives, rollouts, success metrics, decisions ------------------


class Initiative(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "initiatives"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="proposed", nullable=False)
    impact: Mapped[Optional[float]] = mapped_column(Float)
    effort: Mapped[Optional[float]] = mapped_column(Float)
    cost: Mapped[Optional[float]] = mapped_column(Float)
    timeline_weeks: Mapped[Optional[int]] = mapped_column(Integer)
    owner: Mapped[Optional[str]] = mapped_column(String(160))
    evidence: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    workspace: Mapped[Workspace] = relationship(back_populates="initiatives")
    rollout_plans: Mapped[list["RolloutPlan"]] = relationship(
        back_populates="initiative", cascade="all, delete-orphan"
    )
    success_metrics: Mapped[list["SuccessMetric"]] = relationship(
        back_populates="initiative", cascade="all, delete-orphan"
    )


class RolloutPlan(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "rollout_plans"

    initiative_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("initiatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    phase: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    start_on: Mapped[Optional[date]] = mapped_column(Date)
    end_on: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    checkpoints: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    initiative: Mapped[Initiative] = relationship(back_populates="rollout_plans")


class SuccessMetric(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "success_metrics"

    initiative_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("initiatives.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    baseline: Mapped[Optional[float]] = mapped_column(Float)
    target: Mapped[Optional[float]] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(32), default="pct")
    owner: Mapped[Optional[str]] = mapped_column(String(160))

    initiative: Mapped[Initiative] = relationship(back_populates="success_metrics")


class Decision(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "decisions"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    initiative_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("initiatives.id", ondelete="SET NULL")
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    decided_by: Mapped[Optional[str]] = mapped_column(String(160))
    decided_on: Mapped[Optional[date]] = mapped_column(Date)
    evidence: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    outcome: Mapped[Optional[str]] = mapped_column(Text)

    workspace: Mapped[Workspace] = relationship(back_populates="decisions")
    notes: Mapped[list["DecisionNote"]] = relationship(
        back_populates="decision", cascade="all, delete-orphan"
    )


class DecisionNote(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "decision_notes"

    decision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    decision: Mapped[Decision] = relationship(back_populates="notes")


class AuditEvent(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "audit_events"

    workspace_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="SET NULL"), index=True
    )
    actor: Mapped[str] = mapped_column(String(160), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
