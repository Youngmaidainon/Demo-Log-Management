#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# Demo Log Management System — CLI Helper Script (run.sh)
# ─────────────────────────────────────────────────────────────

set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

setup_env() {
    if [ ! -f .env ]; then
        cp .env.example .env
        echo "✅ .env file created from .env.example"
    else
        echo "✅ .env file already exists"
    fi
}

generate_certs() {
    mkdir -p ./nginx/certs
    if [ ! -f ./nginx/certs/server.key ] || [ ! -f ./nginx/certs/server.crt ]; then
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout ./nginx/certs/server.key \
            -out ./nginx/certs/server.crt \
            -subj "/C=US/ST=Demo/L=Demo/O=LogManagement/CN=localhost" 2>/dev/null || true
        echo "✅ TLS certificates generated in ./nginx/certs/"
    else
        echo "✅ TLS certificates already exist in ./nginx/certs/"
    fi
}

show_help() {
    echo "Demo Log Management System"
    echo "=========================="
    echo "Usage: ./run.sh [command]"
    echo ""
    echo "Commands:"
    echo "  all | run    Setup env, certs, build & start all services (Default)"
    echo "  down         Stop all services"
    echo "  restart      Restart all services"
    echo "  logs         Tail logs from all services"
    echo "  seed         Send sample syslog and API logs"
    echo "  test         Run unit tests via uv"
    echo "  status       Show status of all services"
    echo "  clean        Remove containers, images, volumes, and certs"
    echo "  help         Show this help message"
    echo ""
}

case "${1:-all}" in
    all|run|up)
        setup_env
        generate_certs
        docker compose up -d --build
        echo ""
        echo "✅ System is running:"
        echo "   Dashboard:  https://localhost"
        echo "   API Root:   https://localhost/api/"
        echo "   API Docs:   https://localhost/api/docs"
        echo "   Syslog:     localhost:514 (UDP/TCP)"
        ;;
    env)
        setup_env
        ;;
    certs)
        generate_certs
        ;;
    build)
        docker compose build --no-cache --pull
        ;;
    down)
        docker compose down
        ;;
    restart)
        docker compose down
        docker compose up -d --build
        ;;
    logs)
        docker compose logs -f --tail=100
        ;;
    seed)
        echo "📤 Sending sample syslog messages..."
        bash samples/send_syslog.sh || true
        echo "📤 Posting sample JSON logs via API..."
        uv run python samples/post_logs.py || python samples/post_logs.py || true
        echo "✅ Sample data sent"
        ;;
    test)
        cd backend && uv run pytest ../tests/ -v
        ;;
    status)
        docker compose ps
        ;;
    clean)
        rm -rf ./nginx/certs
        docker compose down --rmi all -v --remove-orphans && docker system prune -a --volumes -f
        echo "✅ Cleaned up"
        ;;
    help|-h|--help)
        show_help
        ;;
    *)
        echo "Unknown command: $1"
        show_help
        exit 1
        ;;
esac
