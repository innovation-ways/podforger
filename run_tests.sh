#!/bin/bash
# PodForger Test Runner Script
# This script sets up the environment and runs the test suite

set -e  # Exit on error

echo "========================================="
echo "PodForger Test Suite Runner"
echo "========================================="

# Set environment variables for testing
export DATABASE_URL="postgresql+asyncpg://podforger:dev_password@localhost:5432/podforger_test"
export SECRET_KEY="test-secret-key-for-testing-only"
export ENVIRONMENT="test"
export LANGFUSE_URL="http://localhost:3000"
export LANGFUSE_PUBLIC_KEY="test_public_key"
export LANGFUSE_SECRET_KEY="test_secret_key"
export OLLAMA_URL="http://localhost:11434"
export AUDIO_API_URL="http://localhost:5055"

echo ""
echo "Environment Variables Set:"
echo "  DATABASE_URL: $DATABASE_URL"
echo "  ENVIRONMENT: $ENVIRONMENT"
echo ""

# Check if PostgreSQL is running
echo "Checking PostgreSQL connection..."
if ! pg_isready -h localhost -p 5432 >/dev/null 2>&1; then
    echo "ERROR: PostgreSQL is not running on localhost:5432"
    echo "Please start PostgreSQL before running tests"
    exit 1
fi
echo "✓ PostgreSQL is running"
echo ""

# Check if test database exists
echo "Checking test database..."
if ! psql -h localhost -U podforger -d podforger_test -c "SELECT 1" >/dev/null 2>&1; then
    echo "Test database 'podforger_test' not found or not accessible"
    echo "Database will be created by test fixtures"
fi
echo ""

# Navigate to backend directory
cd /home/user/podforger/backend || cd /home/user/podforger

echo "Running pytest with coverage..."
echo "========================================="
echo ""

# Run pytest with various options
# - Run from backend directory to ensure correct imports
# - Use -v for verbose output
# - Use --cov for coverage reporting
# - Use --cov-report for HTML and terminal output
# - Use -x to stop on first failure (optional, remove for full run)

python -m pytest tests/unit/services/ \
    -v \
    --cov=app/services \
    --cov-report=term-missing \
    --cov-report=html:htmlcov \
    --cov-fail-under=80 \
    "$@"

exit_code=$?

echo ""
echo "========================================="
echo "Test run complete"
echo "Exit code: $exit_code"
echo ""
echo "Coverage report available at: htmlcov/index.html"
echo "========================================="

exit $exit_code
