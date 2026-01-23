# CI/CD Pipeline

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' CI/CD pipeline architecture using GitHub Actions. The pipeline automates testing, security scanning, and deployment to ensure consistent, reliable releases.

## Why This Matters

Manual deployment processes cause:
- **Inconsistent environments** from manual configuration
- **Human errors** in repetitive deployment tasks
- **Slow release cycles** from manual validation
- **Missed security issues** from skipped checks

Automated CI/CD addresses this by providing consistent, fast, and reliable deployments.

---

## Pipeline Architecture

### High-Level Flow

```
Push/PR                                                     Production
   │                                                            │
   ▼                                                            ▼
┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│  Build   │ → │   Test   │ → │ Security │ → │ Staging  │ → │  Deploy  │
│          │   │          │   │   Scan   │   │  Deploy  │   │   Prod   │
└──────────┘   └──────────┘   └──────────┘   └──────────┘   └──────────┘
     │              │              │              │              │
     ▼              ▼              ▼              ▼              ▼
  Compile       Unit +        Trivy +        Smoke          Manual
  & Lint      Integration     Bandit        Tests          Approval
```

### Trigger Rules

| Event | Pipeline | Actions |
|-------|----------|---------|
| Push to feature branch | CI | Build, Test, Security |
| Pull Request | CI + Preview | Build, Test, Security, Preview Deploy |
| Merge to main | CD | Build, Test, Security, Stage Deploy |
| Release tag | CD + Prod | Build, Test, Security, Prod Deploy |
| Schedule (nightly) | Security | Full security scan, dependency check |

---

## GitHub Actions Configuration

### Directory Structure

```
.github/
├── workflows/
│   ├── ci.yml              # Main CI pipeline
│   ├── cd-staging.yml      # Staging deployment
│   ├── cd-production.yml   # Production deployment
│   ├── security.yml        # Security scanning
│   └── dependabot.yml      # Dependency updates
├── actions/
│   └── setup-environment/  # Reusable setup action
│       └── action.yml
└── CODEOWNERS              # Review requirements
```

### Main CI Pipeline

```yaml
# .github/workflows/ci.yml
name: CI Pipeline

on:
  push:
    branches: [main, 'feature/**', 'fix/**']
  pull_request:
    branches: [main]

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

env:
  PYTHON_VERSION: '3.12'
  NODE_VERSION: '20'

jobs:
  # ============================================
  # Backend Jobs
  # ============================================
  backend-lint:
    name: Backend Lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'

      - name: Install dependencies
        run: |
          pip install ruff mypy
          pip install -r backend/requirements.txt

      - name: Run ruff
        run: ruff check backend/app/

      - name: Run mypy
        run: mypy backend/app/

  backend-test-unit:
    name: Backend Unit Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'

      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          pip install -r backend/requirements-test.txt

      - name: Run unit tests
        run: |
          cd backend
          pytest tests/unit/ \
            --cov=app \
            --cov-report=xml \
            --cov-report=term-missing \
            --junitxml=test-results.xml \
            -v

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: backend/coverage.xml
          flags: backend-unit

      - name: Upload test results
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: backend-unit-results
          path: backend/test-results.xml

  backend-test-integration:
    name: Backend Integration Tests
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_db
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'

      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          pip install -r backend/requirements-test.txt

      - name: Run integration tests
        env:
          DATABASE_URL: postgresql://test:test@localhost:5432/test_db
        run: |
          cd backend
          pytest tests/integration/ \
            --cov=app \
            --cov-report=xml \
            -v

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: backend/coverage.xml
          flags: backend-integration

  # ============================================
  # Frontend Jobs
  # ============================================
  frontend-lint:
    name: Frontend Lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install dependencies
        run: cd frontend && npm ci

      - name: Run ESLint
        run: cd frontend && npm run lint

      - name: Run TypeScript check
        run: cd frontend && npm run type-check

  frontend-test:
    name: Frontend Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install dependencies
        run: cd frontend && npm ci

      - name: Run tests
        run: cd frontend && npm run test -- --coverage

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          file: frontend/coverage/lcov.info
          flags: frontend

  frontend-build:
    name: Frontend Build
    runs-on: ubuntu-latest
    needs: [frontend-lint, frontend-test]
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install dependencies
        run: cd frontend && npm ci

      - name: Build
        run: cd frontend && npm run build

      - name: Upload build artifact
        uses: actions/upload-artifact@v4
        with:
          name: frontend-build
          path: frontend/.next

  # ============================================
  # Security Jobs
  # ============================================
  security-scan:
    name: Security Scan
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run Trivy vulnerability scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          severity: 'HIGH,CRITICAL'
          exit-code: '1'

      - name: Run Bandit security scan
        run: |
          pip install bandit
          bandit -r backend/app/ -ll -ii

  # ============================================
  # E2E Tests (on PR only)
  # ============================================
  e2e-tests:
    name: E2E Tests
    runs-on: ubuntu-latest
    if: github.event_name == 'pull_request'
    needs: [backend-test-unit, frontend-build]
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json

      - name: Install dependencies
        run: cd frontend && npm ci

      - name: Install Playwright browsers
        run: cd frontend && npx playwright install chromium

      - name: Start services
        run: docker compose -f docker-compose.e2e.yml up -d

      - name: Wait for services
        run: |
          timeout 60 bash -c 'until curl -s http://localhost:3000 > /dev/null; do sleep 2; done'

      - name: Run E2E tests
        run: cd frontend && npx playwright test --project=chromium

      - name: Upload Playwright report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: frontend/playwright-report

      - name: Stop services
        if: always()
        run: docker compose -f docker-compose.e2e.yml down

  # ============================================
  # Final Gate
  # ============================================
  ci-complete:
    name: CI Complete
    runs-on: ubuntu-latest
    needs:
      - backend-lint
      - backend-test-unit
      - backend-test-integration
      - frontend-lint
      - frontend-test
      - frontend-build
      - security-scan
    steps:
      - name: All checks passed
        run: echo "All CI checks passed!"
```

