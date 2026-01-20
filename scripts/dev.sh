#!/usr/bin/env bash
# PodForger Development Helper Script
# Simplifies common development operations

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$PROJECT_ROOT/docker-compose.dev.yml"

cd "$PROJECT_ROOT"

show_usage() {
    echo "PodForger Development Helper"
    echo ""
    echo "Usage: $0 <command> [options]"
    echo ""
    echo "Commands:"
    echo "  start                 Start all services"
    echo "  stop                  Stop all services"
    echo "  restart [service]     Restart service (or all if not specified)"
    echo "  logs [service]        View logs (follow mode)"
    echo "  status               Show running services"
    echo "  clean-frontend       Clean and rebuild frontend"
    echo "  clean-volumes        Remove all volumes (WARNING: data loss)"
    echo "  shell <service>      Open shell in service container"
    echo "  rebuild [service]    Rebuild and restart service"
    echo "  scale <service> <n>  Scale service to n instances (e.g., scale chatterbox-turbo 2)"
    echo ""
    echo "Examples:"
    echo "  $0 start"
    echo "  $0 logs frontend"
    echo "  $0 restart api"
    echo "  $0 shell api"
    echo "  $0 scale chatterbox-turbo 2"
}

ensure_network() {
    if ! docker network inspect podforger-network >/dev/null 2>&1; then
        echo "Creating podforger-network..."
        docker network create podforger-network
    fi
}

case "$1" in
    start)
        ensure_network
        echo "🚀 Starting PodForger development environment..."
        docker-compose -f "$COMPOSE_FILE" up -d
        echo ""
        echo "✅ PodForger started successfully!"
        echo ""
        echo "📍 Access Points:"
        echo "   Frontend:  http://localhost:3000"
        echo "   Backend:   http://localhost:8000"
        echo "   API Docs:  http://localhost:8000/docs"
        echo "   Dozzle:    http://localhost:8888 (logs viewer)"
        echo "   Langfuse:  http://localhost:3001 (LLM observability)"
        echo "   MinIO:     http://localhost:9001 (storage console)"
        echo ""
        echo "💡 View logs: $0 logs"
        echo "💡 Stop all:  $0 stop"
        ;;

    stop)
        echo "🛑 Stopping PodForger services..."
        docker-compose -f "$COMPOSE_FILE" down
        echo "✅ All services stopped"
        ;;

    restart)
        if [ -n "$2" ]; then
            echo "🔄 Restarting $2..."
            docker-compose -f "$COMPOSE_FILE" restart "$2"
            echo "✅ $2 restarted"
        else
            echo "🔄 Restarting all services..."
            docker-compose -f "$COMPOSE_FILE" restart
            echo "✅ All services restarted"
        fi
        ;;

    logs)
        if [ -n "$2" ]; then
            echo "📋 Viewing logs for $2 (Ctrl+C to exit)..."
            docker-compose -f "$COMPOSE_FILE" logs -f "$2"
        else
            echo "📋 Viewing all logs (Ctrl+C to exit)..."
            docker-compose -f "$COMPOSE_FILE" logs -f
        fi
        ;;

    status)
        echo "📊 PodForger Service Status:"
        docker-compose -f "$COMPOSE_FILE" ps
        ;;

    clean-frontend)
        echo "🧹 Cleaning frontend volumes..."
        docker-compose -f "$COMPOSE_FILE" down frontend
        docker volume rm frontend_node_modules frontend_next 2>/dev/null || true
        echo "🔨 Rebuilding frontend..."
        docker-compose -f "$COMPOSE_FILE" up -d --build frontend
        echo "✅ Frontend cleaned and rebuilt"
        ;;

    clean-volumes)
        echo "⚠️  WARNING: This will delete all Docker volumes (databases, caches, etc.)"
        read -p "Are you sure? (yes/no): " confirm
        if [ "$confirm" = "yes" ]; then
            echo "🛑 Stopping all services..."
            docker-compose -f "$COMPOSE_FILE" down
            echo "🧹 Removing volumes..."
            docker-compose -f "$COMPOSE_FILE" down -v
            echo "✅ All volumes removed"
            echo "💡 Run '$0 start' to recreate everything"
        else
            echo "❌ Cancelled"
        fi
        ;;

    shell)
        if [ -z "$2" ]; then
            echo "❌ Error: Service name required"
            echo "Usage: $0 shell <service>"
            echo "Available services: frontend, api, worker, scheduler, tts-api, tts-worker"
            exit 1
        fi
        echo "🐚 Opening shell in $2..."
        docker-compose -f "$COMPOSE_FILE" exec "$2" sh
        ;;

    rebuild)
        if [ -n "$2" ]; then
            echo "🔨 Rebuilding $2..."
            docker-compose -f "$COMPOSE_FILE" up -d --build "$2"
            echo "✅ $2 rebuilt and started"
        else
            echo "🔨 Rebuilding all services..."
            docker-compose -f "$COMPOSE_FILE" up -d --build
            echo "✅ All services rebuilt and started"
        fi
        ;;

    scale)
        if [ -z "$2" ] || [ -z "$3" ]; then
            echo "❌ Error: Service name and instance count required"
            echo "Usage: $0 scale <service> <count>"
            echo "Example: $0 scale chatterbox-turbo 2"
            exit 1
        fi
        SERVICE="$2"
        COUNT="$3"
        echo "📈 Scaling $SERVICE to $COUNT instance(s)..."
        docker-compose -f "$COMPOSE_FILE" up -d --scale "$SERVICE=$COUNT"
        echo "✅ $SERVICE scaled to $COUNT instance(s)"
        echo ""
        echo "📊 Current status:"
        docker-compose -f "$COMPOSE_FILE" ps "$SERVICE"
        ;;

    help|--help|-h)
        show_usage
        ;;

    *)
        echo "❌ Error: Unknown command '$1'"
        echo ""
        show_usage
        exit 1
        ;;
esac
