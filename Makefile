.PHONY: help venv install lint format type-check quality clean clean-all test-check allure-unit allure-integration allure-all allure-serve allure-report allure-clean allure-integration-models allure-integration-services allure-integration-api allure-integration-auth allure-integration-tasks allure-integration-workers test-file e2e e2e-headed e2e-debug e2e-ui e2e-clean e2e-check e2e-build e2e-rebuild e2e-file e2e-grep e2e-auth e2e-wizard e2e-billing e2e-podcasts e2e-episodes e2e-library e2e-dashboard e2e-schedules e2e-settings e2e-user e2e-admin e2e-landing e2e-journeys e2e-accessibility e2e-mobile e2e-visual e2e-security e2e-theme e2e-debug-specs e2e-misc e2e-quick e2e-critical e2e-smoke e2e-health e2e-logs e2e-stats security security-deps security-deps-all security-secrets security-iac security-image-backend security-image-frontend security-all security-report schema-docs schema-diagram schema-html schema-serve schema-check schema-clean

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
	@echo "  $(GREEN)make e2e-build$(NC)            Build E2E Docker images"
	@echo "  $(GREEN)make e2e-rebuild$(NC)          Clean and rebuild E2E from scratch"
	@echo "  $(GREEN)make e2e-check$(NC)            Verify E2E dependencies"
	@echo "  $(GREEN)make e2e-clean$(NC)            Clean E2E test artifacts"
	@echo ""
	@echo "$(YELLOW)🎯 E2E Modular Testing:$(NC)"
	@echo "  $(GREEN)make e2e-file FILE=path$(NC)   Run single E2E test file"
	@echo "  $(GREEN)make e2e-grep PATTERN=text$(NC) Run tests matching pattern"
	@echo ""
	@echo "$(YELLOW)🚀 E2E Quick Tests (Fast Feedback):$(NC)"
	@echo "  $(GREEN)make e2e-smoke$(NC)            Critical smoke tests (~3 min)"
	@echo "  $(GREEN)make e2e-quick$(NC)            Quick pre-commit suite (~5 min)"
	@echo "  $(GREEN)make e2e-critical$(NC)         Business-critical features (~15 min)"
	@echo ""
	@echo "$(YELLOW)📦 E2E Feature Tests (Core Business):$(NC)"
	@echo "  $(GREEN)make e2e-auth$(NC)             Authentication, login, registration, logout"
	@echo "  $(GREEN)make e2e-billing$(NC)          Billing, packages, Stripe, subscriptions"
	@echo "  $(GREEN)make e2e-podcasts$(NC)         Podcast management & settings"
	@echo "  $(GREEN)make e2e-episodes$(NC)         Episode creation & playback"
	@echo "  $(GREEN)make e2e-wizard$(NC)           Podcast creation wizard (all steps)"
	@echo "  $(GREEN)make e2e-library$(NC)          Library & discovery"
	@echo "  $(GREEN)make e2e-dashboard$(NC)        Dashboard overview & interactions"
	@echo "  $(GREEN)make e2e-schedules$(NC)        Schedule calendar & management"
	@echo "  $(GREEN)make e2e-settings$(NC)         User settings & preferences"
	@echo "  $(GREEN)make e2e-user$(NC)             Notifications, usage, feedback, account"
	@echo ""
	@echo "$(YELLOW)🛠️  E2E Administrative Tests:$(NC)"
	@echo "  $(GREEN)make e2e-admin$(NC)            Admin panel, users, task queue"
	@echo "  $(GREEN)make e2e-landing$(NC)          Landing pages, legal, public content"
	@echo "  $(GREEN)make e2e-journeys$(NC)         Complete user journey workflows"
	@echo ""
	@echo "$(YELLOW)🔍 E2E Quality & Visual Tests:$(NC)"
	@echo "  $(GREEN)make e2e-accessibility$(NC)    WCAG 2.1 AA compliance"
	@echo "  $(GREEN)make e2e-mobile$(NC)           Mobile viewport & responsive"
	@echo "  $(GREEN)make e2e-visual$(NC)           Visual regression tests"
	@echo "  $(GREEN)make e2e-theme$(NC)            UI themes, styling, navigation"
	@echo "  $(GREEN)make e2e-security$(NC)         Security headers & protection"
	@echo ""
	@echo "$(YELLOW)🔧 E2E Debug & Misc Tests:$(NC)"
	@echo "  $(GREEN)make e2e-debug-specs$(NC)      Debug/diagnostic tests (dev only)"
	@echo "  $(GREEN)make e2e-misc$(NC)             Miscellaneous tests"
	@echo ""
	@echo "$(YELLOW)🛠️  E2E Diagnostics:$(NC)"
	@echo "  $(GREEN)make e2e-health$(NC)           Check E2E environment health"
	@echo "  $(GREEN)make e2e-logs$(NC)             Show E2E container logs"
	@echo "  $(GREEN)make e2e-stats$(NC)            Show E2E container stats"
	@echo ""
	@echo "$(YELLOW)🔒 Security Scanning (Trivy):$(NC)"
	@echo "  $(GREEN)make security$(NC)            Quick scan (deps + secrets)"
	@echo "  $(GREEN)make security-deps$(NC)       Scan dependencies for CVEs"
	@echo "  $(GREEN)make security-secrets$(NC)    Scan for leaked secrets"
	@echo "  $(GREEN)make security-iac$(NC)        Scan Dockerfiles for issues"
	@echo "  $(GREEN)make security-all$(NC)        Run all security scans"
	@echo "  $(GREEN)make security-report$(NC)     Generate JSON report"
	@echo ""
	@echo "$(YELLOW)📊 Database Documentation:$(NC)"
	@echo "  $(GREEN)make schema-docs$(NC)          Generate Mermaid ERD diagram"
	@echo "  $(GREEN)make schema-diagram$(NC)       Update Mermaid ERD from models"
	@echo "  $(GREEN)make schema-html$(NC)          Generate SchemaSpy HTML (requires Docker)"
	@echo "  $(GREEN)make schema-serve$(NC)         Serve HTML docs at port 8080"
	@echo "  $(GREEN)make schema-check$(NC)         Validate docs are current"
	@echo "  $(GREEN)make schema-clean$(NC)         Clean generated docs"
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
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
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
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/ \
		--alluredir=tests/allure-results \
		$(if $(FILTER),-k "$(FILTER)",) \
		-v --tb=short --no-cov
	@echo "$(GREEN)✓ Integration tests complete. Run 'make allure-serve' to view report.$(NC)"