### Staging Deployment

```yaml
# .github/workflows/cd-staging.yml
name: Deploy to Staging

on:
  push:
    branches: [main]

jobs:
  deploy-staging:
    name: Deploy to Staging
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - uses: actions/checkout@v4

      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1

      - name: Build and push Docker images
        run: |
          docker build -t myapp-backend:${{ github.sha }} ./backend
          docker build -t myapp-frontend:${{ github.sha }} ./frontend
          # Push to ECR
          aws ecr get-login-password | docker login --username AWS --password-stdin $ECR_REGISTRY
          docker push $ECR_REGISTRY/myapp-backend:${{ github.sha }}
          docker push $ECR_REGISTRY/myapp-frontend:${{ github.sha }}

      - name: Deploy to ECS
        run: |
          aws ecs update-service \
            --cluster staging-cluster \
            --service myapp-service \
            --force-new-deployment

      - name: Wait for deployment
        run: |
          aws ecs wait services-stable \
            --cluster staging-cluster \
            --services myapp-service

      - name: Run smoke tests
        run: |
          curl -f https://staging.myapp.com/health || exit 1

      - name: Notify on success
        if: success()
        run: |
          echo "Staging deployment successful"
          # Add Slack/Discord notification

      - name: Notify on failure
        if: failure()
        run: |
          echo "Staging deployment failed"
          # Add Slack/Discord notification
```

### Production Deployment

```yaml
# .github/workflows/cd-production.yml
name: Deploy to Production

on:
  release:
    types: [published]

jobs:
  deploy-production:
    name: Deploy to Production
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4

      - name: Verify staging tests passed
        run: |
          # Check that staging is healthy before prod deploy
          curl -f https://staging.myapp.com/health

      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1

      - name: Deploy to production
        run: |
          # Tag staging images for production
          # Deploy to production cluster
          aws ecs update-service \
            --cluster production-cluster \
            --service myapp-service \
            --force-new-deployment

      - name: Wait for deployment
        run: |
          aws ecs wait services-stable \
            --cluster production-cluster \
            --services myapp-service

      - name: Verify deployment
        run: |
          curl -f https://myapp.com/health

      - name: Create deployment record
        run: |
          echo "Deployed ${{ github.ref_name }} to production at $(date)"
```

### Security Scanning (Scheduled)

```yaml
# .github/workflows/security.yml
name: Security Scan

on:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
  workflow_dispatch:

jobs:
  full-security-scan:
    name: Full Security Scan
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Trivy filesystem scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          format: 'sarif'
          output: 'trivy-results.sarif'

      - name: Upload Trivy results to GitHub Security
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: 'trivy-results.sarif'

      - name: Trivy config scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'config'
          scan-ref: '.'

      - name: Check for secret leaks
        uses: trufflesecurity/trufflehog@main
        with:
          path: ./
          base: main
```

