.PHONY: help build run up down restart logs seed test clean certs

# Default target
help: ## Show this help
	@echo "Demo Log Management System"
	@echo "=========================="
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ─── Setup ─────────────────────────────────────────────────

certs: ## Generate self-signed TLS certificates
	@python -c "import os; os.makedirs('./nginx/certs', exist_ok=True)"
	@openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
		-keyout ./nginx/certs/server.key \
		-out ./nginx/certs/server.crt \
		-subj "/C=US/ST=Demo/L=Demo/O=LogManagement/CN=localhost" \
		2>/dev/null
	@echo "✅ Self-signed certificates generated in ./nginx/certs/"

env: ## Copy .env.example to .env (if .env doesn't exist)
	@python -c "import os, shutil; shutil.copy('.env.example', '.env') if not os.path.exists('.env') else None"
	@echo "✅ .env file ready"

# ─── Docker ────────────────────────────────────────────────

build: ## Build all Docker images
	docker compose build --no-cache --pull

run: env ## Start all services (build + detached)
	docker compose build --no-cache --pull && docker compose up -d
	@echo ""
	@echo "✅ System is starting..."
	@echo "   Dashboard:  https://localhost"
	@echo "   API Root:   https://localhost/api/"
	@echo "   API Docs:   https://localhost/api/docs"
	@echo "   Syslog:     localhost:514 (UDP/TCP)"

up: run ## Alias for run

down: ## Stop all services
	docker compose down

restart: down up ## Restart all services

logs: ## Tail logs from all services
	docker compose logs -f --tail=100

logs-backend: ## Tail backend logs only
	docker compose logs -f --tail=100 backend

logs-ingest: ## Tail ingest logs only
	docker compose logs -f --tail=100 ingest

# ─── Data ──────────────────────────────────────────────────

seed: ## Send sample log data through all ingestion paths
	@echo "📤 Sending sample syslog messages..."
	@bash samples/send_syslog.sh || true
	@echo ""
	@echo "📤 Posting sample JSON logs via API..."
	@python samples/post_logs.py || true
	@echo ""
	@echo "✅ Sample data sent"

simulate: ## Start continuous log traffic simulator
	python tests/samples/simulate_traffic.py

# ─── Tests ─────────────────────────────────────────────────

test: ## Run all tests
	cd backend && python -m pytest ../tests/ -v

test-api: ## Run API integration tests only
	cd backend && python -m pytest ../tests/ -v -k "test_ingest or test_search"

test-auth: ## Run auth tests only
	cd backend && python -m pytest ../tests/ -v -k "test_auth"

# ─── Maintenance ───────────────────────────────────────────

clean: ## Remove all containers, images, volumes, and generated files
	@python -c "import shutil; shutil.rmtree('./nginx/certs', ignore_errors=True)"
	docker compose down --rmi all -v --remove-orphans && docker system prune -a --volumes -f
	@echo "✅ Cleaned up"

status: ## Show status of all services
	docker compose ps
