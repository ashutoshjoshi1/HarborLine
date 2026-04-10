"""Initial HarborLine schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-10
"""

from __future__ import annotations

from alembic import op
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def _ts() -> list[Column]:
    return [
        Column(
            "created_at",
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
        Column(
            "updated_at",
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "users",
        Column("id", String(36), primary_key=True),
        Column("email", String(255), nullable=False, unique=True, index=True),
        Column("name", String(255), nullable=False),
        Column("password_hash", String(255), nullable=False),
        Column("role", String(32), nullable=False, server_default="analyst"),
        Column("is_active", Boolean, nullable=False, server_default="1"),
        *_ts(),
    )

    op.create_table(
        "workspaces",
        Column("id", String(36), primary_key=True),
        Column("name", String(160), nullable=False),
        Column("slug", String(160), nullable=False, unique=True, index=True),
        Column("description", Text),
        Column("region", String(80), server_default="global"),
        Column("created_by_id", String(36), ForeignKey("users.id", ondelete="SET NULL")),
        *_ts(),
    )

    op.create_table(
        "workspace_members",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        Column("role", String(32), nullable=False, server_default="analyst"),
        *_ts(),
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member"),
    )

    op.create_table(
        "datasets",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("kind", String(32), nullable=False, server_default="portfolio"),
        Column("status", String(32), nullable=False, server_default="pending"),
        Column("row_count", Integer, nullable=False, server_default="0"),
        Column("column_count", Integer, nullable=False, server_default="0"),
        Column("last_quality_score", Float),
        *_ts(),
    )

    op.create_table(
        "dataset_versions",
        Column("id", String(36), primary_key=True),
        Column(
            "dataset_id",
            String(36),
            ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("version", Integer, nullable=False, server_default="1"),
        Column("storage_path", String(512), nullable=False),
        Column("row_count", Integer, nullable=False, server_default="0"),
        Column("column_schema", JSON, nullable=False),
        Column("summary", JSON, nullable=False),
        Column("notes", Text),
        *_ts(),
    )

    op.create_table(
        "data_quality_runs",
        Column("id", String(36), primary_key=True),
        Column(
            "dataset_id",
            String(36),
            ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column(
            "dataset_version_id",
            String(36),
            ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        ),
        Column("status", String(32), nullable=False, server_default="passed"),
        Column("score", Float, nullable=False, server_default="0"),
        Column("checks", JSON, nullable=False),
        Column("findings", JSON, nullable=False),
        *_ts(),
    )

    op.create_table(
        "segments",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("code", String(64), nullable=False),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("segment_type", String(64), server_default="portfolio"),
        Column("health", Float),
        Column("balance", Float),
        Column("delinquency_rate", Float),
        *_ts(),
        UniqueConstraint("workspace_id", "code", name="uq_segment_code"),
    )

    op.create_table(
        "scenarios",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("kind", String(32), server_default="base"),
        Column("assumptions", JSON, nullable=False),
        Column("notes", Text),
        *_ts(),
    )

    op.create_table(
        "forecasts",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("target_metric", String(64), nullable=False, server_default="losses"),
        Column("horizon_months", Integer, nullable=False, server_default="12"),
        Column("status", String(32), server_default="ready"),
        *_ts(),
    )

    op.create_table(
        "forecast_runs",
        Column("id", String(36), primary_key=True),
        Column(
            "forecast_id",
            String(36),
            ForeignKey("forecasts.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("scenario_id", String(36), ForeignKey("scenarios.id", ondelete="SET NULL")),
        Column("approach", String(64), nullable=False, server_default="seasonal_naive"),
        Column("status", String(32), nullable=False, server_default="succeeded"),
        Column("metrics", JSON, nullable=False),
        Column("holdout_metrics", JSON, nullable=False),
        Column("segment_breakdown", JSON, nullable=False),
        Column("points", JSON, nullable=False),
        Column("notes", Text),
        *_ts(),
    )

    op.create_table(
        "models",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("family", String(64), server_default="risk_classification"),
        Column("owner", String(160)),
        *_ts(),
    )

    op.create_table(
        "model_versions",
        Column("id", String(36), primary_key=True),
        Column(
            "model_id",
            String(36),
            ForeignKey("models.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("version", Integer, nullable=False, server_default="1"),
        Column("role", String(32), nullable=False, server_default="challenger"),
        Column("algorithm", String(64), nullable=False),
        Column(
            "dataset_version_id",
            String(36),
            ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        ),
        Column("feature_list", JSON, nullable=False),
        Column("hyperparameters", JSON, nullable=False),
        Column("artifact_path", String(512)),
        Column("status", String(32), nullable=False, server_default="ready"),
        Column("trained_at", DateTime(timezone=True)),
        *_ts(),
    )

    op.create_table(
        "model_metrics",
        Column("id", String(36), primary_key=True),
        Column(
            "model_version_id",
            String(36),
            ForeignKey("model_versions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("scope", String(64), nullable=False, server_default="overall"),
        Column("name", String(64), nullable=False),
        Column("value", Float, nullable=False),
        Column("extra", JSON, nullable=False),
        *_ts(),
    )

    op.create_table(
        "model_cards",
        Column("id", String(36), primary_key=True),
        Column(
            "model_version_id",
            String(36),
            ForeignKey("model_versions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
            index=True,
        ),
        Column("purpose", Text, nullable=False),
        Column("inputs", JSON, nullable=False),
        Column("outputs", JSON, nullable=False),
        Column("assumptions", JSON, nullable=False),
        Column("limitations", JSON, nullable=False),
        Column("ethical_considerations", JSON, nullable=False),
        Column("performance_summary", JSON, nullable=False),
        Column("training_data", Text, nullable=False, server_default=""),
        Column("owner", String(160), server_default=""),
        Column("reviewers", JSON, nullable=False),
        *_ts(),
    )

    op.create_table(
        "governance_reviews",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column(
            "model_version_id",
            String(36),
            ForeignKey("model_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        Column("reviewer", String(160), nullable=False),
        Column("status", String(32), nullable=False, server_default="in_review"),
        Column("recommendation", String(32), nullable=False, server_default="hold"),
        Column("summary", Text, nullable=False),
        Column("findings", JSON, nullable=False),
        Column("reviewed_at", DateTime(timezone=True)),
        *_ts(),
    )

    op.create_table(
        "monitoring_rules",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("metric", String(80), nullable=False),
        Column("comparator", String(8), nullable=False, server_default=">"),
        Column("threshold", Float, nullable=False),
        Column("severity", String(16), nullable=False, server_default="warn"),
        Column("owner", String(160)),
        Column("is_active", Boolean, nullable=False, server_default="1"),
        *_ts(),
    )

    op.create_table(
        "monitoring_runs",
        Column("id", String(36), primary_key=True),
        Column(
            "rule_id",
            String(36),
            ForeignKey("monitoring_rules.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("observed_value", Float, nullable=False),
        Column("status", String(16), nullable=False, server_default="ok"),
        Column("notes", Text),
        Column("observed_at", DateTime(timezone=True), nullable=False),
        *_ts(),
    )

    op.create_table(
        "initiatives",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("status", String(32), nullable=False, server_default="proposed"),
        Column("impact", Float),
        Column("effort", Float),
        Column("cost", Float),
        Column("timeline_weeks", Integer),
        Column("owner", String(160)),
        Column("evidence", JSON, nullable=False),
        *_ts(),
    )

    op.create_table(
        "rollout_plans",
        Column("id", String(36), primary_key=True),
        Column(
            "initiative_id",
            String(36),
            ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("phase", Integer, nullable=False, server_default="1"),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("start_on", Date),
        Column("end_on", Date),
        Column("status", String(32), nullable=False, server_default="planned"),
        Column("checkpoints", JSON, nullable=False),
        *_ts(),
    )

    op.create_table(
        "success_metrics",
        Column("id", String(36), primary_key=True),
        Column(
            "initiative_id",
            String(36),
            ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("name", String(160), nullable=False),
        Column("description", Text),
        Column("baseline", Float),
        Column("target", Float),
        Column("unit", String(32), server_default="pct"),
        Column("owner", String(160)),
        *_ts(),
    )

    op.create_table(
        "decisions",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("initiative_id", String(36), ForeignKey("initiatives.id", ondelete="SET NULL")),
        Column("title", String(200), nullable=False),
        Column("rationale", Text, nullable=False),
        Column("status", String(32), nullable=False, server_default="draft"),
        Column("decided_by", String(160)),
        Column("decided_on", Date),
        Column("evidence", JSON, nullable=False),
        Column("outcome", Text),
        *_ts(),
    )

    op.create_table(
        "decision_notes",
        Column("id", String(36), primary_key=True),
        Column(
            "decision_id",
            String(36),
            ForeignKey("decisions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        Column("author", String(160), nullable=False),
        Column("body", Text, nullable=False),
        *_ts(),
    )

    op.create_table(
        "audit_events",
        Column("id", String(36), primary_key=True),
        Column(
            "workspace_id",
            String(36),
            ForeignKey("workspaces.id", ondelete="SET NULL"),
            index=True,
        ),
        Column("actor", String(160), nullable=False),
        Column("action", String(80), nullable=False),
        Column("entity_type", String(64), nullable=False),
        Column("entity_id", String(64)),
        Column("payload", JSON, nullable=False),
        *_ts(),
    )


def downgrade() -> None:
    for table in [
        "audit_events",
        "decision_notes",
        "decisions",
        "success_metrics",
        "rollout_plans",
        "initiatives",
        "monitoring_runs",
        "monitoring_rules",
        "governance_reviews",
        "model_cards",
        "model_metrics",
        "model_versions",
        "models",
        "forecast_runs",
        "forecasts",
        "scenarios",
        "segments",
        "data_quality_runs",
        "dataset_versions",
        "datasets",
        "workspace_members",
        "workspaces",
        "users",
    ]:
        op.drop_table(table)