allure-integration-models: ## Run model integration tests
	@echo "$(BLUE)Running models tests...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/models/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Models tests complete.$(NC)"

allure-integration-services: ## Run service integration tests
	@echo "$(BLUE)Running services tests...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/services/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Services tests complete.$(NC)"

allure-integration-api: ## Run API integration tests
	@echo "$(BLUE)Running API tests...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/api/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ API tests complete.$(NC)"

allure-integration-auth: ## Run auth integration tests
	@echo "$(BLUE)Running auth tests...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/auth/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Auth tests complete.$(NC)"

allure-integration-tasks: ## Run task integration tests
	@echo "$(BLUE)Running tasks tests...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/tasks/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Tasks tests complete.$(NC)"

allure-integration-workers: ## Run worker integration tests
	@echo "$(BLUE)Running workers tests...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	cd backend && .venv/bin/pytest tests/integration/workers/ \
		--alluredir=tests/allure-results -v --tb=short --no-cov
	@echo "$(GREEN)✓ Workers tests complete.$(NC)"

allure-all: ## Run all tests (unit + integration) with single cleanup
	@echo "$(BLUE)Running all tests (unit + integration)...$(NC)"
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
	@mkdir -p $(ALLURE_RESULTS)
	@echo "$(BLUE)Running unit tests...$(NC)"
	cd backend && .venv/bin/pytest tests/unit/ \
		--alluredir=tests/allure-results \
		-v --tb=short --no-cov
	@echo "$(BLUE)Running integration tests...$(NC)"
	cd backend && .venv/bin/pytest tests/integration/ \
		--alluredir=tests/allure-results \
		-v --tb=short --no-cov
	@echo "$(GREEN)✓ All tests complete. Run 'make allure-serve' to view report.$(NC)"

