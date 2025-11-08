.PHONY: help test test-unit test-integration test-security test-coverage test-quick test-watch test-failed test-verbose clean dashboard install

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(BLUE)║        PodForger Testing Commands - Quick Reference        ║$(NC)"
	@echo "$(BLUE)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo ""
	@echo "$(YELLOW)Testing Commands:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)Examples:$(NC)"
	@echo "  make test-unit          # Fast unit tests only"
	@echo "  make test-coverage      # Full test suite with coverage"
	@echo "  make dashboard          # Generate visual test dashboard"
	@echo ""

install: ## Install test dependencies
	@echo "$(BLUE)Installing test dependencies...$(NC)"
	cd backend && pip install pytest pytest-asyncio pytest-cov pytest-json-report pytest-watch httpx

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
	@python3 test-dashboard.py
	@echo ""
	@echo "$(GREEN)✓ Coverage reports generated:$(NC)"
	@echo "  📊 Dashboard: file://$(PWD)/backend/test-dashboard.html"
	@echo "  📈 Coverage:  file://$(PWD)/backend/htmlcov/index.html"

test-quick: ## Run tests without coverage (fastest)
	@./test-runner.sh quick

test-watch: ## Watch mode for TDD (auto-rerun on changes)
	@./test-runner.sh watch

test-failed: ## Re-run only previously failed tests
	@./test-runner.sh failed

test-verbose: ## Run tests with verbose output
	@./test-runner.sh verbose

dashboard: ## Generate test dashboard from last run
	@python3 test-dashboard.py
	@echo "$(GREEN)✓ Dashboard: file://$(PWD)/backend/test-dashboard.html$(NC)"

clean: ## Clean test artifacts and coverage data
	@echo "$(YELLOW)Cleaning test artifacts...$(NC)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf backend/htmlcov backend/.coverage backend/coverage.xml backend/coverage.json
	rm -rf backend/test-results.json backend/test-dashboard.html
	@echo "$(GREEN)✓ Cleaned$(NC)"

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
	@python3 test-dashboard.py
	@echo ""
	@echo "$(GREEN)╔════════════════════════════════════════════════════════════╗$(NC)"
	@echo "$(GREEN)║              ✓ CI Pipeline Complete                        ║$(NC)"
	@echo "$(GREEN)╚════════════════════════════════════════════════════════════╝$(NC)"
	@echo "$(BLUE)View results: file://$(PWD)/backend/test-dashboard.html$(NC)"

# Database management for tests
test-db-up: ## Start test database
	@docker-compose up -d postgres
	@echo "$(GREEN)✓ Test database started$(NC)"

test-db-down: ## Stop test database
	@docker-compose down postgres
	@echo "$(GREEN)✓ Test database stopped$(NC)"

test-db-reset: ## Reset test database
	@docker-compose down postgres -v
	@docker-compose up -d postgres
	@sleep 2
	@echo "$(GREEN)✓ Test database reset$(NC)"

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
