.PHONY: help test test-unit test-integration test-integration-parallel test-parallel-clean test-report-parallel test-security test-coverage test-quick test-watch test-failed test-verbose test-integration-api test-integration-services test-integration-workers test-integration-tasks test-integration-auth test-integration-models test-integration-core test-integration-middleware test-integration-security test-integration-backend test-integration-web test-integration-data test-integration-api-quick test-integration-services-quick test-integration-workers-quick test-integration-auth-quick test-integration-quick test-unit-quick test-file test-file-quick test-integration-failed test-list test-reports-cleanup clean clean-all install venv lint format type-check quality test-db-status test-db-verify test-db-migrate test-db-rebuild test-validate test-report

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

# Virtual environment (with fallback to system Python)
VENV := .venv
PYTHON := $(shell if [ -d "$(VENV)" ]; then echo "$(VENV)/bin/python"; else echo "python"; fi)
PIP := $(shell if [ -d "$(VENV)" ]; then echo "$(VENV)/bin/pip"; else echo "pip"; fi)
PYTEST := $(shell if [ -d "$(VENV)" ]; then echo "$(VENV)/bin/pytest"; else echo "python -m pytest"; fi)

help: ## Show this help message
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║             PodForger Testing - Quick Reference            ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)📦 Setup:$(NC)"
	@echo "  $(GREEN)make install$(NC)        Install all dependencies"
	@echo ""
	@echo "$(YELLOW)🔍 Database Management:$(NC)"
	@echo "  $(GREEN)make test-db-status$(NC)  Check database health"
	@echo "  $(GREEN)make test-db-migrate$(NC) Apply pending migrations"
	@echo "  $(GREEN)make test-db-rebuild$(NC) 🔥 Rebuild database from scratch"
	@echo "  $(GREEN)make test-validate$(NC)   Validate infrastructure is ready"
	@echo ""
	@echo "$(YELLOW)🧪 Running Tests:$(NC)"
	@echo "  $(GREEN)make test$(NC)            Run all tests with coverage"
	@echo "  $(GREEN)make test-unit$(NC)       Fast unit tests (~30s)"
	@echo "  $(GREEN)make test-integration$(NC) Integration tests (~5min, single process)"
	@echo "  $(GREEN)make test-integration-parallel$(NC) Parallel tests (4 workers, ~2min) 🚀"
	@echo "  $(GREEN)make test-quick$(NC)      Run without coverage (fastest)"
	@echo ""
	@echo "$(YELLOW)📊 Reports & Dashboards:$(NC)"
	@echo "  $(GREEN)make test-report$(NC)     Show latest test results"
	@echo "  $(GREEN)make test-list$(NC)       List all available test targets"
	@echo "  $(GREEN)make test-reports-cleanup$(NC) Clean old reports (keep last 10)"
	@echo "  $(GREEN)Note:$(NC) Dashboards auto-generated in tests/output/dashboards/"
	@echo ""
	@echo "$(YELLOW)🧹 Cleanup:$(NC)"
	@echo "  $(GREEN)make clean$(NC)           Clean test artifacts"
	@echo "  $(GREEN)make test-parallel-clean$(NC) Clean parallel test artifacts"
	@echo "  $(GREEN)make clean-all$(NC)       Clean everything including venv"
	@echo ""
	@echo "$(YELLOW)💡 Quick Start:$(NC)"
	@echo "  1. make install              # Setup"
	@echo "  2. make test-db-status       # Check database"
	@echo "  3. make test-integration     # Run tests"
	@echo "  4. make test-report          # View results"
	@echo ""
	@echo "$(YELLOW)🔧 All Commands:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-25s$(NC) %s\n", $$1, $$2}'
	@echo ""

venv: ## Create virtual environment
	@if [ ! -d "$(VENV)" ]; then \
		echo "$(BLUE)Creating virtual environment...$(NC)"; \
		python3 -m venv $(VENV); \
		echo "$(GREEN)✓ Virtual environment created at $(VENV)$(NC)"; \
	else \
		echo "$(GREEN)✓ Virtual environment already exists at $(VENV)$(NC)"; \
	fi

