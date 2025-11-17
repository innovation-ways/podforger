#!/bin/bash
# Test Environment Setup Script
# This script ensures the test environment is properly initialized before running tests
# Run this automatically before tests or manually after rebuilding containers

set -e  # Exit on any error

echo "===================="
echo "Test Setup Starting"
echo "===================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
TEST_DB_CONTAINER="podforger-postgres-test"
TEST_DB_NAME="podforger_test"
TEST_DB_USER="podforger"
TEST_DB_PASSWORD="test"
TEST_DB_PORT="5433"

# Step 1: Check if test database container is running
echo -e "${BLUE}[1/4] Checking test database container...${NC}"
if ! docker ps | grep -q "$TEST_DB_CONTAINER"; then
    echo -e "${RED}✗ Test database container is not running!${NC}"
    echo -e "${YELLOW}Starting test database container...${NC}"
    docker-compose -f docker-compose.dev.yml up -d postgres-test

    # Wait for container to be healthy
    echo -e "${YELLOW}Waiting for database to be ready...${NC}"
    timeout 30 bash -c "
        while ! docker exec $TEST_DB_CONTAINER pg_isready -U $TEST_DB_USER > /dev/null 2>&1; do
            sleep 1
        done
    " || {
        echo -e "${RED}✗ Test database failed to start${NC}"
        exit 1
    }
fi
echo -e "${GREEN}✓ Test database container is running${NC}"
echo ""

# Step 2: Verify database exists and is accessible
echo -e "${BLUE}[2/4] Verifying test database...${NC}"
if ! docker exec $TEST_DB_CONTAINER psql -U $TEST_DB_USER -lqt | grep -qw $TEST_DB_NAME; then
    echo -e "${RED}✗ Database '$TEST_DB_NAME' does not exist!${NC}"
    echo -e "${YELLOW}Creating database...${NC}"
    docker exec $TEST_DB_CONTAINER psql -U $TEST_DB_USER -c "CREATE DATABASE $TEST_DB_NAME;"
fi
echo -e "${GREEN}✓ Database '$TEST_DB_NAME' exists${NC}"
echo ""

# Step 3: Check .env.test configuration
echo -e "${BLUE}[3/4] Verifying .env.test configuration...${NC}"
if [ -f ".env.test" ]; then
    CORRECT_DB_URL="postgresql+asyncpg://$TEST_DB_USER:$TEST_DB_PASSWORD@localhost:$TEST_DB_PORT/$TEST_DB_NAME"
    CURRENT_DB_URL=$(grep "^DATABASE_URL=" .env.test | cut -d'=' -f2)

    if [ "$CURRENT_DB_URL" != "$CORRECT_DB_URL" ]; then
        echo -e "${YELLOW}⚠ .env.test has incorrect DATABASE_URL${NC}"
        echo -e "  Expected: $CORRECT_DB_URL"
        echo -e "  Current:  $CURRENT_DB_URL"
        echo -e "${YELLOW}Updating .env.test...${NC}"
        sed -i "s|^DATABASE_URL=.*|DATABASE_URL=$CORRECT_DB_URL|" .env.test
    fi
    echo -e "${GREEN}✓ .env.test is correctly configured${NC}"
else
    echo -e "${YELLOW}⚠ .env.test not found, relying on conftest.py database setup${NC}"
fi
echo ""

# Step 4: Verify test database connection
echo -e "${BLUE}[4/4] Testing database connection...${NC}"
if docker exec $TEST_DB_CONTAINER psql -U $TEST_DB_USER -d $TEST_DB_NAME -c "SELECT 1;" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Database connection successful${NC}"
else
    echo -e "${RED}✗ Cannot connect to test database${NC}"
    exit 1
fi
echo ""

# Summary
echo "===================="
echo -e "${GREEN}✓ Test Setup Complete${NC}"
echo "===================="
echo ""
echo "Test Environment Configuration:"
echo "  Database Container: $TEST_DB_CONTAINER"
echo "  Database Name:      $TEST_DB_NAME"
echo "  Database User:      $TEST_DB_USER"
echo "  Database Port:      $TEST_DB_PORT"
echo "  Connection URL:     postgresql+asyncpg://$TEST_DB_USER:$TEST_DB_PASSWORD@localhost:$TEST_DB_PORT/$TEST_DB_NAME"
echo ""
echo "You can now run tests with: make test-unit"
echo ""
