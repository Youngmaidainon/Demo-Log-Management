#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# Demo Log Management System — CLI Helper Script (run.sh)
# ─────────────────────────────────────────────────────────────

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

show_help() {
    echo "Demo Log Management System"
    echo "=========================="
    echo "Usage: ./run.sh [command]"
    echo ""
    echo "Commands:"
    echo "  env          Copy .env.example to .env if not exists"
    echo "  certs        Generate self-signed TLS certificates in ./nginx/certs"
    echo "  build        Build all Docker images"
    echo "  run | up     Start all services (build + detached)"
    echo "  down         Stop all services"
    echo "  restart      Restart all services"
    echo "  logs         Tail logs from all services"
    echo "  logs-backend Tail backend logs only"
    echo "  logs-ingest  Tail ingest logs only"
    echo "  seed         Send sample log data through all ingestion paths"
    echo "  simulate     Start continuous log traffic simulator"
    echo "  test         Run all integration tests"
    echo "  status       Show status of all services"
    echo "  clean        Remove all containers, images, volumes, and certs"
    echo ""
}

generate_certs() {
    mkdir -p ./nginx/certs
    if [ ! -f ./nginx/certs/server.key ] || [ ! -f ./nginx/certs/server.crt ]; then
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout ./nginx/certs/server.key \
            -out ./nginx/certs/server.crt \
            -subj "/C=US/ST=Demo/L=Demo/O=LogManagement/CN=localhost" 2>/dev/null
        echo "✅ Self-signed certificates generated in ./nginx/certs/"
    else
        echo "✅ Certificates already exist in ./nginx/certs/"
    fi
}

setup_env() {
    if [ ! -f .env ]; then
        cp .env.example .env
        echo "✅ .env file created from .env.example"
    else
        echo "✅ .env file already exists"
    fi
}

case "$1" in
    env)
        setup_env
        ;;
    certs)
        generate_certs
        ;;
    build)
        docker compose build --no-cache --pull
        ;;
    run|up)
        setup_env
        generate_certs
        docker compose build --no-cache --pull && docker compose up -d
        echo ""
        echo "✅ System is starting..."
        echo "   Dashboard:  https://localhost"
        echo "   API Root:   https://localhost/api/"
        echo "   API Docs:   https://localhost/api/docs"
        echo "   Syslog:     localhost:514 (UDP/TCP)"
        ;;
    down)
        docker compose down
        ;;
    restart)
        docker compose down
        docker compose up -d
        ;;
    logs)
        docker compose logs -f --tail=100
        ;;
    logs-backend)
        docker compose logs -f --tail=100 backend
        ;;
    logs-ingest)
        docker compose logs -f --tail=100 vector
        ;;
    seed)
        echo "📤 Sending sample syslog messages..."
        bash samples/send_syslog.sh || true
        echo ""
        echo "📤 Posting sample JSON logs via API..."
        python samples/post_logs.py || python3 samples/post_logs.py || true
        echo ""
        echo "✅ Sample data sent"
        ;;
    simulate)
        python tests/samples/simulate_traffic.py || python3 tests/samples/simulate_traffic.py
        ;;
    test)
        cd backend && python -m pytest ../tests/ -v
        ;;
    status)
        docker compose ps
        ;;
    clean)
        rm -rf ./nginx/certs
        docker compose down --rmi all -v --remove-orphans && docker system prune -a --volumes -f
        echo "✅ Cleaned up"
        ;;
    *)
        show_help
        ;;
esac
