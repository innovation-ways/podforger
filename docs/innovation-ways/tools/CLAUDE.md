# Portable Tools

Development tooling that can be copied to new projects.

## Files

| File | Purpose |
|------|---------|
| `Makefile.template` | Testing and quality automation |

## Makefile Setup

1. Copy `Makefile.template` to project root as `Makefile`
2. Configure variables at top of file:
   - `PROJECT_NAME` - Your project identifier
   - `BACKEND_DIR` - Backend directory (default: `backend`)
   - `FRONTEND_DIR` - Frontend directory (default: `frontend`)
3. Run `make install` to set up dependencies
4. Run `make test-check` to verify setup

## Key Make Targets

| Command | Purpose |
|---------|---------|
| `make allure-unit` | Run unit tests with Allure |
| `make allure-integration` | Run integration tests |
| `make allure-all` | Run all backend tests |
| `make allure-serve` | View Allure dashboard |
| `make e2e` | Run E2E tests headless |
| `make e2e-headed` | Run E2E with visible browser |
| `make security` | Run security scans |
| `make quality` | Run all quality checks |

## Requirements

- Python 3.12+
- Node.js 20+
- Docker 24+
- Allure CLI (`npm install -g allure-commandline`)

## Related

- Detailed usage: `../process/15-TESTING_TOOLING_GUIDE.md`
- Testing strategy: `../process/12-TESTING_STRATEGY.md`