---

## Environment Configuration

### Environments

| Environment | Branch | Auto-Deploy | Approval |
|-------------|--------|-------------|----------|
| Development | feature/* | No | None |
| Staging | main | Yes | None |
| Production | release tags | Yes | Required |

### Secrets Management

```yaml
# Required secrets per environment

# All environments
- CODECOV_TOKEN          # Coverage reporting

# Staging
- AWS_ACCESS_KEY_ID_STAGING
- AWS_SECRET_ACCESS_KEY_STAGING
- DATABASE_URL_STAGING
- NEXTAUTH_SECRET_STAGING

# Production
- AWS_ACCESS_KEY_ID_PRODUCTION
- AWS_SECRET_ACCESS_KEY_PRODUCTION
- DATABASE_URL_PRODUCTION
- NEXTAUTH_SECRET_PRODUCTION
```

### Environment Variables

```yaml
# .github/workflows/ci.yml (env section)
env:
  # Build-time variables
  PYTHON_VERSION: '3.12'
  NODE_VERSION: '20'

  # Runtime variables (from secrets)
  DATABASE_URL: ${{ secrets.DATABASE_URL }}
  NEXTAUTH_SECRET: ${{ secrets.NEXTAUTH_SECRET }}
```

---

## Pipeline Best Practices

### 1. Fail Fast

Run quick checks first to fail early.

```yaml
jobs:
  lint:
    # Runs first - fast feedback
  test:
    needs: [lint]  # Only run if lint passes
  deploy:
    needs: [lint, test]  # Only run if all pass
```

### 2. Cache Dependencies

```yaml
- name: Cache pip packages
  uses: actions/cache@v4
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements*.txt') }}
    restore-keys: |
      ${{ runner.os }}-pip-

- name: Cache npm packages
  uses: actions/cache@v4
  with:
    path: ~/.npm
    key: ${{ runner.os }}-npm-${{ hashFiles('**/package-lock.json') }}
```

### 3. Parallel Execution

```yaml
jobs:
  backend-lint:
    # Runs in parallel
  backend-test:
    # Runs in parallel
  frontend-lint:
    # Runs in parallel
  frontend-test:
    # Runs in parallel

  final:
    needs: [backend-lint, backend-test, frontend-lint, frontend-test]
```

### 4. Artifact Retention

```yaml
- name: Upload artifact
  uses: actions/upload-artifact@v4
  with:
    name: build-output
    path: dist/
    retention-days: 7  # Keep for 7 days
```

### 5. Concurrency Control

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true  # Cancel previous runs
```

---

## Monitoring & Notifications

### Slack Integration

```yaml
- name: Notify Slack on failure
  if: failure()
  uses: slackapi/slack-github-action@v1
  with:
    channel-id: 'deployments'
    slack-message: |
      :x: Deployment failed!
      Workflow: ${{ github.workflow }}
      Branch: ${{ github.ref }}
      Commit: ${{ github.sha }}
  env:
    SLACK_BOT_TOKEN: ${{ secrets.SLACK_BOT_TOKEN }}
```

### Status Badges

```markdown
<!-- In README.md -->
![CI](https://github.com/org/repo/workflows/CI%20Pipeline/badge.svg)
![Security](https://github.com/org/repo/workflows/Security%20Scan/badge.svg)
[![codecov](https://codecov.io/gh/org/repo/branch/main/graph/badge.svg)](https://codecov.io/gh/org/repo)
```

---

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| Tests timeout | Long-running tests | Increase timeout, parallelize |
| Cache miss | Changed dependencies | Update cache key hash |
| Permission denied | Missing secrets | Add secrets to environment |
| Docker build fails | Missing context | Check Dockerfile paths |
| Deployment hangs | Service not starting | Check health checks, logs |

### Debug Mode

```yaml
- name: Debug step
  if: runner.debug == '1'
  run: |
    echo "GitHub Context:"
    echo '${{ toJson(github) }}'
```

Enable debug logging: Repository Settings → Secrets → `ACTIONS_RUNNER_DEBUG=true`

---

## References

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Trivy Documentation](https://trivy.dev/)
- [Docker Build Best Practices](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)

---

**Document End**
