.PHONY: help venv install lint format type-check quality clean clean-all test-check allure-unit allure-integration allure-all allure-serve allure-report allure-clean allure-integration-models allure-integration-services allure-integration-api allure-integration-auth allure-integration-tasks allure-integration-workers test-file e2e e2e-headed e2e-debug e2e-ui e2e-clean e2e-check

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

# Virtual environment
VENV := .venv
PYTHON := $(shell if [ -d "$(VENV)" ]; then echo "$(VENV)/bin/python"; else echo "python"; fi)
PYTEST := $(shell if [ -d "$(VENV)" ]; then echo "$(VENV)/bin/pytest"; else echo "python -m pytest"; fi)

# Allure paths
ALLURE_RESULTS = backend/tests/allure-results
ALLURE_REPORT = backend/tests/allure-report
FILTER ?=

# =============================================================================
# HELP
# =============================================================================

help: ## Show this help message
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║         PodForger - Testcontainers + Allure Stack          ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)📦 Setup:$(NC)"
	@echo "  $(GREEN)make install$(NC)              Install dependencies"
	@echo "  $(GREEN)make test-check$(NC)           Verify test dependencies"
	@echo ""
	@echo "$(YELLOW)🧪 Testing (Testcontainers + Allure):$(NC)"
	@echo "  $(GREEN)make allure-unit$(NC)          Run unit tests"
	@echo "  $(GREEN)make allure-integration$(NC)   Run all integration tests"
	@echo "  $(GREEN)make allure-all$(NC)           Run unit + integration"
	@echo ""
	@echo "$(YELLOW)🧪 Integration Tests by Module:$(NC)"
	@echo "  $(GREEN)make allure-integration-api$(NC)       API tests"
	@echo "  $(GREEN)make allure-integration-services$(NC)  Service tests"
	@echo "  $(GREEN)make allure-integration-models$(NC)    Model tests"
	@echo "  $(GREEN)make allure-integration-auth$(NC)      Auth tests"
	@echo "  $(GREEN)make allure-integration-tasks$(NC)     Task tests"
	@echo "  $(GREEN)make allure-integration-workers$(NC)   Worker tests"
	@echo ""
	@echo "$(YELLOW)📊 Reports:$(NC)"
	@echo "  $(GREEN)make allure-serve$(NC)         Start Allure dashboard"
	@echo "  $(GREEN)make allure-report$(NC)        Generate static HTML report"
	@echo "  $(GREEN)make allure-clean$(NC)         Clean Allure artifacts"
	@echo ""
	@echo "$(YELLOW)🔧 Quality:$(NC)"
	@echo "  $(GREEN)make lint$(NC)                 Run ruff linting"
	@echo "  $(GREEN)make format$(NC)               Format code with black"
	@echo "  $(GREEN)make type-check$(NC)           Run mypy type checking"
	@echo "  $(GREEN)make quality$(NC)              Run all quality checks"
	@echo ""
	@echo "$(YELLOW)🧹 Cleanup:$(NC)"
	@echo "  $(GREEN)make clean$(NC)                Clean test artifacts"
	@echo "  $(GREEN)make clean-all$(NC)            Clean everything including venv"
	@echo ""
	@echo "$(YELLOW)🌐 E2E Tests (Playwright + Testcontainers):$(NC)"
	@echo "  $(GREEN)make e2e$(NC)                  Run all E2E tests (headless)"
	@echo "  $(GREEN)make e2e-headed$(NC)           Run E2E tests with browser visible"
	@echo "  $(GREEN)make e2e-debug$(NC)            Run E2E tests in debug mode"
	@echo "  $(GREEN)make e2e-ui$(NC)               Open Playwright UI"
	@echo "  $(GREEN)make e2e-check$(NC)            Verify E2E dependencies"
	@echo "  $(GREEN)make e2e-clean$(NC)            Clean E2E test artifacts"
	@echo ""
	@echo "$(YELLOW)🔍 Utilities:$(NC)"
	@echo "  $(GREEN)make test-file FILE=path$(NC)  Run single test file"
	@echo "  $(GREEN)make allure-integration FILTER=keyword$(NC)  Filter tests"
	@echo ""
	@echo "$(YELLOW)💡 Quick Start:$(NC)"
	@echo "  1. make install          # Install dependencies"
	@echo "  2. make test-check       # Verify Docker + Allure"
	@echo "  3. make allure-all       # Run all tests"
	@echo "  4. make allure-serve     # View results dashboard"
	@echo ""

