#!/usr/bin/env bash
#
# Start PodForger Background Task Worker
#
# This script starts the background worker that processes queued tasks
# such as RSS feed fetching, article classification, and episode generation.
#
# Usage:
#   ./scripts/start_worker.sh              # Start worker in foreground
#   ./scripts/start_worker.sh --background # Start worker in background

set -euo pipefail

# Resolve script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check for background flag
BACKGROUND=false
if [[ "${1:-}" == "--background" ]] || [[ "${1:-}" == "-b" ]]; then
    BACKGROUND=true
fi

echo -e "${BLUE}🔧 Starting PodForger Task Queue Worker${NC}"
echo

# Check if backend directory exists
if [[ ! -d "$BACKEND_DIR" ]]; then
    echo -e "${RED}❌ Error: Backend directory not found at $BACKEND_DIR${NC}"
    exit 1
fi

cd "$BACKEND_DIR"

# Check if virtual environment exists
if [[ ! -d ".venv" ]]; then
    echo -e "${YELLOW}⚠️  Virtual environment not found at $BACKEND_DIR/.venv${NC}"
    echo -e "${YELLOW}   Creating virtual environment...${NC}"
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -q --upgrade pip
    pip install -q -r requirements.txt
    echo -e "${GREEN}✅ Virtual environment created${NC}"
else
    source .venv/bin/activate
fi

# Check if .env file exists
if [[ ! -f "$PROJECT_ROOT/.env" ]]; then
    echo -e "${YELLOW}⚠️  Warning: .env file not found at $PROJECT_ROOT/.env${NC}"
    echo -e "${YELLOW}   Worker may fail to connect to database.${NC}"
    echo -e "${YELLOW}   Run './podforger_cli.py setup' first.${NC}"
    echo
fi

# Check if database is accessible
echo -e "${BLUE}🔍 Checking database connectivity...${NC}"
python -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from backend.app.core.database import check_db_connection
import asyncio
result = asyncio.run(check_db_connection())
sys.exit(0 if result else 1)
" 2>/dev/null || {
    echo -e "${RED}❌ Error: Cannot connect to database${NC}"
    echo -e "${YELLOW}   Make sure PostgreSQL is running and .env is configured${NC}"
    exit 1
}
echo -e "${GREEN}✅ Database connection OK${NC}"
echo

# Start worker
if [[ "$BACKGROUND" == true ]]; then
    # Background mode
    LOG_FILE="$PROJECT_ROOT/logs/worker.log"
    PID_FILE="$PROJECT_ROOT/logs/worker.pid"

    mkdir -p "$PROJECT_ROOT/logs"

    # Check if already running
    if [[ -f "$PID_FILE" ]]; then
        OLD_PID=$(cat "$PID_FILE")
        if ps -p "$OLD_PID" > /dev/null 2>&1; then
            echo -e "${YELLOW}⚠️  Worker already running with PID $OLD_PID${NC}"
            echo -e "${YELLOW}   Stop it first: kill $OLD_PID${NC}"
            exit 1
        fi
    fi

    echo -e "${BLUE}🚀 Starting worker in background...${NC}"
    nohup python -m app.workers.queue_worker > "$LOG_FILE" 2>&1 &
    WORKER_PID=$!
    echo "$WORKER_PID" > "$PID_FILE"

    echo -e "${GREEN}✅ Worker started with PID $WORKER_PID${NC}"
    echo -e "${BLUE}   Log file: $LOG_FILE${NC}"
    echo -e "${BLUE}   Stop with: kill $WORKER_PID${NC}"
    echo
else
    # Foreground mode
    echo -e "${BLUE}🚀 Starting worker (Ctrl+C to stop)...${NC}"
    echo
    python -m app.workers.queue_worker
fi
