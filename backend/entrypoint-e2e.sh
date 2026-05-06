#!/bin/bash
set -e

echo "=========================================="
echo "PodForger E2E Backend Startup"
echo "=========================================="

# E2E Note: Migrations are handled by global-setup.ts before this container starts
# The Testcontainers PostgreSQL is already set up with schema and seed data

# Validate DATABASE_URL is set and looks safe
if [ -z "$DATABASE_URL" ]; then
  echo "ERROR: DATABASE_URL environment variable is not set"
  exit 1
fi

# Safety check: Reject known dev/prod database patterns
if echo "$DATABASE_URL" | grep -qE "(podforger_dev|podforger_prod|localhost:5432|127.0.0.1:5432)"; then
  echo "=========================================="
  echo "SAFETY VIOLATION: DATABASE_URL appears to be a dev/prod database!"
  echo "E2E tests must use Testcontainers PostgreSQL only."
  echo "DATABASE_URL: $DATABASE_URL"
  echo "=========================================="
  exit 1
fi

echo "DATABASE_URL validated - safe for E2E testing"
echo "Starting FastAPI server..."
echo "=========================================="

# Execute the command passed to the script (CMD from docker-compose)
exec "$@"