# =============================================================================
# SETUP
# =============================================================================

venv: ## Create virtual environment
	@if [ ! -d "$(VENV)" ]; then \
		echo "$(BLUE)Creating virtual environment...$(NC)"; \
		python3 -m venv $(VENV); \
		echo "$(GREEN)✓ Virtual environment created at $(VENV)$(NC)"; \
	else \
		echo "$(GREEN)✓ Virtual environment already exists$(NC)"; \
	fi

install: venv ## Install all dependencies
	@echo "$(BLUE)Installing dependencies...$(NC)"
	@bash -c "$(VENV)/bin/pip install --upgrade pip"
	@bash -c "$(VENV)/bin/pip install -r backend/requirements.txt"
	@bash -c "$(VENV)/bin/pip install -r backend/requirements-test.txt"
	@echo "$(GREEN)✓ Dependencies installed$(NC)"
	@echo ""
	@echo "$(YELLOW)Next steps:$(NC)"
	@echo "  $(GREEN)make test-check$(NC)           Verify Docker + Allure"
	@echo "  $(GREEN)make allure-integration$(NC)   Run tests"

# =============================================================================
# TEST DEPENDENCIES CHECK
# =============================================================================

test-check: ## Verify test dependencies (Docker, Allure CLI, testcontainers)
	@echo "$(BLUE)Checking test dependencies...$(NC)"
	@command -v docker >/dev/null 2>&1 || { echo "$(RED)✗ Docker not found$(NC)"; exit 1; }
	@docker info >/dev/null 2>&1 || { echo "$(RED)✗ Docker not running$(NC)"; exit 1; }
	@echo "$(GREEN)✓ Docker$(NC)"
	@command -v allure >/dev/null 2>&1 || { echo "$(RED)✗ Allure not found. Run: npm install -g allure-commandline$(NC)"; exit 1; }
	@echo "$(GREEN)✓ Allure CLI$(NC)"
	@cd backend && .venv/bin/python -c "import testcontainers" 2>/dev/null || { echo "$(RED)✗ testcontainers not installed$(NC)"; exit 1; }
	@echo "$(GREEN)✓ testcontainers$(NC)"
	@cd backend && .venv/bin/python -c "import allure" 2>/dev/null || { echo "$(RED)✗ allure-pytest not installed$(NC)"; exit 1; }
	@echo "$(GREEN)✓ allure-pytest$(NC)"
	@echo ""
	@echo "$(GREEN)All test dependencies OK!$(NC)"

# =============================================================================
# UNIT TESTS
# =============================================================================

allure-unit: ## Run unit tests with Allure reporting
	@echo "$(BLUE)Running unit tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/unit/ \
		--alluredir=tests/allure-results \
		$(if $(FILTER),-k "$(FILTER)",) \
		-v --tb=short --no-cov
	@echo "$(GREEN)✓ Unit tests complete. Run 'make allure-serve' to view report.$(NC)"

# =============================================================================
# INTEGRATION TESTS (Testcontainers)
# =============================================================================

allure-integration: ## Run all integration tests with Testcontainers + Allure
	@echo "$(BLUE)Running integration tests with Testcontainers...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/ \
		--alluredir=tests/allure-results \
		$(if $(FILTER),-k "$(FILTER)",) \
		-v --tb=short --no-cov
	@echo "$(GREEN)✓ Integration tests complete. Run 'make allure-serve' to view report.$(NC)"

allure-integration-models: ## Run model integration tests
	@echo "$(BLUE)Running models tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/models/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Models tests complete.$(NC)"

allure-integration-services: ## Run service integration tests
	@echo "$(BLUE)Running services tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/services/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Services tests complete.$(NC)"

allure-integration-api: ## Run API integration tests
	@echo "$(BLUE)Running API tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/api/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ API tests complete.$(NC)"

