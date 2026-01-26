#!/bin/bash
#
# TTS Service Management Script for PodForger
# Manages the chatterbox-turbo TTS service using docker-compose.prod.yml
#
# Usage: ./tts_service.sh [command] [options]
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.prod.yml"
SERVICE_NAME="chatterbox-turbo"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Change to script directory
cd "$SCRIPT_DIR"

# Helper functions
print_header() {
    echo -e "${CYAN}========================================${NC}"
    echo -e "${CYAN}  PodForger TTS Service Manager${NC}"
    echo -e "${CYAN}  Service: ${YELLOW}${SERVICE_NAME}${NC}"
    echo -e "${CYAN}========================================${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

check_compose_file() {
    if [ ! -f "$COMPOSE_FILE" ]; then
        print_error "Compose file not found: $COMPOSE_FILE"
        print_info "Make sure you're running this from the podforger root directory"
        exit 1
    fi
}

show_usage() {
    print_header
    echo "Usage: $0 <command> [options]"
    echo ""
    echo -e "${YELLOW}Commands:${NC}"
    echo "  status      Show service status and container info"
    echo "  start       Start the TTS service"
    echo "  stop        Stop the TTS service"
    echo "  restart     Restart the TTS service"
    echo "  build       Build the TTS service image"
    echo "  rebuild     Build and restart the TTS service (build + up -d)"
    echo "  logs        Show service logs (use -f for follow mode)"
    echo "  health      Check service health endpoint"
    echo "  shell       Open a shell in the running container"
    echo "  pull        Pull latest code and rebuild"
    echo ""
    echo -e "${YELLOW}Options:${NC}"
    echo "  -f, --follow    Follow log output (for logs command)"
    echo "  -n, --lines N   Number of log lines to show (default: 100)"
    echo "  -h, --help      Show this help message"
    echo ""
    echo -e "${YELLOW}Examples:${NC}"
    echo "  $0 status           # Check if TTS is running"
    echo "  $0 start            # Start the service"
    echo "  $0 logs -f          # Follow logs in real-time"
    echo "  $0 logs -n 50       # Show last 50 log lines"
    echo "  $0 rebuild          # Rebuild and restart"
    echo "  $0 pull             # Git pull + rebuild"
    echo ""
}

cmd_status() {
    print_header
    check_compose_file

    echo -e "${YELLOW}Container Status:${NC}"
    echo ""

    # Check if container exists and is running
    CONTAINER_ID=$(docker compose -f "$COMPOSE_FILE" ps -q "$SERVICE_NAME" 2>/dev/null || true)

    if [ -z "$CONTAINER_ID" ]; then
        print_warning "Container is not running"
        echo ""
        echo -e "${YELLOW}To start the service:${NC}"
        echo "  $0 start"
        return
    fi

    # Get container details
    docker compose -f "$COMPOSE_FILE" ps "$SERVICE_NAME"
    echo ""

    # Show resource usage
    echo -e "${YELLOW}Resource Usage:${NC}"
    docker stats --no-stream "$CONTAINER_ID" 2>/dev/null || print_warning "Could not get stats"
    echo ""

    # Show GPU info if available
    echo -e "${YELLOW}GPU Status:${NC}"
    docker exec "$CONTAINER_ID" nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null || print_warning "Could not get GPU info"
    echo ""

    # Check health endpoint
    echo -e "${YELLOW}Health Check:${NC}"
    cmd_health_quiet
}

cmd_health() {
    check_compose_file

    CONTAINER_ID=$(docker compose -f "$COMPOSE_FILE" ps -q "$SERVICE_NAME" 2>/dev/null || true)

    if [ -z "$CONTAINER_ID" ]; then
        print_error "Container is not running"
        return 1
    fi

    print_info "Checking health endpoint..."

    # Get container port mapping
    PORT=$(docker port "$CONTAINER_ID" 8000 2>/dev/null | cut -d: -f2 || echo "8000")

    # Try to reach health endpoint
    HEALTH_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "http://localhost:${PORT}/api/health" 2>/dev/null || echo "000")

    if [ "$HEALTH_RESPONSE" = "200" ]; then
        print_success "Health endpoint responding (HTTP 200)"
        echo ""
        echo -e "${YELLOW}Health Response:${NC}"
        curl -s "http://localhost:${PORT}/api/health" 2>/dev/null | python3 -m json.tool 2>/dev/null || curl -s "http://localhost:${PORT}/api/health"
    else
        print_warning "Health endpoint returned HTTP $HEALTH_RESPONSE"
        print_info "Service may still be starting up..."
    fi
}

