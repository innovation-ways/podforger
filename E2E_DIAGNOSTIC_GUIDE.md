# E2E Test Diagnostic Guide

**Created**: 2026-01-01
**Purpose**: Fast feedback loops and timeout diagnosis for E2E tests

## Problem Statement

We have 526 failing E2E tests, with **74.7% (393 errors) being timeouts**. This is NOT normal for localhost testing and indicates a fundamental issue that needs diagnosis before fixing.

## Quick Test Execution (Faster Feedback)

### Run Individual Test Files

```bash
# Syntax: make e2e-file FILE=path/to/test.spec.ts
make e2e-file FILE=tests/e2e/specs/auth-nextauth.spec.ts
make e2e-file FILE=tests/e2e/specs/landing-page.spec.ts
```

### Run Test Modules (Grouped Tests)

```bash
# Authentication tests only
make e2e-auth

# Wizard tests only
make e2e-wizard

# Settings tests only
make e2e-settings

# Journey tests only
make e2e-journeys

# Admin tests only
make e2e-admin

# Quick smoke test (fastest critical paths)
make e2e-smoke
```

### Run Single Test by Name

```bash
# Using grep pattern
make e2e-grep PATTERN="should login successfully"
make e2e-grep PATTERN="Landing Page"
```

### Diagnostic Modes

```bash
# Run with verbose logging (see timing details)
make e2e-verbose FILE=tests/e2e/specs/auth-nextauth.spec.ts

# Run with single worker (no concurrency - diagnose race conditions)
make e2e-single FILE=tests/e2e/specs/auth-nextauth.spec.ts

# Run headed with slowMo (visual debugging)
make e2e-slow FILE=tests/e2e/specs/auth-nextauth.spec.ts
```

## Timeout Diagnosis Checklist

### 1. Backend Readiness
```bash
# Check if backend is actually responsive
curl http://localhost:8088/health
curl http://localhost:8088/api/v1/health  # If different

# Check response times
time curl http://localhost:8088/api/v1/podcasts
```

### 2. Database Connection
```bash
# Check database is ready and not overwhelmed
docker-compose -f docker-compose.e2e.yml -p podforger-e2e exec e2e-backend \
  python -c "from app.core.database import engine; print('DB OK')"
```

### 3. Frontend Compilation
```bash
# Check if frontend is pre-compiled (should be in production mode)
docker-compose -f docker-compose.e2e.yml -p podforger-e2e exec e2e-frontend \
  ls -la .next/

# Frontend should NOT be compiling on first request (it's production build)
```

### 4. Container Resource Usage
```bash
# Check CPU/Memory usage during tests
docker stats podforger-e2e-frontend podforger-e2e-backend

# Check for resource constraints
docker inspect podforger-e2e-frontend | grep -A 10 "Resources"
```

### 5. Network Latency
```bash
# Test internal container networking speed
docker-compose -f docker-compose.e2e.yml -p podforger-e2e exec e2e-frontend \
  time wget -O /dev/null http://e2e-backend:8000/health
```

## Expected vs Actual Timing

### Normal Expectations (localhost)
- Page load: **< 2s**
- API call: **< 500ms**
- Form submission: **< 1s**
- Navigation: **< 1s**

### Current Reality (E2E environment)
- Page load: **> 15s** (TIMEOUT) ❌
- Form interactions: **> 15s** (TIMEOUT) ❌
- Navigation: **> 15s** (TIMEOUT) ❌

**This 30x slowdown is NOT normal and must be diagnosed.**

## Common Timeout Causes & Solutions

| Issue | Symptom | Diagnosis | Solution |
|-------|---------|-----------|----------|
| **Backend not ready** | First test always times out | Check health endpoint | Add better readiness check |
| **Database slow** | All DB queries slow | Check query times | Add indexes, use connection pooling |
| **Concurrent overload** | Fails with 4 workers, passes with 1 | Run with `--workers=1` | Fix race conditions or reduce workers |
| **Frontend compiling** | First page load slow | Check .next folder | Ensure production build |
| **Container networking** | All network calls slow | Test wget times | Check Docker networking config |
| **Memory pressure** | Tests slow down over time | Monitor `docker stats` | Increase container memory |
| **CPU throttling** | Consistent slowness | Check CPU usage | Increase CPU allocation |

