#!/bin/bash

# PodForger Development Environment Manager
# Quick commands for managing the development environment

set -e

# Detect and set Docker socket for WSL
if grep -qi microsoft /proc/version 2>/dev/null; then
    # Running in WSL
    if [ -S "/mnt/wsl/shared-docker-desktop/docker.sock" ]; then
        export DOCKER_HOST=unix:///mnt/wsl/shared-docker-desktop/docker.sock
    elif [ -S "/var/run/docker-desktop/docker.sock" ]; then
        export DOCKER_HOST=unix:///var/run/docker-desktop/docker.sock
    fi
fi

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

COMPOSE_FILE="docker-compose.dev.yml"

# Print colored message
print_info() {
    echo -e "${BLUE}ℹ ${1}${NC}"
}

print_success() {
    echo -e "${GREEN}✓ ${1}${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ ${1}${NC}"
}

print_error() {
    echo -e "${RED}✗ ${1}${NC}"
}

# Show usage
usage() {
    cat << EOF
PodForger Development Environment Manager

Usage: ./dev.sh [command]

Commands:
    start           Start all services
    stop            Stop all services
    restart         Restart all services
    logs [service]  View logs (all or specific service)
    ps              Show running containers
    health          Check health of all services
    shell [service] Open shell in service container
    test            Run all tests
    migrate         Run database migrations
    seed            Load seed data
    clean           Stop and remove all containers and volumes
    rebuild         Rebuild and restart all services
    scale [n]       Scale TTS workers (chatterbox-turbo) to n instances (default: 2)
    restart-scaled [n]  Restart all services with n TTS workers (default: 2)
    help            Show this help message

Examples:
    ./dev.sh start              # Start everything
    ./dev.sh logs api           # View API logs
    ./dev.sh shell postgres     # Open PostgreSQL shell
    ./dev.sh test               # Run all tests
    ./dev.sh scale 2            # Run 2 TTS workers in parallel
    ./dev.sh restart-scaled 2   # Restart everything with 2 TTS workers

EOF
}

# Check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker Desktop."
        exit 1
    fi
}

# Start services
start_services() {
    print_info "Starting PodForger development environment..."
    check_docker

    docker-compose -f "$COMPOSE_FILE" up -d

    # Start Fish Speech TTS if available (standalone GPU service)
    if [ -f "tts_fish/docker-compose.yml" ]; then
        print_info "Starting Fish Speech TTS service..."
        (cd tts_fish && docker compose up -d)
        print_success "Fish Speech TTS started (port 8002)"
    fi

    print_success "Services started!"
    print_info "Waiting for services to become healthy..."

    sleep 5
    health_check

    print_info "\nAccess points:"
    print_info "  Frontend:    http://localhost:3000"
    print_info "  Backend API: http://localhost:8000/docs"
    print_info "  Fish Speech: http://localhost:8002/api/health"
    print_info "  Chatterbox:  http://localhost:8001/api/health"
    print_info "  MinIO:       http://localhost:9001 (minioadmin/minioadmin)"
    print_info "  Dozzle Logs: http://localhost:8888"
}

# Stop services
stop_services() {
    print_info "Stopping PodForger development environment..."

    # Stop Fish Speech TTS if running
    if [ -f "tts_fish/docker-compose.yml" ]; then
        print_info "Stopping Fish Speech TTS service..."
        (cd tts_fish && docker compose down)
    fi

    docker-compose -f "$COMPOSE_FILE" down
    print_success "Services stopped!"
}

# Restart services
restart_services() {
    print_info "Restarting PodForger development environment..."
    stop_services
    sleep 2
    start_services
}

# View logs
view_logs() {
    local service=$1

    if [ -z "$service" ]; then
        print_info "Viewing logs for all services (Ctrl+C to exit)..."
        docker-compose -f "$COMPOSE_FILE" logs -f
    else
        print_info "Viewing logs for $service (Ctrl+C to exit)..."
        docker-compose -f "$COMPOSE_FILE" logs -f "$service"
    fi
}

# Show running containers
show_containers() {
    print_info "PodForger containers:"
    docker-compose -f "$COMPOSE_FILE" ps
}

# Health check
health_check() {
    print_info "Checking service health..."

    services=("postgres" "api" "tts-api" "chatterbox" "frontend" "minio")

    for service in "${services[@]}"; do
        container_name="podforger-${service}"

        if docker ps --format '{{.Names}}' | grep -q "^${container_name}$"; then
            health=$(docker inspect --format='{{.State.Health.Status}}' "$container_name" 2>/dev/null || echo "no-healthcheck")

            if [ "$health" = "healthy" ]; then
                print_success "$service is healthy"
            elif [ "$health" = "no-healthcheck" ]; then
                if docker ps --filter "name=$container_name" --filter "status=running" --format '{{.Names}}' | grep -q "^${container_name}$"; then
                    print_success "$service is running (no healthcheck)"
                else
                    print_warning "$service is not running"
                fi
            else
                print_warning "$service is $health"
            fi
        else
            print_error "$service is not running"
        fi
    done

    # Check Fish Speech TTS (separate container, not podforger- prefix)
    if docker ps --format '{{.Names}}' | grep -q "^tts_fish$"; then
        health=$(docker inspect --format='{{.State.Health.Status}}' "tts_fish" 2>/dev/null || echo "no-healthcheck")
        if [ "$health" = "healthy" ]; then
            print_success "fish-speech is healthy (torch.compile enabled)"
        elif [ "$health" = "starting" ]; then
            print_warning "fish-speech is starting (torch.compile warmup may take a few minutes)"
        else
            print_warning "fish-speech is $health"
        fi
    else
        print_warning "fish-speech is not running (start with: cd tts_fish && docker compose up -d)"
    fi
}

