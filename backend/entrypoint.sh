#!/bin/bash
set -e

echo "=========================================="
echo "PodForger Backend Startup"
echo "=========================================="

# Wait for postgres to be ready
echo "Waiting for PostgreSQL to be ready..."
until pg_isready -h postgres -U podforger; do
  echo "PostgreSQL is unavailable - sleeping"
  sleep 2
done

echo "PostgreSQL is ready!"

# Run database migrations
echo "Running database migrations..."
cd /app
alembic upgrade head

echo "Migrations complete!"
echo "=========================================="

# Execute the command passed to the script (CMD from docker-compose)
exec "$@"