# =============================================================================
# ALLURE REPORTING
# =============================================================================

allure-serve: ## Start Allure report server (interactive dashboard)
	@echo "$(BLUE)Starting Allure dashboard...$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to stop$(NC)"
	@echo "$(GREEN)Open in browser: http://localhost:9999$(NC)"
	@echo "$(YELLOW)Note: Browser auto-open not supported on WSL - open URL manually$(NC)"
	@allure serve $(ALLURE_RESULTS) --host 0.0.0.0 --port 9999 2>&1 | grep -v "UnsupportedOperationException" | grep -v "checkActionSupport" | grep -v "browse" | grep -v "openBrowser" | grep -v "Commands.open" | grep -v "Commands.serve" | grep -v "CommandLine.run" | grep -v "Optional.orElseGet" | grep -v "CommandLine.main" || true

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
	@echo "$(YELLOW)Cleaning old Allure results...$(NC)"
	@find $(ALLURE_RESULTS) -type f -delete 2>/dev/null || true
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

# ============================================================================
# E2E Test Modules & Diagnostics (Added 2026-01-01)
# ============================================================================

e2e-file: ## Run a single E2E test file (Usage: make e2e-file FILE=tests/e2e/specs/auth.spec.ts)
	@if [ -z "$(FILE)" ]; then \
		echo "$(RED)Error: FILE parameter required$(NC)"; \
		echo "Usage: make e2e-file FILE=tests/e2e/specs/auth-nextauth.spec.ts"; \
		exit 1; \
	fi
	@echo "$(BLUE)Running single test file: $(FILE)$(NC)"
	cd frontend && npx playwright test --project=chromium $(FILE)

e2e-grep: ## Run tests matching a pattern (Usage: make e2e-grep PATTERN="login")
	@if [ -z "$(PATTERN)" ]; then \
		echo "$(RED)Error: PATTERN parameter required$(NC)"; \
		echo "Usage: make e2e-grep PATTERN=\"should login\""; \
		exit 1; \
	fi
	@echo "$(BLUE)Running tests matching: $(PATTERN)$(NC)"
	cd frontend && npx playwright test --project=chromium --grep "$(PATTERN)"

e2e-verbose: ## Run E2E test with verbose logging (Usage: make e2e-verbose FILE=...)
	@if [ -z "$(FILE)" ]; then \
		echo "$(RED)Error: FILE parameter required$(NC)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Running with verbose logging: $(FILE)$(NC)"
	cd frontend && DEBUG=pw:api npx playwright test --project=chromium $(FILE) --reporter=line

e2e-single: ## Run E2E test with single worker (no concurrency - diagnose races)
	@if [ -z "$(FILE)" ]; then \
		echo "$(RED)Error: FILE parameter required$(NC)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Running with single worker (no concurrency): $(FILE)$(NC)"
	cd frontend && npx playwright test --project=chromium --workers=1 $(FILE)

e2e-slow: ## Run E2E test headed with slowMo for visual debugging
	@if [ -z "$(FILE)" ]; then \
		echo "$(RED)Error: FILE parameter required$(NC)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Running headed with 500ms slowMo: $(FILE)$(NC)"
	cd frontend && npx playwright test --project=chromium --headed --slow-mo=500 $(FILE)