# Open shell in container
open_shell() {
    local service=$1

    if [ -z "$service" ]; then
        print_error "Please specify a service: api, frontend, tts-api, postgres, etc."
        exit 1
    fi

    container_name="podforger-${service}"

    if ! docker ps --format '{{.Names}}' | grep -q "^${container_name}$"; then
        print_error "Service $service is not running"
        exit 1
    fi

    print_info "Opening shell in $service..."

    # Use appropriate shell based on service
    if [ "$service" = "postgres" ]; then
        docker exec -it "$container_name" psql -U podforger -d podforger
    elif [ "$service" = "postgres-test" ]; then
        docker exec -it "$container_name" psql -U podforger -d podforger_test
    else
        docker exec -it "$container_name" /bin/bash
    fi
}

# Run tests
run_tests() {
    print_info "Running backend tests..."

    if ! docker ps --format '{{.Names}}' | grep -q "^podforger-api$"; then
        print_error "API service is not running. Start services first: ./dev.sh start"
        exit 1
    fi

    print_info "Running pytest..."
    docker exec podforger-api pytest tests/ -v --cov=app --cov-report=term-missing

    print_info "\nRunning frontend tests..."
    cd frontend
    npm test
    cd ..

    print_success "All tests completed!"
}

# Run database migrations
run_migrations() {
    print_info "Running database migrations..."

    if ! docker ps --format '{{.Names}}' | grep -q "^podforger-api$"; then
        print_error "API service is not running. Start services first: ./dev.sh start"
        exit 1
    fi

    docker exec podforger-api alembic upgrade head
    print_success "Migrations completed!"
}

# Load seed data
load_seed_data() {
    print_info "Loading seed data..."

    if ! docker ps --format '{{.Names}}' | grep -q "^podforger-api$"; then
        print_error "API service is not running. Start services first: ./dev.sh start"
        exit 1
    fi

    docker exec podforger-api python -m app.db.seed_data
    print_success "Seed data loaded!"
}

# Clean everything
clean_all() {
    print_warning "This will stop all services and DELETE all data (database, volumes)."
    read -p "Are you sure? (yes/no): " confirm

    if [ "$confirm" != "yes" ]; then
        print_info "Cancelled."
        exit 0
    fi

    print_info "Cleaning up..."
    docker-compose -f "$COMPOSE_FILE" down -v

    print_success "All services and data removed!"
}

# Rebuild services
rebuild_services() {
    print_info "Rebuilding services..."
    docker-compose -f "$COMPOSE_FILE" build --no-cache

    print_info "Restarting services..."
    restart_services

    print_success "Rebuild complete!"
}

# Scale TTS workers
scale_tts() {
    local count=${1:-2}

    check_docker

    print_info "Scaling chatterbox-turbo to $count instance(s)..."
    docker-compose -f "$COMPOSE_FILE" up -d --scale chatterbox-turbo="$count"

    print_success "TTS workers scaled to $count instance(s)"
    print_info ""
    print_info "Running TTS containers:"
    docker-compose -f "$COMPOSE_FILE" ps chatterbox-turbo

    if [ "$count" -gt 1 ]; then
        print_warning ""
        print_warning "Note: Multiple TTS workers share the same GPU."
        print_warning "If you see CUDA OOM errors, scale back: ./dev.sh scale 1"
    fi
}

# Restart all services with scaled TTS workers
restart_scaled() {
    local count=${1:-2}

    print_info "Restarting PodForger with $count TTS worker(s)..."
    check_docker

    # Stop all services
    print_info "Stopping all services..."
    docker-compose -f "$COMPOSE_FILE" down

    # Stop Fish Speech TTS if running
    if [ -f "tts_fish/docker-compose.yml" ]; then
        (cd tts_fish && docker compose down 2>/dev/null || true)
    fi

    sleep 2

    # Start all services with scaled TTS
    print_info "Starting services with $count TTS worker(s)..."
    docker-compose -f "$COMPOSE_FILE" up -d --scale chatterbox-turbo="$count"

    # Start Fish Speech TTS if available
    if [ -f "tts_fish/docker-compose.yml" ]; then
        print_info "Starting Fish Speech TTS service..."
        (cd tts_fish && docker compose up -d)
    fi

    print_success "Services restarted with $count TTS worker(s)!"
    print_info ""
    print_info "Running TTS containers:"
    docker-compose -f "$COMPOSE_FILE" ps chatterbox-turbo

    if [ "$count" -gt 1 ]; then
        print_warning ""
        print_warning "Note: Multiple TTS workers share the same GPU."
        print_warning "If you see CUDA OOM errors, scale back: ./dev.sh scale 1"
    fi

    print_info "\nAccess points:"
    print_info "  Frontend:    http://localhost:3000"
    print_info "  Backend API: http://localhost:8000/docs"
}

# Main command router
case "${1:-help}" in
    start)
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        restart_services
        ;;
    logs)
        view_logs "$2"
        ;;
    ps)
        show_containers
        ;;
    health)
        health_check
        ;;
    shell)
        open_shell "$2"
        ;;
    test)
        run_tests
        ;;
    migrate)
        run_migrations
        ;;
    seed)
        load_seed_data
        ;;
    clean)
        clean_all
        ;;
    rebuild)
        rebuild_services
        ;;
    scale)
        scale_tts "$2"
        ;;
    restart-scaled)
        restart_scaled "$2"
        ;;
    help|--help|-h)
        usage
        ;;
    *)
        print_error "Unknown command: $1"
        echo ""
        usage
        exit 1
        ;;
esac