allure-integration-auth: ## Run auth integration tests
	@echo "$(BLUE)Running auth tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/auth/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Auth tests complete.$(NC)"

allure-integration-tasks: ## Run task integration tests
	@echo "$(BLUE)Running tasks tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/tasks/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Tasks tests complete.$(NC)"

allure-integration-workers: ## Run worker integration tests
	@echo "$(BLUE)Running workers tests...$(NC)"
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/workers/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Workers tests complete.$(NC)"

allure-all: allure-unit allure-integration ## Run all tests (unit + integration)

# =============================================================================
# ALLURE REPORTING
# =============================================================================

allure-serve: ## Start Allure report server (interactive dashboard)
	@echo "$(BLUE)Starting Allure dashboard...$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to stop$(NC)"
	@echo "$(GREEN)Open in browser: http://localhost:9999$(NC)"
	@allure serve $(ALLURE_RESULTS) --host 0.0.0.0 --port 9999

allure-report: ## Generate static Allure HTML report
	@echo "$(BLUE)Generating Allure report...$(NC)"
	@allure generate $(ALLURE_RESULTS) -o $(ALLURE_REPORT) --clean
	@echo "$(GREEN)✓ Report: $(ALLURE_REPORT)/index.html$(NC)"
	@echo "$(YELLOW)Serve with: cd $(ALLURE_REPORT) && python3 -m http.server 9999$(NC)"

allure-clean: ## Clean Allure results and reports
	@echo "$(YELLOW)Cleaning Allure artifacts...$(NC)"
	@rm -rf $(ALLURE_RESULTS) $(ALLURE_REPORT)
	@echo "$(GREEN)✓ Allure artifacts cleaned$(NC)"

# =============================================================================
# UTILITIES
# =============================================================================

test-file: ## Run a single test file (usage: make test-file FILE=tests/path/to/test.py)
	@if [ -z "$(FILE)" ]; then \
		echo "$(YELLOW)Usage: make test-file FILE=tests/path/to/test_file.py$(NC)"; \
		exit 1; \
	fi
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest $(FILE) --alluredir=tests/allure-results -v --tb=short --no-cov

# =============================================================================
# QUALITY CHECKS
# =============================================================================

lint: ## Run linting checks with ruff
	@echo "$(BLUE)Running ruff...$(NC)"
	cd backend && ruff check app/
	@echo "$(GREEN)✓ Lint passed$(NC)"

format: ## Format code with ruff (faster than black)
	@echo "$(BLUE)Running ruff format...$(NC)"
	cd backend && ruff format app/ tests/
	@echo "$(GREEN)✓ Code formatted$(NC)"

type-check: ## Run type checking with mypy
	@echo "$(BLUE)Running mypy...$(NC)"
	cd backend && mypy app/
	@echo "$(GREEN)✓ Type check passed$(NC)"

quality: lint type-check allure-unit ## Run all quality checks (lint + types + unit tests)
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║              ✓ All Quality Checks Passed                   ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"

# =============================================================================
# CLEANUP
# =============================================================================

clean: ## Clean test artifacts
	@echo "$(YELLOW)Cleaning test artifacts...$(NC)"
	@rm -rf $(ALLURE_RESULTS) $(ALLURE_REPORT)
	@rm -rf backend/.pytest_cache backend/tests/.pytest_cache
	@rm -rf backend/.coverage backend/htmlcov
	@find backend -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)✓ Test artifacts cleaned$(NC)"

clean-all: clean ## Clean everything including virtual environment
	@echo "$(YELLOW)Cleaning virtual environment...$(NC)"
	@rm -rf $(VENV)
	@echo "$(GREEN)✓ Everything cleaned$(NC)"

# =============================================================================
# E2E TESTS (Playwright + Testcontainers)
# =============================================================================

# E2E test artifacts
E2E_RESULTS = frontend/test-results
E2E_REPORT = frontend/playwright-report
E2E_TEMP = .e2e-temp