# ============================================================================
# E2E Module-Specific Test Targets
# ============================================================================
# These modules provide complete coverage of all E2E tests.
# Running any subset of modules will run all tests without overlap when combined.

# --- Feature Modules (Core Business Features) ---

e2e-auth: ## Run authentication tests (login, registration, password reset, email verification, logout)
	@echo "$(BLUE)Running authentication tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/auth*.spec.ts \
		tests/e2e/specs/email-verification.spec.ts \
		tests/e2e/specs/logout.spec.ts \
		tests/e2e/specs/protected-routes.spec.ts \
		tests/e2e/specs/cover-auth-test.spec.ts \
		tests/e2e/specs/journeys/auth.spec.ts

e2e-billing: ## Run billing and payment tests (packages, subscriptions, upgrade flow)
	@echo "$(BLUE)Running billing & payment tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/billing*.spec.ts \
		tests/e2e/specs/*package*.spec.ts \
		tests/e2e/specs/*subscription*.spec.ts \
		tests/e2e/specs/*pricing*.spec.ts \
		tests/e2e/specs/upgrade-flow.spec.ts \
		tests/e2e/specs/tier.spec.ts \
		tests/e2e/specs/journeys/subscription-upgrade.spec.ts

e2e-podcasts: ## Run podcast management tests (create, edit, settings, casters)
	@echo "$(BLUE)Running podcast tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/podcast*.spec.ts \
		tests/e2e/specs/f058-podcast-edit-flow.spec.ts \
		tests/e2e/specs/caster-voice-sample.spec.ts \
		tests/e2e/specs/llm-description.spec.ts \
		tests/e2e/specs/podcasts-list.spec.ts \
		tests/e2e/specs/journeys/podcast-creation.spec.ts \
		--grep-invert "wizard"

e2e-episodes: ## Run episode creation and management tests
	@echo "$(BLUE)Running episode tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/episode*.spec.ts \
		tests/e2e/specs/content*.spec.ts \
		tests/e2e/specs/f025-episode-publishing.spec.ts \
		tests/e2e/specs/test_episode_details.spec.ts \
		tests/e2e/specs/journeys/episode-playback.spec.ts

e2e-wizard: ## Run podcast creation wizard tests (all 5 steps)
	@echo "$(BLUE)Running podcast wizard tests...$(NC)"
	cd frontend && npx playwright test --project=chromium tests/e2e/specs/podcast-wizard*.spec.ts

e2e-library: ## Run library, discovery, and subscription tests
	@echo "$(BLUE)Running library & discovery tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/library*.spec.ts \
		tests/e2e/specs/*discover*.spec.ts \
		tests/e2e/specs/*browse*.spec.ts \
		tests/e2e/specs/subscriptions.spec.ts

e2e-dashboard: ## Run dashboard tests (overview, interactions, loading states)
	@echo "$(BLUE)Running dashboard tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/dashboard*.spec.ts \
		tests/e2e/specs/check-dashboard-ui.spec.ts

e2e-schedules: ## Run schedule management tests (calendar, history, logo)
	@echo "$(BLUE)Running schedule tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/schedule*.spec.ts \
		tests/e2e/specs/schedules*.spec.ts \
		tests/e2e/specs/journeys/schedule-management.spec.ts

e2e-settings: ## Run settings tests (preferences, tabs, persistence)
	@echo "$(BLUE)Running settings tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/settings*.spec.ts \
		tests/e2e/specs/journeys/settings.spec.ts

e2e-user: ## Run user feature tests (notifications, usage, feedback, account)
	@echo "$(BLUE)Running user feature tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/notifications.spec.ts \
		tests/e2e/specs/usage*.spec.ts \
		tests/e2e/specs/feedback.spec.ts \
		tests/e2e/specs/user-deletion.spec.ts

# --- Administrative & Infrastructure Modules ---

