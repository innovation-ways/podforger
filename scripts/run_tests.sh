#!/bin/bash

# PodForger Automated Test Suite Runner
# Runs all tests with coverage reporting and quality gates

set -e

# Detect and set Docker socket for WSL
if grep -qi microsoft /proc/version 2>/dev/null; then
    # Running in WSL
    if [ -S "/mnt/wsl/shared-docker-desktop/docker.sock" ]; then
        export DOCKER_HOST=unix:///mnt/wsl/shared-docker-desktop/docker.sock
    elif [ -S "/var/run/docker-desktop/docker.sock" ]; then
        export DOCKER_HOST=unix:///var/run/docker-desktop/docker.sock
    fi
fi

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
COVERAGE_THRESHOLD=80
COMPOSE_FILE="docker-compose.dev.yml"

# Track failures
FAILED_TESTS=""
EXIT_CODE=0

# Print colored messages
print_section() {
    echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

# Check if services are running
check_services() {
    print_section "Checking Services"

    local required_services=("podforger-postgres" "podforger-postgres-test" "podforger-api")

    for service in "${required_services[@]}"; do
        if docker ps --format '{{.Names}}' | grep -q "^${service}$"; then
            print_success "$service is running"
        else
            print_error "$service is not running"
            print_warning "Start services with: ./dev.sh start"
            exit 1
        fi
    done
}

# Run backend unit tests
run_backend_unit_tests() {
    print_section "Backend Unit Tests"

    if docker exec podforger-api pytest tests/unit \
        -v \
        --cov=app \
        --cov-report=term-missing \
        --cov-report=html:backend/htmlcov \
        --cov-report=xml:backend/coverage.xml \
        --junitxml=backend/test-results/unit-tests.xml; then
        print_success "Backend unit tests passed"
    else
        print_error "Backend unit tests failed"
        FAILED_TESTS="$FAILED_TESTS\n  - Backend unit tests"
        EXIT_CODE=1
    fi
}

# Run backend integration tests
run_backend_integration_tests() {
    print_section "Backend Integration Tests"

    if docker exec podforger-api pytest tests/integration \
        -v \
        --junitxml=backend/test-results/integration-tests.xml; then
        print_success "Backend integration tests passed"
    else
        print_error "Backend integration tests failed"
        FAILED_TESTS="$FAILED_TESTS\n  - Backend integration tests"
        EXIT_CODE=1
    fi
}

# Check backend coverage
check_backend_coverage() {
    print_section "Backend Coverage Check"

    # Extract coverage percentage from XML report
    if [ -f "backend/coverage.xml" ]; then
        coverage=$(python3 -c "
import xml.etree.ElementTree as ET
tree = ET.parse('backend/coverage.xml')
root = tree.getroot()
coverage = float(root.attrib['line-rate']) * 100
print(f'{coverage:.1f}')
        " 2>/dev/null || echo "0")

        if (( $(echo "$coverage >= $COVERAGE_THRESHOLD" | bc -l) )); then
            print_success "Backend coverage: ${coverage}% (threshold: ${COVERAGE_THRESHOLD}%)"
        else
            print_error "Backend coverage: ${coverage}% (threshold: ${COVERAGE_THRESHOLD}%)"
            print_warning "Coverage below threshold!"
            EXIT_CODE=1
        fi
    else
        print_warning "Coverage report not found"
    fi
}

# Run frontend unit tests
run_frontend_unit_tests() {
    print_section "Frontend Unit Tests"

    cd frontend

    if npm test -- --run --coverage; then
        print_success "Frontend unit tests passed"
    else
        print_error "Frontend unit tests failed"
        FAILED_TESTS="$FAILED_TESTS\n  - Frontend unit tests"
        EXIT_CODE=1
    fi

    cd ..
}

# Run E2E tests
run_e2e_tests() {
    print_section "End-to-End Tests (Playwright)"

    # Check if frontend is running
    if ! docker ps --format '{{.Names}}' | grep -q "^podforger-frontend$"; then
        print_warning "Frontend not running, skipping E2E tests"
        print_info "Start frontend with: ./dev.sh start"
        return 0
    fi

    # Wait for frontend to be ready
    print_info "Waiting for frontend to be ready..."
    timeout=60
    elapsed=0
    while ! curl -sf http://localhost:3000 > /dev/null 2>&1; do
        if [ $elapsed -ge $timeout ]; then
            print_error "Frontend did not become ready in time"
            FAILED_TESTS="$FAILED_TESTS\n  - E2E tests (frontend not ready)"
            EXIT_CODE=1
            return 1
        fi
        sleep 2
        elapsed=$((elapsed + 2))
    done

    print_success "Frontend is ready"

    cd frontend

    if npx playwright test --reporter=list,html; then
        print_success "E2E tests passed"
    else
        print_error "E2E tests failed"
        print_info "View report: npx playwright show-report"
        FAILED_TESTS="$FAILED_TESTS\n  - E2E tests (Playwright)"
        EXIT_CODE=1
    fi

    cd ..
}

# Run linting checks
run_linting() {
    print_section "Linting and Type Checks"

    # Backend linting
    print_info "Running backend linting (ruff)..."
    if docker exec podforger-api ruff check app; then
        print_success "Backend linting passed"
    else
        print_error "Backend linting failed"
        FAILED_TESTS="$FAILED_TESTS\n  - Backend linting"
        EXIT_CODE=1
    fi

    # Backend type checking
    print_info "Running backend type checking (mypy)..."
    if docker exec podforger-api mypy app; then
        print_success "Backend type checking passed"
    else
        print_error "Backend type checking failed"
        FAILED_TESTS="$FAILED_TESTS\n  - Backend type checking"
        EXIT_CODE=1
    fi

    # Frontend linting
    print_info "Running frontend linting (ESLint)..."
    cd frontend
    if npm run lint; then
        print_success "Frontend linting passed"
    else
        print_error "Frontend linting failed"
        FAILED_TESTS="$FAILED_TESTS\n  - Frontend linting"
        EXIT_CODE=1
    fi
    cd ..
}

# Generate summary report
generate_summary() {
    print_section "Test Summary"

    echo -e "Test Results:"
    echo -e "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    if [ $EXIT_CODE -eq 0 ]; then
        echo -e "${GREEN}"
        echo -e "  ✓ All tests passed!"
        echo -e "  ✓ All quality gates passed!"
        echo -e "${NC}"
    else
        echo -e "${RED}"
        echo -e "  ✗ Some tests failed:"
        echo -e "$FAILED_TESTS"
        echo -e "${NC}"
    fi

    echo -e "\nReports:"
    echo -e "  Backend coverage: ${BLUE}backend/htmlcov/index.html${NC}"
    echo -e "  Frontend coverage: ${BLUE}frontend/coverage/lcov-report/index.html${NC}"
    echo -e "  E2E test report: ${BLUE}frontend/playwright-report/index.html${NC}"

    echo -e "\nCommands:"
    echo -e "  View backend coverage: ${BLUE}open backend/htmlcov/index.html${NC}"
    echo -e "  View E2E report: ${BLUE}cd frontend && npx playwright show-report${NC}"
}

# Main execution
main() {
    echo -e "${BLUE}"
    echo "╔════════════════════════════════════════════════════╗"
    echo "║                                                    ║"
    echo "║          PodForger Automated Test Suite           ║"
    echo "║                                                    ║"
    echo "╚════════════════════════════════════════════════════╝"
    echo -e "${NC}\n"

    # Parse arguments
    SKIP_E2E=false
    SKIP_LINT=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-e2e)
                SKIP_E2E=true
                shift
                ;;
            --skip-lint)
                SKIP_LINT=true
                shift
                ;;
            --help|-h)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --skip-e2e    Skip E2E tests (faster)"
                echo "  --skip-lint   Skip linting and type checks"
                echo "  --help        Show this help message"
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                echo "Use --help for usage information"
                exit 1
                ;;
        esac
    done

    # Run test suite
    check_services

    if [ "$SKIP_LINT" = false ]; then
        run_linting
    fi

    run_backend_unit_tests
    check_backend_coverage
    run_backend_integration_tests
    run_frontend_unit_tests

    if [ "$SKIP_E2E" = false ]; then
        run_e2e_tests
    fi

    generate_summary

    exit $EXIT_CODE
}

# Run main function
main "$@"
