.PHONY: all help env certs build up run down restart logs seed test status clean

# Default target runs everything in one shot
all: env certs run ## Setup env, generate certs, build & start all services

help: ## Show available commands
	@echo "Demo Log Management System"
	@echo "=========================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

# ─── Setup ─────────────────────────────────────────────────

env: ## Copy .env.example to .env (if not exists)
	@uv run python -c "import os, shutil; shutil.copy('.env.example', '.env') if not os.path.exists('.env') else None"
	@echo "✅ .env file ready"

certs: ## Generate self-signed TLS certificates
	@uv run python -c "import os; os.makedirs('./nginx/certs', exist_ok=True)"
	@openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
		-keyout ./nginx/certs/server.key \
		-out ./nginx/certs/server.crt \
		-subj "/C=US/ST=Demo/L=Demo/O=LogManagement/CN=localhost" \
		2>/dev/null || true
	@echo "✅ TLS certificates ready in ./nginx/certs/"

# ─── Docker ────────────────────────────────────────────────

build: ## Build all Docker images
	docker compose build --no-cache --pull

run: ## Start all services (build + detached)
	docker compose up -d --build
	@echo ""
	@echo "✅ System is running:"
	@echo "   Dashboard:  https://localhost"
	@echo "   API Root:   https://localhost/api/"
	@echo "   API Docs:   https://localhost/api/docs"
	@echo "   Syslog:     localhost:514 (UDP/TCP)"

up: run ## Alias for run

down: ## Stop all services
	docker compose down

restart: down run ## Restart all services

logs: ## Tail logs from all services
	docker compose logs -f --tail=100

# ─── Data & Tests ──────────────────────────────────────────

seed: ## Send sample syslog & API logs
	@echo "📤 Sending sample syslog messages..."
	@bash samples/send_syslog.sh || true
	@echo "📤 Posting sample JSON logs via API..."
	@uv run python samples/post_logs.py || true
	@echo "✅ Sample data sent"

test: ## Run unit tests via uv
	cd backend && uv run pytest ../tests/ -v

# ─── Maintenance ───────────────────────────────────────────

status: ## Show status of all services
	docker compose ps

clean: ## Remove containers, images, volumes, and certificates
	@uv run python -c "import shutil; shutil.rmtree('./nginx/certs', ignore_errors=True)"
	docker compose down --rmi all -v --remove-orphans && docker system prune -a --volumes -f
	@echo "✅ Cleaned up"