cmd_health_quiet() {
    CONTAINER_ID=$(docker compose -f "$COMPOSE_FILE" ps -q "$SERVICE_NAME" 2>/dev/null || true)

    if [ -z "$CONTAINER_ID" ]; then
        print_error "Container is not running"
        return 1
    fi

    PORT=$(docker port "$CONTAINER_ID" 8000 2>/dev/null | cut -d: -f2 || echo "8000")
    HEALTH_RESPONSE=$(curl -s "http://localhost:${PORT}/api/health" 2>/dev/null)

    if [ -n "$HEALTH_RESPONSE" ]; then
        echo "$HEALTH_RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$HEALTH_RESPONSE"
    else
        print_warning "Health endpoint not responding (service may be starting)"
    fi
}

cmd_start() {
    print_header
    check_compose_file

    print_info "Starting ${SERVICE_NAME}..."
    echo ""

    docker compose -f "$COMPOSE_FILE" up -d "$SERVICE_NAME"

    echo ""
    print_success "Service started"
    print_info "Use '$0 logs -f' to follow logs"
    print_info "Use '$0 status' to check status"
}

cmd_stop() {
    print_header
    check_compose_file

    print_info "Stopping ${SERVICE_NAME}..."
    echo ""

    docker compose -f "$COMPOSE_FILE" stop "$SERVICE_NAME"

    echo ""
    print_success "Service stopped"
}

cmd_restart() {
    print_header
    check_compose_file

    print_info "Restarting ${SERVICE_NAME}..."
    echo ""

    docker compose -f "$COMPOSE_FILE" restart "$SERVICE_NAME"

    echo ""
    print_success "Service restarted"
    print_info "Use '$0 logs -f' to follow logs"
}

cmd_build() {
    print_header
    check_compose_file

    print_info "Building ${SERVICE_NAME}..."
    echo ""

    docker compose -f "$COMPOSE_FILE" build "$SERVICE_NAME"

    echo ""
    print_success "Build complete"
    print_info "Use '$0 start' or '$0 restart' to apply changes"
}

cmd_rebuild() {
    print_header
    check_compose_file

    print_info "Rebuilding and restarting ${SERVICE_NAME}..."
    echo ""

    print_info "Step 1/2: Building..."
    docker compose -f "$COMPOSE_FILE" build "$SERVICE_NAME"

    echo ""
    print_info "Step 2/2: Starting with new image..."
    docker compose -f "$COMPOSE_FILE" up -d "$SERVICE_NAME"

    echo ""
    print_success "Rebuild complete"
    print_info "Use '$0 logs -f' to follow startup logs"
}

cmd_logs() {
    check_compose_file

    FOLLOW=""
    LINES="100"

    # Parse options
    while [[ $# -gt 0 ]]; do
        case $1 in
            -f|--follow)
                FOLLOW="-f"
                shift
                ;;
            -n|--lines)
                LINES="$2"
                shift 2
                ;;
            *)
                shift
                ;;
        esac
    done

    if [ -n "$FOLLOW" ]; then
        print_info "Following logs for ${SERVICE_NAME} (Ctrl+C to exit)..."
        echo ""
        docker compose -f "$COMPOSE_FILE" logs $FOLLOW --tail="$LINES" "$SERVICE_NAME"
    else
        print_info "Showing last $LINES lines for ${SERVICE_NAME}..."
        echo ""
        docker compose -f "$COMPOSE_FILE" logs --tail="$LINES" "$SERVICE_NAME"
    fi
}

cmd_shell() {
    check_compose_file

    CONTAINER_ID=$(docker compose -f "$COMPOSE_FILE" ps -q "$SERVICE_NAME" 2>/dev/null || true)

    if [ -z "$CONTAINER_ID" ]; then
        print_error "Container is not running"
        print_info "Start it first with: $0 start"
        exit 1
    fi

    print_info "Opening shell in ${SERVICE_NAME}..."
    docker exec -it "$CONTAINER_ID" /bin/bash
}

cmd_pull() {
    print_header
    check_compose_file

    print_info "Pulling latest code and rebuilding..."
    echo ""

    print_info "Step 1/3: Git pull..."
    git pull

    echo ""
    print_info "Step 2/3: Building..."
    docker compose -f "$COMPOSE_FILE" build "$SERVICE_NAME"

    echo ""
    print_info "Step 3/3: Starting with new image..."
    docker compose -f "$COMPOSE_FILE" up -d "$SERVICE_NAME"

    echo ""
    print_success "Pull and rebuild complete"
    print_info "Use '$0 logs -f' to follow startup logs"
}

# Main command handler
case "${1:-}" in
    status)
        cmd_status
        ;;
    start)
        cmd_start
        ;;
    stop)
        cmd_stop
        ;;
    restart)
        cmd_restart
        ;;
    build)
        cmd_build
        ;;
    rebuild)
        cmd_rebuild
        ;;
    logs)
        shift
        cmd_logs "$@"
        ;;
    health)
        cmd_health
        ;;
    shell)
        cmd_shell
        ;;
    pull)
        cmd_pull
        ;;
    -h|--help|help)
        show_usage
        ;;
    "")
        show_usage
        ;;
    *)
        print_error "Unknown command: $1"
        echo ""
        show_usage
        exit 1
        ;;
esac
