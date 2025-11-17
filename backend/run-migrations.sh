#!/bin/bash
# Manual migration runner for PodForger backend
# Use this if you need to run migrations without restarting containers

set -e

echo "=========================================="
echo "PodForger Manual Migration Runner"
echo "=========================================="

# Check if running in Docker or local
if [ -f /.dockerenv ]; then
    echo "Running inside Docker container..."
    cd /app
else
    echo "Running locally..."
    cd "$(dirname "$0")"
fi

# Run migrations
echo "Running Alembic migrations..."
alembic upgrade head

echo "=========================================="
echo "Migrations complete!"
echo "=========================================="
