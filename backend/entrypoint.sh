#!/bin/bash
set -e

echo "=========================================="
echo "PodForger Backend Startup"
echo "=========================================="

# Use POSTGRES_HOST env var, fallback to 'postgres' for backwards compatibility
DB_HOST="${POSTGRES_HOST:-postgres}"
DB_USER="${POSTGRES_USER:-podforger}"

# Wait for postgres to be ready
echo "Waiting for PostgreSQL to be ready at ${DB_HOST}..."
until pg_isready -h "$DB_HOST" -U "$DB_USER"; do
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