install: venv ## Install all dependencies
	@echo "$(BLUE)Installing dependencies...$(NC)"
	@bash -c "$(VENV)/bin/pip install --upgrade pip"
	@bash -c "$(VENV)/bin/pip install -r backend/requirements.txt"
	@bash -c "$(VENV)/bin/pip install -r backend/requirements-test.txt"
	@bash -c "$(VENV)/bin/pip install -r tests/requirements.txt"
	@echo "$(GREEN)✓ Dependencies installed$(NC)"
	@echo ""
	@echo "$(YELLOW)Next steps:$(NC)"
	@echo "  $(GREEN)make test-db-status$(NC)      Check if database is ready"
	@echo "  $(GREEN)make test-integration$(NC)    Run integration tests"
	@echo ""
	@echo "$(YELLOW)Optional - activate venv manually:$(NC)"
	@echo "  source $(VENV)/bin/activate"

test: ## Run all tests with standard coverage
	@./test-runner.sh

test-unit: ## Run unit tests only (fast, ~30s)
	@./test-runner.sh unit

test-integration: ## Run integration tests only (slower, ~2min)
	@./test-runner.sh integration

test-security: ## Run security tests
	@./test-runner.sh security

test-performance: ## Run performance tests
	@./test-runner.sh performance

test-coverage: ## Run all tests with detailed coverage report + dashboard
	@./test-runner.sh coverage
	@echo ""
	@echo "$(GREEN)✓ Coverage reports generated automatically:$(NC)"
	@echo "  📊 Dashboard: Check tests/output/dashboards/ for timestamped HTML"
	@echo "  📈 Coverage:  Check tests/output/coverage/ for timestamped reports"

test-quick: ## Run tests without coverage (fastest)
	@./test-runner.sh quick

test-watch: ## Watch mode for TDD (auto-rerun on changes)
	@./test-runner.sh watch

test-failed: ## Re-run only previously failed tests
	@./test-runner.sh failed

test-verbose: ## Run tests with verbose output
	@./test-runner.sh verbose

# ========================================
# MODULAR INTEGRATION TEST TARGETS
# ========================================

test-integration-api: ## Run API integration tests only (~2-3 min)
	cd backend && $(PYTEST) tests/integration/api/ -v

test-integration-services: ## Run service layer integration tests only (~3-4 min)
	cd backend && $(PYTEST) tests/integration/services/ -v

test-integration-workers: ## Run worker integration tests only (~1 min)
	cd backend && $(PYTEST) tests/integration/workers/ -v

test-integration-tasks: ## Run task integration tests only (~1 min)
	cd backend && $(PYTEST) tests/integration/tasks/ -v

test-integration-auth: ## Run auth integration tests only (~30 sec)
	cd backend && $(PYTEST) tests/integration/auth/ -v

test-integration-models: ## Run model integration tests only (~1-2 min)
	cd backend && $(PYTEST) tests/integration/models/ -v

test-integration-core: ## Run core integration tests only (~30 sec)
	cd backend && $(PYTEST) tests/integration/core/ -v

test-integration-middleware: ## Run middleware integration tests only (~10 sec)
	cd backend && $(PYTEST) tests/integration/middleware/ -v

test-integration-security: ## Run security integration tests only (~10 sec)
	cd backend && $(PYTEST) tests/integration/security/ -v

# Batch targets (multiple groups)
test-integration-backend: ## Run backend logic tests (services+workers+tasks)
	cd backend && $(PYTEST) tests/integration/services/ tests/integration/workers/ tests/integration/tasks/ -v

test-integration-web: ## Run web layer tests (api+auth)
	cd backend && $(PYTEST) tests/integration/api/ tests/integration/auth/ -v

test-integration-data: ## Run data layer tests (models+core)
	cd backend && $(PYTEST) tests/integration/models/ tests/integration/core/ -v

# Quick variants (no coverage for fast iteration)
test-integration-api-quick: ## Run API tests without coverage (~1-2 min)
	cd backend && $(PYTEST) tests/integration/api/ -v --no-cov

test-integration-services-quick: ## Run service tests without coverage (~2-3 min)
	cd backend && $(PYTEST) tests/integration/services/ -v --no-cov

test-integration-workers-quick: ## Run worker tests without coverage
	cd backend && $(PYTEST) tests/integration/workers/ -v --no-cov

test-integration-auth-quick: ## Run auth tests without coverage
	cd backend && $(PYTEST) tests/integration/auth/ -v --no-cov

test-integration-quick: ## Run all integration tests without coverage (~10 min)
	cd backend && $(PYTEST) tests/integration/ -v --no-cov

test-unit-quick: ## Run unit tests without coverage
	cd backend && $(PYTEST) tests/unit/ -v --no-cov

