#!/bin/bash
# Automatic Langfuse database initialization
# This script runs as an init container before Langfuse starts
# It creates the langfuse database if it doesn't exist

set -e

echo "🔍 Checking if Langfuse database exists..."

# Wait for PostgreSQL to be ready
until pg_isready -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" > /dev/null 2>&1; do
  echo "⏳ Waiting for PostgreSQL to be ready..."
  sleep 2
done

echo "✅ PostgreSQL is ready"

# Check if langfuse database exists
DB_EXISTS=$(PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT 1 FROM pg_database WHERE datname='langfuse'")

if [ "$DB_EXISTS" = "1" ]; then
  echo "✅ Langfuse database already exists"
else
  echo "📝 Creating Langfuse database..."
  PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE DATABASE langfuse;"
  PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "GRANT ALL PRIVILEGES ON DATABASE langfuse TO $POSTGRES_USER;"
  echo "✅ Langfuse database created successfully"
fi

echo "🎉 Database initialization complete"
