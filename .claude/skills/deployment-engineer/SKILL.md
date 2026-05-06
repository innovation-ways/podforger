---
name: cicd-deployment
description: Design CI/CD pipelines with GitOps workflows, progressive delivery, and deployment automation. Use when asked to set up CI/CD, automate deployments, implement GitOps, or configure pipelines (e.g., "set up CI/CD", "automate deployment", "implement GitOps", "create GitHub Actions workflow").
---

# CI/CD & Deployment Engineering

Design robust CI/CD pipelines with GitOps principles and progressive delivery patterns.

## CI/CD Pipeline Architecture

### Pipeline Stages

```
┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
│  Build  │ →  │  Test   │ →  │  Scan   │ →  │ Deploy  │ →  │ Verify  │
│         │    │         │    │         │    │         │    │         │
│ Compile │    │ Unit    │    │ SAST    │    │ Staging │    │ Smoke   │
│ Lint    │    │ Integ   │    │ DAST    │    │ Prod    │    │ Health  │
│ Type    │    │ E2E     │    │ Deps    │    │         │    │         │
└─────────┘    └─────────┘    └─────────┘    └─────────┘    └─────────┘
```

### GitHub Actions Workflow

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  # Build and test
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'

      - name: Install dependencies
        run: pip install -r requirements.txt -r requirements-test.txt

      - name: Lint
        run: ruff check .

      - name: Type check
        run: mypy .

      - name: Unit tests
        run: pytest tests/unit --cov=app --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v4

  # Integration tests with real database
  integration:
    runs-on: ubuntu-latest
    needs: build
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
    steps:
      - uses: actions/checkout@v4
      - name: Run integration tests
        run: pytest tests/integration
        env:
          DATABASE_URL: postgresql://postgres:test@localhost/test

  # Security scanning
  security:
    runs-on: ubuntu-latest
    needs: build
    steps:
      - uses: actions/checkout@v4

      - name: Dependency scan
        run: pip-audit --strict

      - name: SAST scan
        run: bandit -r app/ -f json -o bandit-results.json

      - name: Container scan
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: ${{ env.IMAGE_NAME }}:${{ github.sha }}
          severity: 'CRITICAL,HIGH'

  # Deploy to staging
  deploy-staging:
    runs-on: ubuntu-latest
    needs: [integration, security]
    if: github.ref == 'refs/heads/develop'
    environment: staging
    steps:
      - name: Deploy to staging
        run: |
          kubectl set image deployment/app \
            app=${{ env.IMAGE_NAME }}:${{ github.sha }}
        env:
          KUBECONFIG: ${{ secrets.STAGING_KUBECONFIG }}

  # Deploy to production
  deploy-production:
    runs-on: ubuntu-latest
    needs: [integration, security]
    if: github.ref == 'refs/heads/main'
    environment: production
    steps:
      - name: Deploy to production
        run: |
          kubectl set image deployment/app \
            app=${{ env.IMAGE_NAME }}:${{ github.sha }}
        env:
          KUBECONFIG: ${{ secrets.PROD_KUBECONFIG }}

      - name: Smoke test
        run: |
          sleep 30
          curl -f https://api.example.com/health
```

## GitOps Patterns

### ArgoCD Application

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/org/gitops-repo
    targetRevision: HEAD
    path: environments/production
  destination:
    server: https://kubernetes.default.svc
    namespace: production
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

### Environment Structure

```
gitops-repo/
├── base/
│   ├── deployment.yaml
│   ├── service.yaml
│   └── kustomization.yaml
└── environments/
    ├── staging/
    │   ├── kustomization.yaml
    │   └── patches/
    │       └── replicas.yaml
    └── production/
        ├── kustomization.yaml
        └── patches/
            └── replicas.yaml
```

## Progressive Delivery

### Canary Deployment

```yaml
apiVersion: flagger.app/v1beta1
kind: Canary
metadata:
  name: myapp
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: myapp
  service:
    port: 80
  analysis:
    interval: 1m
    threshold: 5
    maxWeight: 50
    stepWeight: 10
    metrics:
      - name: request-success-rate
        thresholdRange:
          min: 99
        interval: 1m
      - name: request-duration
        thresholdRange:
          max: 500
        interval: 1m
```

### Blue-Green Deployment

```yaml
# Blue (current)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp-blue
  labels:
    app: myapp
    version: blue
---
# Green (new)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp-green
  labels:
    app: myapp
    version: green
---
# Service switches between blue/green
apiVersion: v1
kind: Service
metadata:
  name: myapp
spec:
  selector:
    app: myapp
    version: blue  # Switch to green when ready
```

## Zero-Downtime Deployment

### Kubernetes Rolling Update

```yaml
apiVersion: apps/v1
kind: Deployment
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    spec:
      containers:
        - name: app
          readinessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 5
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 15
            periodSeconds: 20
```

### Database Migration Strategy

```yaml
# Run migrations as init container
spec:
  initContainers:
    - name: migrate
      image: myapp:latest
      command: ["alembic", "upgrade", "head"]
      env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
```

## Deployment Checklist

### Pre-Deployment
- [ ] All tests passing
- [ ] Security scans clean
- [ ] Database migrations tested
- [ ] Rollback plan documented
- [ ] Team notified

### Deployment
- [ ] Deploy to staging first
- [ ] Smoke tests pass
- [ ] Monitor error rates
- [ ] Check resource usage
- [ ] Verify logs

### Post-Deployment
- [ ] Verify all endpoints
- [ ] Check dashboards
- [ ] Monitor for 15 minutes
- [ ] Update deployment log

## Output Requirements

1. **Complete pipelines**: Build → Test → Scan → Deploy → Verify
2. **Environment parity**: Staging mirrors production
3. **Rollback capability**: Quick recovery from failures
4. **Observable deployments**: Metrics, logs, traces

## Anti-Patterns

- **Don't deploy Friday afternoon**: Higher risk, lower response
- **Don't skip staging**: Production issues are expensive
- **Don't deploy without monitoring**: You won't know if it's broken
- **Don't couple deploy and release**: Feature flags decouple them
