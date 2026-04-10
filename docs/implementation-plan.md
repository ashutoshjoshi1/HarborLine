# HarborLine — Implementation Plan

HarborLine is a forecasting, model review, governance, and decision-support
workbench for risk-oriented portfolio teams. It is intentionally positioned as
an internal operating system for analysts, operators, and executives — not as
an "AI assistant" product. The language throughout the system is grounded:
forecasts, scenarios, segments, reviews, governance, model cards, monitoring,
decision log, rollout plan.

## 1. Product shape

HarborLine supports the following high-level workflows end to end:

1. Sign in and open a portfolio workspace.
2. Import portfolio datasets (CSV) and validate / profile them.
3. Review segment-level portfolio health.
4. Train baseline and challenger models (forecasting + risk classification).
5. Compare models, read model cards, and record governance reviews.
6. Define scenarios and compare base / adverse / optimistic trajectories.
7. Configure monitoring rules and review monitoring run history.
8. Draft rollout initiatives, success metrics, and decision log entries.
9. Produce an executive summary for leadership review.

## 2. Repository layout

```
HarborLine/
├── apps/
│   ├── api/                FastAPI service, SQLAlchemy models, Alembic, ML
│   └── web/                Next.js 14 App Router frontend
├── packages/
│   └── sample-data/        Synthetic portfolio seed data + generator
├── docs/                   Architecture, governance, monitoring, setup guides
├── infra/
│   └── docker/             Dockerfiles per service
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

A monorepo keeps the backend, frontend, and sample data coherent and
deployable as a single stack.

## 3. Backend architecture (apps/api)

* **Framework:** FastAPI with versioned routers under `/api/v1`.
* **Persistence:** PostgreSQL via SQLAlchemy 2.x ORM.
* **Migrations:** Alembic, with one initial migration that creates the full
  schema so local bootstrap stays one-command.
* **Background jobs:** Dramatiq + Redis for forecast runs, model training,
  monitoring evaluations, and data-quality pipelines. In local dev the
  pipelines can also run inline (synchronous fallback) so the stack works
  without a worker container if needed.
* **ML stack:** pandas, numpy, scikit-learn, statsmodels, and a lightweight
  internal model registry (stored directly in Postgres + filesystem artifacts
  under `storage/`). We intentionally avoid MLflow to keep the stack
  self-contained for reviewers.
* **Validation:** Pydantic v2 for request/response contracts. Custom data
  quality checks produce a `data_quality_runs` record with per-check results.
* **Auth:** Local dev account with signed JWT sessions. Role-aware boundaries
  are scaffolded (`analyst`, `reviewer`, `executive`) and enforced via FastAPI
  dependency injection.
* **Audit:** every state transition writes an `audit_events` row.

### Domain model (key tables)

`users`, `workspaces`, `workspace_members`,
`datasets`, `dataset_versions`, `dataset_rows`, `data_quality_runs`,
`segments`,
`scenarios`, `scenario_assumptions`,
`forecasts`, `forecast_runs`, `forecast_points`,
`models`, `model_versions`, `model_metrics`, `model_cards`,
`monitoring_rules`, `monitoring_runs`,
`governance_reviews`,
`initiatives`, `rollout_plans`, `success_metrics`,
`decisions`, `decision_notes`,
`audit_events`.

### API surface (versioned under `/api/v1`)

* `auth/login`, `auth/me`
* `workspaces` CRUD
* `datasets` upload / list / detail / profile / quality
* `segments` list / detail
* `forecasts` list / run / detail
* `scenarios` CRUD, compare
* `models` list / train / detail / compare
* `governance/reviews` CRUD, timeline
* `monitoring/rules`, `monitoring/runs`
* `initiatives`, `rollouts`, `success-metrics`
* `decisions` CRUD, timeline
* `executive-summary/{workspace_id}`
* `settings`

All responses use a consistent envelope `{ data, error, meta }` with paginated
metadata where relevant.

## 4. Frontend architecture (apps/web)

* **Framework:** Next.js 14 App Router with TypeScript.
* **Styling:** Tailwind CSS with a neutral, disciplined palette configured
  through design tokens in `styles/tokens.css`. Components use shadcn/ui as a
  base layer — every component is restyled to feel editorial and calm, not
  template-default.
* **Charts:** Recharts wrapped in internal components so every chart inherits
  the HarborLine palette and typography.
* **State:** server-state through React Server Components + the typed
  API client in `lib/api.ts`. Client state only where interactive (scenario
  sliders, comparison toggles). URL holds filter / sort / segment state so
  pages are shareable.
* **Pages:**
  * `/login`
  * `/workspaces`
  * `/workspaces/[id]` — portfolio overview
  * `/workspaces/[id]/datasets`
  * `/workspaces/[id]/datasets/[datasetId]`
  * `/workspaces/[id]/quality`
  * `/workspaces/[id]/forecasts`
  * `/workspaces/[id]/scenarios`
  * `/workspaces/[id]/models`
  * `/workspaces/[id]/models/[modelId]`
  * `/workspaces/[id]/models/compare`
  * `/workspaces/[id]/governance`
  * `/workspaces/[id]/monitoring`
  * `/workspaces/[id]/executive`
  * `/workspaces/[id]/decisions`
  * `/workspaces/[id]/settings`

All pages implement empty / loading / error states and are keyboard navigable.

## 5. Forecasting and risk modeling

**Forecasting (baseline):** seasonal-naive monthly forecast per segment with an
analytic confidence band derived from the holdout residual distribution.

**Forecasting (challenger):** ordinary-least-squares trend + seasonal dummies
from statsmodels. The two forecasters share a common interface and are
evaluated on the same holdout window so the comparison view is honest.

**Risk classification:** scikit-learn `LogisticRegression` as baseline and
`GradientBoostingClassifier` as challenger. Both produce ROC-AUC, precision,
recall, F1, confusion matrix, threshold sweep, segment breakdown, and feature
importances. Artifacts are persisted to `storage/models/{model_version_id}/`.

All training is deterministic (seeded) so reviewers can reproduce numbers.

## 6. Governance, monitoring, scenarios, decisions

These are not afterthoughts — they are full tables with real UI:

* **Governance:** reviewers can open a model, read the card, view metrics,
  compare against a reference, leave a review note, and mark a recommendation
  status. A timeline view shows every review across versions.
* **Monitoring:** rules describe what is being watched (PSI, KS, null rate,
  metric breach). Runs evaluate rules against the latest dataset version and
  record breach counts.
* **Scenarios:** named scenarios store assumption deltas (growth, loss,
  severity multipliers). Forecasts can be re-projected under a scenario for
  comparison. Three seeded scenarios — base, adverse, optimistic — exist out of
  the box.
* **Decisions:** the decision log captures rationale, linked evidence (models,
  forecasts, scenarios), owner, rollout phases, and follow-up checkpoints.

## 7. Executive summary

A single page that composes data from every other subsystem: current portfolio
health, forecast outlook, scenario comparison, top risks, top opportunities,
model recommendation, rollout readiness, proposed success metrics, monitoring
plan summary, decision rationale. Export-friendly layout.

## 8. Testing strategy

* **Backend:** `pytest` + `httpx` async client. Coverage target 80% for the
  services layer, with contract tests for every v1 endpoint and unit tests for
  forecasting, risk, and data-quality modules.
* **Frontend:** `vitest` for lib utilities + key components.
* **E2E:** a Playwright spec that signs in, opens the seeded workspace, runs a
  forecast, compares models, and drafts a decision.

## 9. Dev experience

* `make up` → docker-compose stack.
* `make seed` → creates dev user, workspace, datasets, forecasts, models,
  governance reviews, monitoring runs, decisions.
* `make fmt` / `make lint` / `make test`.
* `.env.example` contains every knob the system reads.

## 10. Milestones

1. Monorepo scaffold, tooling, docker-compose, docs skeleton.
2. Backend schema + migrations + auth + workspace + dataset upload.
3. Data validation & profiling + segment views.
4. Forecasting engine + forecast runs + comparison.
5. Risk modeling engine + model registry + model cards + comparison.
6. Governance + monitoring + scenarios.
7. Decisions, rollouts, executive summary.
8. Frontend pages with polished design system + charts.
9. Seed data generator and sample workspace.
10. Tests, docs, deploy notes, final polish.

## 11. Assumptions

* Portfolio data is monthly, with a `segment` dimension and at least the
  fields `period`, `segment`, `accounts`, `balance`, `delinquent_balance`,
  `losses`, `recoveries`, `new_accounts`. The CSV ingestion layer normalizes
  anything close to this shape and rejects the rest with clear errors.
* The risk-classification dataset is account-level with a binary
  `is_delinquent` label and engineered tenure / utilization / income features.
  The seed generator produces both shapes.
* Single-tenant deployment; workspaces scope data but not secrets.
* Deployment target is AWS-compatible container infrastructure (ECS/Fargate or
  Kubernetes). Local-first is the primary optimization; cloud notes live in
  `docs/deployment.md`.
* MLflow is deliberately excluded — the internal registry keeps the stack
  focused and reviewable. This tradeoff is revisited in
  `docs/tradeoffs.md`.