e2e-admin: ## Run admin panel tests (dashboard, users, task queue)
	@echo "$(BLUE)Running admin tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/admin*.spec.ts \
		tests/e2e/specs/task-queue*.spec.ts

e2e-landing: ## Run landing page and public tests (homepage, legal, about, contact, pricing, sample podcasts)
	@echo "$(BLUE)Running landing & public tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/landing*.spec.ts \
		tests/e2e/specs/public*.spec.ts \
		tests/e2e/specs/sample*.spec.ts \
		tests/e2e/specs/legal-pages.spec.ts \
		tests/e2e/specs/about-page.spec.ts \
		tests/e2e/specs/contact-page.spec.ts \
		tests/e2e/specs/pricing-page.spec.ts

e2e-journeys: ## Run complete user journey tests (full workflows)
	@echo "$(BLUE)Running user journey tests...$(NC)"
	cd frontend && npx playwright test --project=chromium tests/e2e/specs/journeys/

# --- Quality & Visual Modules ---

e2e-accessibility: ## Run accessibility compliance tests (WCAG 2.1 AA)
	@echo "$(BLUE)Running accessibility tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/accessibility.spec.ts \
		tests/e2e/specs/accessibility/

e2e-mobile: ## Run mobile viewport tests (responsive design)
	@echo "$(BLUE)Running mobile viewport tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		--grep "mobile|Mobile|viewport|responsive"

e2e-visual: ## Run visual regression tests
	@echo "$(BLUE)Running visual regression tests...$(NC)"
	cd frontend && ENABLE_VISUAL_TESTS=true npx playwright test --project=chromium tests/e2e/specs/visual/

e2e-theme: ## Run UI/theme tests (styling, theme switching, design consistency)
	@echo "$(BLUE)Running UI/theme tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/theme*.spec.ts \
		tests/e2e/specs/ui-styling-fixes.spec.ts \
		tests/e2e/specs/design-consistency-verification.spec.ts \
		tests/e2e/specs/sidebar-navigation.spec.ts \
		tests/e2e/specs/authenticated-header.spec.ts

e2e-security: ## Run security tests (headers, auth protection)
	@echo "$(BLUE)Running security tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/security-headers.spec.ts

# --- Debug & Miscellaneous Modules ---

e2e-debug-specs: ## Run debug/diagnostic tests (API, network, session - typically for development)
	@echo "$(BLUE)Running debug tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/debug*.spec.ts

e2e-misc: ## Run miscellaneous tests (cover image, error pages, quick checks)
	@echo "$(BLUE)Running miscellaneous tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/cover-image-proxy.spec.ts \
		tests/e2e/specs/error-pages.spec.ts \
		tests/e2e/specs/quick-error-check.spec.ts

# --- Quick Test Suites ---

e2e-smoke: ## Run critical smoke tests (fastest feedback - ~3 min)
	@echo "$(BLUE)Running smoke tests (critical paths only)...$(NC)"
	cd frontend && npx playwright test --project=chromium --grep "@smoke|Landing Page|should login successfully"

e2e-quick: ## Run quick pre-commit tests (~5 min)
	@echo "$(BLUE)Running quick pre-commit tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/auth-nextauth.spec.ts \
		tests/e2e/specs/landing*.spec.ts \
		tests/e2e/specs/check-dashboard-ui.spec.ts

e2e-critical: ## Run business-critical feature tests (~15 min)
	@echo "$(BLUE)Running critical feature tests...$(NC)"
	cd frontend && npx playwright test --project=chromium \
		tests/e2e/specs/auth*.spec.ts \
		tests/e2e/specs/billing*.spec.ts \
		tests/e2e/specs/podcast-wizard*.spec.ts \
		tests/e2e/specs/episode-*.spec.ts