## Investigation Workflow

### Step 1: Isolate a Simple Test
```bash
# Pick the SIMPLEST test (e.g., landing page)
make e2e-file FILE=tests/e2e/specs/landing-page.spec.ts
```

### Step 2: Run with Verbose Logging
```bash
# See exactly where time is spent
make e2e-verbose FILE=tests/e2e/specs/landing-page.spec.ts
```

### Step 3: Run with Single Worker
```bash
# Eliminate concurrency as a variable
make e2e-single FILE=tests/e2e/specs/landing-page.spec.ts
```

### Step 4: Check Infrastructure
```bash
# While test is running, check:
docker stats  # CPU/Memory usage
docker-compose -f docker-compose.e2e.yml -p podforger-e2e logs e2e-backend | tail -50
docker-compose -f docker-compose.e2e.yml -p podforger-e2e logs e2e-frontend | tail -50
```

### Step 5: Manual Test
```bash
# Test the same flow manually in browser
open http://localhost:3033
# Time how long it takes vs test timeout
```

## Hypothesis Testing

### Hypothesis 1: Backend Slowness
**Test**: Run backend health check 100 times, measure average response time
```bash
for i in {1..100}; do
  time curl -s http://localhost:8088/health > /dev/null
done
```
**Expected**: < 50ms average
**If slower**: Backend performance issue

### Hypothesis 2: Database Bottleneck
**Test**: Check concurrent connection handling
```bash
# Run 10 concurrent API calls
for i in {1..10}; do
  curl http://localhost:8088/api/v1/podcasts &
done
wait
```
**Expected**: All complete < 1s
**If slower**: Database connection pool or query issue

### Hypothesis 3: Test Interference
**Test**: Run same test file twice (sequential vs concurrent)
```bash
# Sequential (should pass)
make e2e-single FILE=tests/e2e/specs/auth-nextauth.spec.ts

# Concurrent (if fails, we have race conditions)
make e2e-file FILE=tests/e2e/specs/auth-nextauth.spec.ts
```

### Hypothesis 4: Container Overhead
**Test**: Compare native vs containerized performance
```bash
# Native (if you have backend running locally)
cd frontend && npx playwright test --config playwright-dev.config.ts tests/e2e/specs/landing-page.spec.ts

# Containerized
make e2e-file FILE=tests/e2e/specs/landing-page.spec.ts
```
**If native is fast**: Container networking/resource issue

## Test Organization by Module

### Authentication (`tests/e2e/specs/auth*.spec.ts`)
- `auth-nextauth.spec.ts`
- `auth-brute-force.spec.ts`
- Estimated: 15 tests, ~2 min

### Landing & Public (`tests/e2e/specs/{landing,public}*.spec.ts`)
- `landing-page.spec.ts`
- `public-header.spec.ts`
- `sample-podcasts.spec.ts`
- Estimated: 25 tests, ~3 min

### Wizard (`tests/e2e/specs/podcast-wizard*.spec.ts`)
- `podcast-wizard-step1.spec.ts` through `step5.spec.ts`
- `podcast-wizard-full.spec.ts`
- Estimated: 80 tests, ~10 min

### Settings (`tests/e2e/specs/settings*.spec.ts`)
- `settings-page.spec.ts`
- `settings-persistence.spec.ts`
- `settings-tabs.spec.ts`
- Estimated: 40 tests, ~5 min

### Journeys (`tests/e2e/specs/journeys/*.spec.ts`)
- End-to-end user journeys
- Estimated: 60 tests, ~8 min

### Admin (`tests/e2e/specs/admin*.spec.ts`)
- Admin dashboard tests
- Estimated: 30 tests, ~4 min

## Next Steps

1. ✅ Add new Makefile targets (below)
2. ⏳ Run diagnostic on simplest test (`landing-page.spec.ts`)
3. ⏳ Identify root cause of timeouts
4. ⏳ Fix infrastructure issue
5. ⏳ Re-run full suite to verify
6. ⏳ Continue with remaining test fixes

## Makefile Targets to Add

See below for the new targets that enable this diagnostic workflow.
