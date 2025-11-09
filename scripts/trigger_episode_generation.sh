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

# Check if DATABASE_URL is set
if [ -z "$DATABASE_URL" ]; then
    echo "ERROR: DATABASE_URL environment variable is not set" >&2
    echo "Please set DATABASE_URL before running this script" >&2
    echo "Example: export DATABASE_URL='postgresql://user:pass@host:port/db'" >&2
    exit 1
fi

# Find Python interpreter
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
