#!/bin/bash
# Create Langfuse database manually
# Run this script if the automatic init script didn't work

set -e

echo "Creating Langfuse database..."

# Check if postgres container is running
if ! docker ps | grep -q podforger-postgres; then
    echo "ERROR: PostgreSQL container is not running!"
    echo "Start it with: docker-compose -f docker-compose.dev.yml up -d postgres"
    exit 1
fi

# Create langfuse database
docker exec -it podforger-postgres psql -U podforger -d podforger -c "SELECT 'CREATE DATABASE langfuse' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'langfuse')\\gexec"

# Grant privileges
docker exec -it podforger-postgres psql -U podforger -d podforger -c "GRANT ALL PRIVILEGES ON DATABASE langfuse TO podforger;"

echo "✅ Langfuse database created successfully!"
echo ""
echo "Verify with:"
echo "  docker exec -it podforger-postgres psql -U podforger -c '\\l' | grep langfuse"
echo ""
echo "Now start Langfuse services:"
echo "  docker-compose -f docker-compose.dev.yml up -d langfuse-web langfuse-worker"