# Utility targets
test-file: ## Run a single test file (usage: make test-file FILE=tests/path/to/test_file.py)
	@if [ -z "$(FILE)" ]; then \
		echo "$(YELLOW)Usage: make test-file FILE=tests/path/to/test_file.py$(NC)"; \
		exit 1; \
	fi
	cd backend && $(PYTEST) $(FILE) -v

test-file-quick: ## Run a single test file without coverage
	@if [ -z "$(FILE)" ]; then \
		echo "$(YELLOW)Usage: make test-file-quick FILE=tests/path/to/test_file.py$(NC)"; \
		exit 1; \
	fi
	cd backend && $(PYTEST) $(FILE) -v --no-cov

test-integration-failed: ## Re-run only failed integration tests
	cd backend && $(PYTEST) tests/integration/ --lf -v

test-list: ## List all available test targets
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║              Available Test Targets                        ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)Unit Tests:$(NC)"
	@echo "  $(GREEN)make test-unit$(NC)                  All unit tests"
	@echo "  $(GREEN)make test-unit-quick$(NC)            Without coverage"
	@echo ""
	@echo "$(YELLOW)Integration Tests - Individual:$(NC)"
	@echo "  $(GREEN)make test-integration-api$(NC)       API tests (27 files, ~2-3 min)"
	@echo "  $(GREEN)make test-integration-services$(NC)  Service tests (28 files, ~3-4 min)"
	@echo "  $(GREEN)make test-integration-workers$(NC)   Worker tests (3 files, ~1 min)"
	@echo "  $(GREEN)make test-integration-tasks$(NC)     Task tests (5 files, ~1 min)"
	@echo "  $(GREEN)make test-integration-auth$(NC)      Auth tests (3 files, ~30 sec)"
	@echo "  $(GREEN)make test-integration-models$(NC)    Model tests (9 files, ~1-2 min)"
	@echo "  $(GREEN)make test-integration-core$(NC)      Core tests (3 files, ~30 sec)"
	@echo ""
	@echo "$(YELLOW)Integration Tests - Batch:$(NC)"
	@echo "  $(GREEN)make test-integration-backend$(NC)   services+workers+tasks"
	@echo "  $(GREEN)make test-integration-web$(NC)       api+auth"
	@echo "  $(GREEN)make test-integration-data$(NC)      models+core"
	@echo "  $(GREEN)make test-integration$(NC)           All integration tests (~14 min)"
	@echo ""
	@echo "$(YELLOW)Quick Variants (no coverage):$(NC)"
	@echo "  $(GREEN)make test-integration-api-quick$(NC)"
	@echo "  $(GREEN)make test-integration-services-quick$(NC)"
	@echo "  $(GREEN)make test-integration-quick$(NC)"
	@echo "  $(GREEN)make test-unit-quick$(NC)"
	@echo ""
	@echo "$(YELLOW)All Tests:$(NC)"
	@echo "  $(GREEN)make test$(NC)                       unit + integration"
	@echo "  $(GREEN)make test-quick$(NC)                 All without coverage"
	@echo ""
	@echo "$(YELLOW)Utilities:$(NC)"
	@echo "  $(GREEN)make test-file FILE=path/to/test.py$(NC)"
	@echo "  $(GREEN)make test-failed$(NC)                Re-run all failures"
	@echo "  $(GREEN)make test-integration-failed$(NC)    Re-run integration failures"
	@echo "  $(GREEN)make test-list$(NC)                  Show this menu"
	@echo ""

test-integration-parallel: ## Run integration tests in parallel (4 workers, ~5-10min)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║          Running Parallel Integration Tests (4x)           ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)Starting test database...$(NC)"
	@cd backend && docker compose up -d postgres_test
	@echo "$(GREEN)✓ Test database ready$(NC)"
	@echo ""
	@echo "$(YELLOW)Starting 4 test workers...$(NC)"
	@cd backend && docker compose --profile test up --build --abort-on-container-exit test-worker-1 test-worker-2 test-worker-3 test-worker-4
	@echo ""
	@echo "$(YELLOW)Aggregating results...$(NC)"
	@cd backend && $(PYTHON) tests/aggregate_results.py
	@echo ""
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║          ✓ Parallel Test Execution Complete                ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"

