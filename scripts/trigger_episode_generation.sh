#!/bin/bash
#
# Shell wrapper for trigger_episode_generation.py
# Triggers episode generation for a specific podcast and date
#
# Usage:
#   ./scripts/trigger_episode_generation.sh [--podcast-id ID] [--date YYYY-MM-DD] [--verbose|--quiet]
#

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Load environment variables from .env file if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
    set -a
    source "$SCRIPT_DIR/.env"
    set +a
fi

# Check if DATABASE_URL is set
if [ -z "$DATABASE_URL" ]; then
    echo "ERROR: DATABASE_URL is not configured" >&2
    echo "" >&2
    echo "Please create a .env file in the scripts directory:" >&2
    echo "  1. Copy the example file:" >&2
    echo "     cp $SCRIPT_DIR/.env.example $SCRIPT_DIR/.env" >&2
    echo "" >&2
    echo "  2. Edit $SCRIPT_DIR/.env and set your database credentials" >&2
    echo "" >&2
    echo "Alternatively, set the DATABASE_URL environment variable:" >&2
    echo "  export DATABASE_URL='postgresql://user:pass@host:port/db'" >&2
    exit 1
fi

# Check if docker-compose is available
if command -v docker-compose &> /dev/null; then
    # Change to project root for docker-compose commands
    cd "$PROJECT_ROOT"

    # Check if api container is running
    if docker-compose ps | grep -q "api.*Up"; then
        # Run inside Docker container with proper PYTHONPATH
        exec docker-compose exec -T api bash -c "export PYTHONPATH=/app && cd /app && python /app/scripts/trigger_episode_generation.py $*"
    else
        echo "ERROR: API container is not running" >&2
        echo "Please start the API container first:" >&2
        echo "  docker-compose up -d api" >&2
        exit 1
    fi
else
    # Fallback to local Python
    PYTHON_CMD=""
    for cmd in python3 python; do
        if command -v $cmd &> /dev/null; then
            PYTHON_CMD=$cmd
            break
        fi
    done

    if [ -z "$PYTHON_CMD" ]; then
        echo "ERROR: Python interpreter not found" >&2
        echo "Please install Python 3.11 or higher" >&2
        exit 1
    fi

    # Run the Python script with all arguments passed through
    exec "$PYTHON_CMD" "$SCRIPT_DIR/trigger_episode_generation.py" "$@"
fi
