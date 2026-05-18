.PHONY: help dev up down logs migrate seed test

help: ## Show this help
	@echo "Usage: make [target]"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ── Docker ──

up: ## Start all services
	docker compose up -d

down: ## Stop all services
	docker compose down

logs: ## Tail logs
	docker compose logs -f backend

# ── Backend ──

dev: ## Run backend locally (without Docker)
	cd backend && uvicorn app.main:app --reload --port 8000

migrate: ## Run database migrations
	cd backend && alembic -c alembic.ini upgrade head

makemigration: ## Create a new migration
	cd backend && alembic -c alembic.ini revision --autogenerate -m "$(msg)"

seed: ## Seed database with roles and test users
	cd backend && python -m scripts.seed

# ── Frontend ──

frontend: ## Run frontend dev server
	cd frontend && npm run dev

# ── Testing ──

test: ## Run backend tests
	cd backend && pytest tests/ -v

install: ## Install backend dependencies
	cd backend && pip install -r requirements.txt

install-frontend: ## Install frontend dependencies
	cd frontend && npm install