test-parallel-clean: ## Clean parallel test results and containers
	@echo "$(YELLOW)Cleaning parallel test artifacts...$(NC)"
	@cd backend && docker compose --profile test down -v
	@cd backend && rm -rf test-results/*.json
	@echo "$(GREEN)✓ Parallel test artifacts cleaned$(NC)"

test-report-parallel: ## Show parallel test results
	@if [ -f "backend/test-results/combined_report.json" ]; then \
		echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"; \
		echo "$(BLUE)║              Parallel Test Results Summary                 ║$(NC)"; \
		echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"; \
		cd backend && $(PYTHON) -c "import json; r=json.load(open('test-results/combined_report.json')); print(f'\nWorkers: {r[\"workers\"]}'); print(f'Total Tests: {r[\"total\"]}'); print(f'Passed: {r[\"passed\"]} ({r[\"passed\"]/max(r[\"total\"],1)*100:.1f}%)'); print(f'Failed: {r[\"failed\"]}'); print(f'Duration: {r[\"duration\"]:.2f}s\n')"; \
	else \
		echo "$(YELLOW)No parallel test results found. Run 'make test-integration-parallel' first.$(NC)"; \
	fi

test-reports-cleanup: ## Clean old test reports (keep last 10 per scope)
	@$(PYTHON) backend/scripts/cleanup_old_reports.py --keep 10

clean: ## Clean test artifacts and coverage data
	@./podtest clean

clean-all: ## Clean everything including virtual environment
	@./podtest clean --all

# TDD workflow shortcuts
tdd: test-watch ## Alias for test-watch (TDD workflow)

red: test-failed ## RED: Run failed tests (TDD red phase)
	@echo "$(YELLOW)🔴 RED: Tests should fail$(NC)"

green: test-quick ## GREEN: Quick test run (TDD green phase)
	@echo "$(GREEN)🟢 GREEN: Make tests pass$(NC)"

refactor: test-unit ## REFACTOR: Run unit tests after refactoring
	@echo "$(BLUE)🔵 REFACTOR: Tests should still pass$(NC)"

# Continuous Integration simulation
ci: clean ## Run full CI pipeline locally
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║              Running Full CI Pipeline                      ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)1/4 Running unit tests...$(NC)"
	@./test-runner.sh unit
	@echo ""
	@echo "$(YELLOW)2/4 Running integration tests...$(NC)"
	@./test-runner.sh integration
	@echo ""
	@echo "$(YELLOW)3/4 Running security tests...$(NC)"
	@./test-runner.sh security
	@echo ""
	@echo "$(YELLOW)4/4 Generating coverage report...$(NC)"
	@./test-runner.sh coverage
	@echo ""
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║              ✓ CI Pipeline Complete                        ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(BLUE)View results: tests/output/dashboards/ (timestamped HTML files)$(NC)"

# Database management for tests (using podtest CLI)
test-db-status: ## Show test database status
	@./podtest db status

test-db-verify: ## Quick verification (exit code 0/1 for CI/CD)
	@./podtest db verify

test-db-migrate: ## Apply pending database migrations
	@./podtest db migrate

test-db-rebuild: ## 🔥 NUCLEAR: Drop everything and rebuild from scratch
	@./podtest db rebuild

test-validate: ## Validate test infrastructure is ready
	@./podtest validate

test-validate-fix: ## Validate and auto-fix issues
	@./podtest validate --fix

# Test Reports
test-report: ## Show latest test run summary
	@./podtest report latest

test-report-list: ## List recent test runs
	@./podtest report list

test-report-clean: ## Clean old test reports
	@./podtest report clean

# Legacy database commands (Docker-based)
test-db-up: ## Start test database (Docker)
	@docker-compose up -d postgres
	@echo "$(GREEN)✓ Test database started$(NC)"

test-db-down: ## Stop test database (Docker)
	@docker-compose down postgres
	@echo "$(GREEN)✓ Test database stopped$(NC)"

# Quality checks
lint: ## Run linting checks
	@echo "$(YELLOW)Running ruff...$(NC)"
	cd backend && ruff check app/
	@echo "$(GREEN)✓ Lint passed$(NC)"

format: ## Format code with black
	@echo "$(YELLOW)Running black...$(NC)"
	cd backend && black app/ tests/
	@echo "$(GREEN)✓ Code formatted$(NC)"

type-check: ## Run type checking with mypy
	@echo "$(YELLOW)Running mypy...$(NC)"
	cd backend && mypy app/
	@echo "$(GREEN)✓ Type check passed$(NC)"

quality: lint type-check test-unit ## Run all quality checks
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║              ✓ All Quality Checks Passed                   ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"