# Diagnostic helpers
e2e-health: ## Check E2E environment health
	@echo "$(BLUE)Checking E2E environment health...$(NC)"
	@echo ""
	@echo "$(YELLOW)Frontend (http://localhost:3033):$(NC)"
	@curl -s -o /dev/null -w "  Status: %{http_code}, Time: %{time_total}s\n" http://localhost:3033 || echo "  $(RED)Not reachable$(NC)"
	@echo ""
	@echo "$(YELLOW)Backend (http://localhost:8088):$(NC)"
	@curl -s -o /dev/null -w "  Status: %{http_code}, Time: %{time_total}s\n" http://localhost:8088/health || echo "  $(RED)Not reachable$(NC)"
	@echo ""
	@echo "$(YELLOW)Backend API (http://localhost:8088/api/v1):$(NC)"
	@curl -s -o /dev/null -w "  Status: %{http_code}, Time: %{time_total}s\n" http://localhost:8088/api/v1/pricing || echo "  $(RED)Not reachable$(NC)"
	@echo ""
	@echo "$(YELLOW)Container Status:$(NC)"
	@docker-compose -f docker-compose.e2e.yml -p podforger-e2e ps

e2e-logs: ## Show E2E container logs (Usage: make e2e-logs SERVICE=frontend|backend)
	@if [ -z "$(SERVICE)" ]; then \
		echo "$(YELLOW)Showing all E2E container logs...$(NC)"; \
		docker-compose -f docker-compose.e2e.yml -p podforger-e2e logs --tail=100; \
	else \
		echo "$(YELLOW)Showing e2e-$(SERVICE) logs...$(NC)"; \
		docker-compose -f docker-compose.e2e.yml -p podforger-e2e logs --tail=100 e2e-$(SERVICE); \
	fi

e2e-stats: ## Show E2E container resource usage
	@echo "$(BLUE)E2E Container Resource Usage:$(NC)"
	@docker stats --no-stream podforger-e2e-frontend podforger-e2e-backend 2>/dev/null || echo "$(YELLOW)E2E containers not running$(NC)"


e2e-build: ## Build E2E Docker images (run once or when code changes)
	@echo "$(BLUE)Building E2E Docker images...$(NC)"
	@echo "$(YELLOW)This takes ~3-5 minutes but only needs to be done when code changes$(NC)"
	cd "$(PWD)" && E2E_DATABASE_URL="postgresql://dummy:dummy@dummy:5432/dummy" \
		docker-compose -f docker-compose.e2e.yml -p podforger-e2e build
	@echo "$(GREEN)✓ E2E images built!$(NC)"
	@echo "$(YELLOW)Run 'make e2e' to execute tests (will be much faster now)$(NC)"

e2e-rebuild: e2e-clean e2e-build ## Clean and rebuild E2E environment from scratch
	@echo "$(GREEN)✓ E2E environment rebuilt from scratch$(NC)"

# =============================================================================
# SECURITY SCANNING (Trivy via Docker)
# =============================================================================

# Trivy Docker image and cache directory
TRIVY_IMAGE := aquasec/trivy:latest
TRIVY_CACHE := $(HOME)/.cache/trivy

# Create cache directory for faster subsequent scans
$(TRIVY_CACHE):
	@mkdir -p $(TRIVY_CACHE)

security: security-deps ## Quick security scan (dependencies only - fast)
	@echo "$(GREEN)✓ Quick security scan complete$(NC)"

security-deps: $(TRIVY_CACHE) ## Scan dependencies for known vulnerabilities (CVEs)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║            Trivy Dependency Vulnerability Scan             ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(YELLOW)Scanning backend (requirements.txt)...$(NC)"
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/backend:/project \
		$(TRIVY_IMAGE) fs /project \
		--scanners vuln \
		--severity HIGH,CRITICAL \
		--ignore-unfixed \
		--skip-dirs .venv,venv,__pycache__,tests \
		|| true
	@echo ""
	@echo "$(YELLOW)Scanning frontend (package.json)...$(NC)"
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/frontend:/project \
		$(TRIVY_IMAGE) fs /project \
		--scanners vuln \
		--severity HIGH,CRITICAL \
		--ignore-unfixed \
		--skip-dirs node_modules,.next,tests \
		|| true
	@echo ""
	@echo "$(YELLOW)Scanning TTS services...$(NC)"
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/tts_service:/project \
		$(TRIVY_IMAGE) fs /project \
		--scanners vuln \
		--severity HIGH,CRITICAL \
		--ignore-unfixed \
		|| true
	@echo ""
	@echo "$(GREEN)✓ Dependency scan complete$(NC)"
	@echo "$(YELLOW)Note: Run 'make security-deps-all' to see MEDIUM/LOW vulnerabilities$(NC)"

