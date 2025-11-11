#!/bin/bash
# PodForger Test Runner with Enhanced Visibility
# Usage: ./test-runner.sh [options]
#
# Options:
#   unit          - Run only unit tests (fast)
#   integration   - Run only integration tests
#   security      - Run only security tests
#   coverage      - Run all tests with detailed coverage report
#   quick         - Run without coverage (fastest)
#   watch         - Watch mode for TDD
#   failed        - Re-run only failed tests
#   verbose       - Extra verbose output
#   [path]        - Run specific test file or directory

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default options
PYTEST_ARGS="-v --json-report --json-report-file=test-results.json"
COVERAGE_ENABLED=true

# Change to backend directory where tests are
cd "$(dirname "$0")/backend"

# Use virtual environment if it exists
VENV_DIR=".venv"
if [ -d "$VENV_DIR" ]; then
    PYTEST="$VENV_DIR/bin/pytest"
    PYTEST_WATCH="$VENV_DIR/bin/pytest-watch"
else
    echo -e "${RED}⚠ Error: Virtual environment not found at $VENV_DIR${NC}"
    echo -e "${YELLOW}Run: make install${NC}"
    exit 1
fi

echo -e "${BLUE}╔════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║     PodForger Test Runner v1.0         ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════╝${NC}"
echo ""

# Parse command line arguments
case "$1" in
    unit)
        echo -e "${YELLOW}Running UNIT tests only...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS tests/unit/"
        ;;
    integration)
        echo -e "${YELLOW}Running INTEGRATION tests only...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS tests/integration/"
        ;;
    security)
        echo -e "${YELLOW}Running SECURITY tests only...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS tests/security/"
        ;;
    performance)
        echo -e "${YELLOW}Running PERFORMANCE tests only...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS tests/performance/"
        ;;
    coverage)
        echo -e "${YELLOW}Running ALL tests with detailed coverage...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS --cov=app --cov-report=term-missing --cov-report=html:htmlcov --cov-report=json:coverage.json tests/"
        ;;
    quick)
        echo -e "${YELLOW}Running tests WITHOUT coverage (fast mode)...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS --no-cov tests/"
        COVERAGE_ENABLED=false
        ;;
    watch)
        echo -e "${YELLOW}Starting WATCH mode for TDD...${NC}"
        echo -e "${BLUE}Press Ctrl+C to exit${NC}"
        $PYTEST_WATCH -- $PYTEST_ARGS tests/
        exit 0
        ;;
    failed)
        echo -e "${YELLOW}Re-running FAILED tests only...${NC}"
        PYTEST_ARGS="$PYTEST_ARGS --lf --no-cov tests/"
        COVERAGE_ENABLED=false
        ;;
    verbose)
        echo -e "${YELLOW}Running tests in VERBOSE mode...${NC}"
        PYTEST_ARGS="-vv --tb=long --show-capture=all $PYTEST_ARGS tests/"
        ;;
    help|--help|-h)
        echo "Usage: ./test-runner.sh [option]"
        echo ""
        echo "Options:"
        echo "  unit          - Run only unit tests (fast, ~30s)"
        echo "  integration   - Run only integration tests (slower, ~2min)"
        echo "  security      - Run only security tests"
        echo "  performance   - Run only performance tests"
        echo "  coverage      - Run all tests with detailed coverage report"
        echo "  quick         - Run all tests without coverage (fastest)"
        echo "  watch         - Watch mode for TDD (auto-rerun on changes)"
        echo "  failed        - Re-run only previously failed tests"
        echo "  verbose       - Extra verbose output with full tracebacks"
        echo "  [path]        - Run specific test file or directory"
        echo ""
        echo "Examples:"
        echo "  ./test-runner.sh unit                                    # Fast unit tests"
        echo "  ./test-runner.sh tests/unit/services/test_podcast_*      # Specific pattern"
        echo "  ./test-runner.sh tests/integration/api/test_auth_api.py  # Single file"
        exit 0
        ;;
    *)
        if [ -n "$1" ]; then
            echo -e "${YELLOW}Running tests: $1${NC}"
            PYTEST_ARGS="$PYTEST_ARGS $1"
        else
            echo -e "${YELLOW}Running ALL tests...${NC}"
            PYTEST_ARGS="$PYTEST_ARGS tests/"
        fi
        ;;
esac

echo -e "${BLUE}════════════════════════════════════════${NC}"
echo ""

# Check if database is running (for integration tests)
if [[ "$1" == "integration" ]] || [[ -z "$1" ]]; then
    if ! docker-compose ps | grep -q "postgres.*Up"; then
        echo -e "${RED}⚠ Warning: PostgreSQL container may not be running${NC}"
        echo -e "${YELLOW}Run: docker-compose up -d postgres${NC}"
        echo ""
    fi
fi

# Run pytest
START_TIME=$(date +%s)

if $PYTEST $PYTEST_ARGS; then
    END_TIME=$(date +%s)
    DURATION=$((END_TIME - START_TIME))
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║         ✓ ALL TESTS PASSED             ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
    echo -e "${BLUE}Duration: ${DURATION}s${NC}"

    if [ "$COVERAGE_ENABLED" = true ]; then
        echo ""
        echo -e "${BLUE}📊 Coverage report: file://$(pwd)/htmlcov/index.html${NC}"
    fi

    exit 0
else
    END_TIME=$(date +%s)
    DURATION=$((END_TIME - START_TIME))
    echo ""
    echo -e "${RED}╔════════════════════════════════════════╗${NC}"
    echo -e "${RED}║         ✗ TESTS FAILED                 ║${NC}"
    echo -e "${RED}╚════════════════════════════════════════╝${NC}"
    echo -e "${BLUE}Duration: ${DURATION}s${NC}"
    echo ""
    echo -e "${YELLOW}💡 Tips:${NC}"
    echo -e "  • Re-run failed tests: ${BLUE}./test-runner.sh failed${NC}"
    echo -e "  • Run with verbose output: ${BLUE}./test-runner.sh verbose${NC}"
    echo -e "  • Check test logs above for details"

    exit 1
fi
