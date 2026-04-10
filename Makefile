.PHONY: help up down logs seed api web test fmt lint

help:
	@echo "HarborLine targets:"
	@echo "  up     - docker compose up --build"
	@echo "  down   - docker compose down -v"
	@echo "  logs   - tail stack logs"
	@echo "  seed   - run the sample-data seed script inside the api container"
	@echo "  api    - run the backend locally (uvicorn)"
	@echo "  web    - run the frontend locally (next dev)"
	@echo "  test   - run backend + frontend tests"
	@echo "  fmt    - format backend (ruff) and frontend (prettier)"
	@echo "  lint   - lint backend (ruff) and frontend (eslint)"

up:
	docker compose up --build

down:
	docker compose down -v

logs:
	docker compose logs -f

seed:
	docker compose exec api python -m harborline.scripts.seed

api:
	cd apps/api && uvicorn harborline.main:app --reload --port 8000

web:
	cd apps/web && npm run dev

test:
	cd apps/api && pytest -q
	cd apps/web && npm run test --silent

fmt:
	cd apps/api && ruff format .
	cd apps/web && npx prettier --write .

lint:
	cd apps/api && ruff check .
	cd apps/web && npm run lint
