# HarborLine

HarborLine is a forecasting, model review, governance, and decision-support
workbench for risk-oriented portfolio teams. It is designed to feel like a
disciplined internal operating system for analysts, operators, and
executives — not a chatbot, not an "AI assistant", not a glossy prediction
demo.

The product supports:

- portfolio workspaces with dataset ingestion and validation
- segment-level portfolio health summaries
- monthly forecasts with baseline and challenger models
- scenario planning (base / adverse / optimistic)
- supervised risk classification with model comparison
- model cards and a governance review timeline
- monitoring rules, runs, and alert scaffolding
- decision log, rollout plans, and success metrics
- an executive summary composed from every subsystem

## Repository layout

```
apps/
  api/         FastAPI service, SQLAlchemy models, Alembic, ML engines
  web/         Next.js 14 App Router frontend
packages/
  sample-data/ Seed portfolio + risk datasets and the generator script
docs/          Architecture, governance, monitoring, deployment guides
infra/docker/  Production-oriented Dockerfiles
docker-compose.yml
```

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

That starts Postgres, Redis, the FastAPI backend (with Alembic auto-migrate
on boot), the Dramatiq worker, and the Next.js frontend.

- Web UI:  <http://localhost:3000>
- API:     <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

After the first boot, seed a sample workspace:

```bash
docker compose exec api python -m harborline.scripts.seed
```

Sign in as `analyst@harborline.local` with password `harborline`.

## Quick start (local, without Docker)

```bash
# backend
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
export HARBORLINE_DATABASE_URL=sqlite:///./harborline.db
alembic upgrade head
python -m harborline.scripts.seed
uvicorn harborline.main:app --reload

# frontend, new terminal
cd apps/web
npm install
npm run dev
```

Visit <http://localhost:3000>.

## Documentation

- [Implementation plan](docs/implementation-plan.md)
- [Architecture](docs/architecture.md)
- [Local setup](docs/local-setup.md)
- [Sample data](docs/sample-data.md)
- [Modeling guide](docs/modeling.md)
- [Governance guide](docs/governance.md)
- [Monitoring guide](docs/monitoring.md)
- [Deployment](docs/deployment.md)
- [Tradeoffs and assumptions](docs/tradeoffs.md)