e2e-check: ## Verify E2E test dependencies
	@echo "$(BLUE)Checking E2E test dependencies...$(NC)"
	@command -v docker >/dev/null 2>&1 || { echo "$(RED)✗ Docker not found$(NC)"; exit 1; }
	@docker info >/dev/null 2>&1 || { echo "$(RED)✗ Docker not running$(NC)"; exit 1; }
	@echo "$(GREEN)✓ Docker$(NC)"
	@command -v docker-compose >/dev/null 2>&1 || { echo "$(RED)✗ docker-compose not found$(NC)"; exit 1; }
	@echo "$(GREEN)✓ docker-compose$(NC)"
	@test -f docker-compose.e2e.yml || { echo "$(RED)✗ docker-compose.e2e.yml not found$(NC)"; exit 1; }
	@echo "$(GREEN)✓ docker-compose.e2e.yml$(NC)"
	@cd frontend && test -f node_modules/.bin/playwright || { echo "$(RED)✗ Playwright not installed. Run: cd frontend && npm install$(NC)"; exit 1; }
	@echo "$(GREEN)✓ Playwright$(NC)"
	@test -f frontend/tests/e2e/global-setup.ts || { echo "$(RED)✗ global-setup.ts not found$(NC)"; exit 1; }
	@echo "$(GREEN)✓ global-setup.ts$(NC)"
	@test -f frontend/tests/e2e/global-teardown.ts || { echo "$(RED)✗ global-teardown.ts not found$(NC)"; exit 1; }
	@echo "$(GREEN)✓ global-teardown.ts$(NC)"
	@echo ""
	@echo "$(GREEN)All E2E dependencies OK!$(NC)"
	@echo ""
	@echo "$(YELLOW)⚠️  Note: E2E tests will:$(NC)"
	@echo "   - Start a PostgreSQL container (Testcontainers)"
	@echo "   - Run Alembic migrations on isolated database"
	@echo "   - Start E2E Docker stack (frontend:3033, backend:8088)"
	@echo "   - Execute Playwright tests"
	@echo "   - Clean up all containers on completion"

e2e: ## Run all E2E tests (headless, isolated environment)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║         PodForger E2E Tests - Isolated Environment         ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)⚠️  This will start an isolated E2E stack:$(NC)"
	@echo "   Frontend: http://localhost:3033"
	@echo "   Backend:  http://localhost:8088"
	@echo "   Database: Testcontainers PostgreSQL (random port)"
	@echo ""
	cd frontend && npx playwright test --project=chromium
	@echo ""
	@echo "$(GREEN)✓ E2E tests complete!$(NC)"
	@echo "$(YELLOW)View report: make e2e-report$(NC)"

e2e-headed: ## Run E2E tests with browser visible
	@echo "$(BLUE)Running E2E tests with visible browser...$(NC)"
	cd frontend && npx playwright test --project=chromium --headed

e2e-debug: ## Run E2E tests in debug mode (step through tests)
	@echo "$(BLUE)Running E2E tests in debug mode...$(NC)"
	cd frontend && npx playwright test --project=chromium --debug

e2e-ui: ## Open Playwright Test UI (interactive mode)
	@echo "$(BLUE)Opening Playwright UI...$(NC)"
	@echo "$(YELLOW)Note: The E2E stack will start when you run tests$(NC)"
	cd frontend && npx playwright test --ui

e2e-report: ## Open E2E test report
	@echo "$(BLUE)Opening E2E test report...$(NC)"
	cd frontend && npx playwright show-report

e2e-clean: ## Clean E2E test artifacts and containers
	@echo "$(YELLOW)Cleaning E2E test artifacts...$(NC)"
	@# Stop any running E2E containers
	@docker-compose -f docker-compose.e2e.yml -p podforger-e2e down -v --remove-orphans 2>/dev/null || true
	@# Remove any orphaned E2E postgres containers
	@docker ps -a --filter "name=podforger-e2e" --format "{{.ID}}" | xargs -r docker rm -f 2>/dev/null || true
	@# Clean E2E network
	@docker network rm podforger-e2e-network 2>/dev/null || true
	@# Clean test result directories
	@rm -rf $(E2E_RESULTS) $(E2E_REPORT) $(E2E_TEMP)
	@echo "$(GREEN)✓ E2E artifacts cleaned$(NC)"