security-deps-all: $(TRIVY_CACHE) ## Scan dependencies including MEDIUM/LOW severity
	@echo "$(BLUE)Running full dependency scan (all severities)...$(NC)"
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/backend:/project \
		$(TRIVY_IMAGE) fs /project \
		--scanners vuln \
		--skip-dirs .venv,venv,__pycache__,tests

security-secrets: $(TRIVY_CACHE) ## Scan for leaked secrets in codebase (slow on WSL)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║              Trivy Secret Detection Scan                   ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(YELLOW)⚠️  Warning: This scan is slow on WSL due to filesystem access$(NC)"
	@echo "$(YELLOW)Scanning backend for secrets...$(NC)"
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/backend:/project \
		$(TRIVY_IMAGE) fs /project \
		--scanners secret \
		--skip-dirs .venv,venv,__pycache__,tests \
		|| true
	@echo "$(GREEN)✓ Secret scan complete$(NC)"

security-iac: $(TRIVY_CACHE) ## Scan Infrastructure as Code (Dockerfiles, docker-compose)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║           Trivy IaC Misconfiguration Scan                  ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(YELLOW)Scanning Dockerfiles...$(NC)"
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/backend/Dockerfile:/project/backend-Dockerfile:ro \
		-v $(PWD)/frontend/Dockerfile:/project/frontend-Dockerfile:ro \
		-v $(PWD)/docker-compose.yml:/project/docker-compose.yml:ro \
		$(TRIVY_IMAGE) config /project \
		--severity HIGH,CRITICAL,MEDIUM \
		|| true
	@echo "$(GREEN)✓ IaC scan complete$(NC)"

security-image-backend: $(TRIVY_CACHE) ## Scan backend Docker image for vulnerabilities
	@echo "$(BLUE)Scanning backend Docker image...$(NC)"
	@echo "$(YELLOW)Building image first...$(NC)"
	@docker build -t podforger-backend:scan -f backend/Dockerfile backend/
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v /var/run/docker.sock:/var/run/docker.sock \
		$(TRIVY_IMAGE) image \
		podforger-backend:scan \
		--severity HIGH,CRITICAL \
		--ignore-unfixed \
		|| true

security-image-frontend: $(TRIVY_CACHE) ## Scan frontend Docker image for vulnerabilities
	@echo "$(BLUE)Scanning frontend Docker image...$(NC)"
	@echo "$(YELLOW)Building image first...$(NC)"
	@docker build -t podforger-frontend:scan -f frontend/Dockerfile frontend/
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v /var/run/docker.sock:/var/run/docker.sock \
		$(TRIVY_IMAGE) image \
		podforger-frontend:scan \
		--severity HIGH,CRITICAL \
		--ignore-unfixed \
		|| true

security-all: security-deps security-iac ## Run all security scans (deps + IaC)
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║              ✓ All Security Scans Complete                 ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)Additional scans available:$(NC)"
	@echo "  make security-secrets         (slow on WSL)"
	@echo "  make security-image-backend   (requires image build)"
	@echo "  make security-image-frontend  (requires image build)"

