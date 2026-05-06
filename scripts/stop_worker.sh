#!/usr/bin/env bash
#
# Stop PodForger Background Task Worker
#
# Usage:
#   ./scripts/stop_worker.sh

set -euo pipefail

# Resolve script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_FILE="$PROJECT_ROOT/logs/worker.pid"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🛑 Stopping PodForger Task Queue Worker${NC}"
echo

if [[ ! -f "$PID_FILE" ]]; then
    echo -e "${YELLOW}⚠️  No PID file found at $PID_FILE${NC}"
    echo -e "${YELLOW}   Worker may not be running in background mode${NC}"

    # Check for any queue_worker processes
    PIDS=$(pgrep -f "python.*queue_worker" || true)
    if [[ -n "$PIDS" ]]; then
        echo -e "${BLUE}   Found queue_worker process(es): $PIDS${NC}"
        echo -e "${YELLOW}   Kill manually: kill $PIDS${NC}"
    fi
    exit 1
fi

WORKER_PID=$(cat "$PID_FILE")

if ! ps -p "$WORKER_PID" > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Worker with PID $WORKER_PID is not running${NC}"
    rm "$PID_FILE"
    exit 0
fi

echo -e "${BLUE}🔍 Sending SIGTERM to worker (PID $WORKER_PID)...${NC}"
kill "$WORKER_PID"

# Wait for graceful shutdown (max 30 seconds)
TIMEOUT=30
ELAPSED=0
while ps -p "$WORKER_PID" > /dev/null 2>&1 && [[ $ELAPSED -lt $TIMEOUT ]]; do
    sleep 1
    ELAPSED=$((ELAPSED + 1))
    echo -n "."
done
echo

if ps -p "$WORKER_PID" > /dev/null 2>&1; then
    echo -e "${RED}⚠️  Worker did not stop gracefully, sending SIGKILL${NC}"
    kill -9 "$WORKER_PID"
fi

rm "$PID_FILE"
echo -e "${GREEN}✅ Worker stopped${NC}"