security-report: $(TRIVY_CACHE) ## Generate JSON security report
	@echo "$(BLUE)Generating security report...$(NC)"
	@mkdir -p docs/security
	@docker run --rm \
		-v $(TRIVY_CACHE):/root/.cache/trivy \
		-v $(PWD)/backend:/project \
		$(TRIVY_IMAGE) fs /project \
		--scanners vuln \
		--skip-dirs .venv,venv,__pycache__,tests \
		--format json \
		--output /project/trivy-report.json \
		|| true
	@mv backend/trivy-report.json docs/security/ 2>/dev/null || true
	@echo "$(GREEN)✓ Report saved to docs/security/trivy-report.json$(NC)"

# =============================================================================
# DATABASE SCHEMA DOCUMENTATION
# =============================================================================

DOCS_DB_DIR := docs/database
SCHEMASPY_OUTPUT := $(DOCS_DB_DIR)/html
DB_PASSWORD ?= podforger_dev

.PHONY: schema-docs schema-diagram schema-html schema-serve schema-check schema-clean

schema-docs: schema-diagram ## Generate database schema documentation (Mermaid ERD)
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║           ✓ Schema Documentation Generated                 ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(YELLOW)For HTML docs with SchemaSpy, run: make schema-html$(NC)"

schema-diagram: ## Update Mermaid ERD diagram from SQLAlchemy models
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║           Generating Schema Diagram from Models            ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@cd backend && $(PYTHON) ../scripts/update_schema_docs.py
	@echo "$(GREEN)✓ Schema diagram updated: $(DOCS_DB_DIR)/schema.md$(NC)"

schema-html: ## Generate SchemaSpy HTML documentation (requires Docker + running DB)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║           Generating SchemaSpy Documentation               ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(YELLOW)Prerequisites: Docker running + PostgreSQL database running$(NC)"
	@mkdir -p $(SCHEMASPY_OUTPUT)
	@docker run --rm \
		-v $(PWD)/$(SCHEMASPY_OUTPUT):/output \
		--network host \
		schemaspy/schemaspy:latest \
		-t pgsql \
		-host localhost \
		-port 5432 \
		-db podforger \
		-u podforger \
		-p $(DB_PASSWORD) \
		-vizjs \
		-noimplied \
		|| (echo "$(RED)✗ SchemaSpy failed.$(NC)" && \
		    echo "$(YELLOW)Check: 1) Docker is running  2) PostgreSQL is running  3) Docker can pull images$(NC)" && \
		    exit 1)
	@echo "$(GREEN)✓ SchemaSpy documentation: $(SCHEMASPY_OUTPUT)/index.html$(NC)"

schema-serve: ## Serve SchemaSpy documentation locally (port 8080)
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║           Serving Database Documentation                   ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@if [ ! -d "$(SCHEMASPY_OUTPUT)" ]; then \
		echo "$(YELLOW)No HTML docs found. Run 'make schema-html' first.$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)Documentation available at: http://localhost:8080$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to stop$(NC)"
	@cd $(SCHEMASPY_OUTPUT) && python -m http.server 8080

schema-check: ## Validate schema documentation is current
	@echo "$(BLUE)Checking schema documentation...$(NC)"
	@cd backend && $(PYTHON) ../scripts/update_schema_docs.py
	@if git diff --quiet $(DOCS_DB_DIR)/schema.md 2>/dev/null; then \
		echo "$(GREEN)✓ Schema documentation is up to date$(NC)"; \
	else \
		echo "$(RED)✗ Schema documentation is out of date!$(NC)"; \
		echo "$(YELLOW)Run 'make schema-diagram' and commit the changes$(NC)"; \
		git diff $(DOCS_DB_DIR)/schema.md 2>/dev/null || true; \
		exit 1; \
	fi

schema-clean: ## Clean generated database documentation
	@echo "$(YELLOW)Cleaning database documentation...$(NC)"
	@rm -rf $(SCHEMASPY_OUTPUT)
	@echo "$(GREEN)✓ Cleaned SchemaSpy output$(NC)"

