# AI Development Strategy - PodForger

**Version:** 1.0
**Last Updated:** 2025-11-14
**Status:** Active

---

## Executive Summary

This document defines the **end-to-end AI-driven development workflow** for PodForger. It establishes a dual-workflow system that balances thoroughness with cost-efficiency, using **contract-first development** and **automated validation gates** to ensure consistent, high-quality code delivery.

### Key Innovations

1. **OpenAPI as Enforced Contract** - Single source of truth prevents backend/frontend drift
2. **Dual Workflow System** - Complex features get full validation pipeline, simple changes get fast-track
3. **Contract-Driven TDD** - Test strategy early, test code after contracts solidify
4. **Automated Type Generation** - TypeScript and Pydantic models auto-generated from OpenAPI
5. **Risk-Adaptive Validation** - Checkpoints scale with task complexity
6. **Integration Fixer Agent** - Specialized agent repairs E2E failures automatically

### At a Glance

| Metric | Workflow A (Full) | Workflow B (Fast Track) |
|--------|-------------------|-------------------------|
| **Use Case** | New features, API changes, DB schema changes | Bug fixes, isolated changes, refactoring |
| **Phases** | 9 phases | 5 phases |
| **Agent Calls** | 7-10 calls | 3-4 calls |
| **Estimated Time** | 2-4 hours | 30-60 minutes |
| **Human Checkpoints** | 2-3 (risk-dependent) | 1 (final approval) |
| **Contract Generation** | Full OpenAPI + type generation | Only if contracts affected |

---

## Development Philosophy

### Core Principles

1. **Contract-First Development**
   - OpenAPI contracts are code, not documentation
   - All APIs must have OpenAPI specs before implementation
   - Backend (Pydantic) and Frontend (TypeScript) types auto-generated from contracts
   - Schema drift is impossible by design

2. **Test-Driven Development (TDD)**
   - Test strategy defined in design phase
   - Test scaffolding auto-generated from contracts
   - Red-Green-Refactor discipline during implementation
   - 80%+ code coverage requirement enforced

3. **Documentation as Code**
   - Database schema docs auto-generated via `make schema-docs` (Paracelsus ERD)
   - All doc updates committed with code changes
   - Living documentation principle - outdated docs worse than no docs

4. **Quality Gates Over Speed**
   - Multiple validation stages catch issues early
   - Automated checks (linting, types, security, coverage)
   - AI code review for architecture and best practices
   - Human approval required before merge to main

5. **Risk-Adaptive Workflow**
   - Complex tasks get full validation pipeline
   - Simple tasks get streamlined fast-track workflow
   - Task Analyzer agent determines appropriate workflow
   - Human can override workflow selection

---

## Workflow Selection Decision Tree

```
┌─────────────────────────────────┐
│   Task Received                 │
│   (Issue, Feature Request, Bug) │
└──────────────┬──────────────────┘
               ↓
┌──────────────────────────────────┐
│ Phase 0: Task Analyzer Agent     │
│ - Analyzes scope and complexity  │
│ - Determines risk level          │
│ - Selects workflow               │
└──────────────┬───────────────────┘
               ↓
        ┌──────┴──────┐
        ↓             ↓
   [Workflow A]   [Workflow B]
   Full Pipeline  Fast Track
        ↓             ↓
   (See below)   (See below)
```

### Workflow A Triggers (Full Pipeline)

Use **Workflow A** when task involves:

- ✅ **Database schema changes** (new tables, columns, constraints)
- ✅ **New API endpoints** or modifications to existing endpoints
- ✅ **Multi-component changes** (Backend + Frontend coordination)
- ✅ **Security-sensitive code** (authentication, authorization, payment processing)
- ✅ **New integrations** (third-party APIs, LLM providers, TTS engines)
- ✅ **Complex business logic** (episode generation pipeline, topic discovery)
- ✅ **Breaking changes** (API versioning, migration paths)

### Workflow B Triggers (Fast Track)

Use **Workflow B** when task involves:

- ✅ **Bug fixes** without API or schema changes
- ✅ **Frontend-only changes** (UI tweaks, styling, component refactoring)
- ✅ **Backend-only changes** (single service, no API changes)
- ✅ **Documentation updates** (README, guides, comments)
- ✅ **Refactoring** without external interface changes
- ✅ **Test additions** (improving coverage of existing code)
- ✅ **Configuration changes** (environment variables, feature flags)

### Human Override

**You can always:**
- Force a simple task to use Workflow A (extra validation for peace of mind)
- Downgrade to Workflow B if Task Analyzer over-estimates complexity

**Decision made in Phase 0, requires your approval**

---

## Workflow A: Full Pipeline (Complex Features)

**Use for:** New features, API changes, database schema changes, multi-component work

### Phase-by-Phase Breakdown

```
┌────────────────────────────────────────────────────────────────┐
│ Phase 0: Task Analysis & Risk Assessment                      │
├────────────────────────────────────────────────────────────────┤
│ Agent: Task Analyzer                                           │
│ Input: GitHub issue, feature request, bug report              │
│ Output: Risk assessment, workflow selection, execution plan   │
│ Human Checkpoint: ✅ Approve plan and workflow selection       │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 1: Design & Contract Definition                         │
├────────────────────────────────────────────────────────────────┤
│ Agent: Design Architect                                        │
│ Outputs:                                                       │
│   • Design Document (docs/design/DD-XXX-feature-name.md)      │
│   • OpenAPI Contract (api-contracts/v1/endpoint.openapi.yaml) │
│   • Alembic Migration Draft (database/migrations/draft_*.py)  │
│   • Schema docs auto-updated via `make schema-docs`           │
│   • Test Strategy Document (not test code yet)                │
│ Human Checkpoint: ✅ Approve design (Medium/High risk only)    │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 2: Contract Validation & Code Generation                │
├────────────────────────────────────────────────────────────────┤
│ Agent: Contract Validator (+ automated scripts)                │
│ Actions:                                                       │
│   • Validate OpenAPI schema (syntax, structure)               │
│   • Generate TypeScript types → frontend/src/types/*.ts       │
│   • Generate Pydantic models → backend/app/schemas/*.py       │
│   • Validate migration vs. db_datamodel.md consistency        │
│   • Generate test scaffolding from contracts                  │
│ Gate: ❌ Auto-fails if contracts invalid or docs inconsistent │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 3: Implementation (Parallel Execution)                  │
├────────────────────────────────────────────────────────────────┤
│ Agent: Backend Implementation      Agent: Frontend Impl       │
│ - Implements API endpoints         - Implements UI components │
│ - Uses generated Pydantic models   - Uses generated TS types  │
│ - TDD: Tests first, impl second    - TDD: Component tests     │
│ - Executes Alembic migration       - Calls backend APIs       │
│ - CANNOT deviate from contract     - CANNOT deviate from API  │
│                                                                │
│ Both agents commit to same branch: claude/feature-XXX         │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 4: Code Review                                           │
├────────────────────────────────────────────────────────────────┤
│ Agent: Code Reviewer                                           │
│ Reviews:                                                       │
│   • Architecture patterns and design quality                  │
│   • Security vulnerabilities (bandit, safety)                 │
│   • Performance concerns (N+1 queries, inefficient loops)     │
│   • Best practices (typing, error handling, logging)          │
│   • Contract compliance confirmation                          │
│   • Documentation completeness                                │
│                                                                │
│ Failure Routing:                                              │
│   - Design issue → Return to Phase 1                          │
│   - Contract violation → Return to Phase 2                    │
│   - Implementation bug → Return to Phase 3                    │
│   - Minor style issues → Auto-fix in Phase 4                  │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 5: Test Impact Analysis                                 │
├────────────────────────────────────────────────────────────────┤
│ Agent: Test Impact Analyzer                                    │
│ Actions:                                                       │
│   • Scan codebase for tests referencing changed code          │
│   • Run affected test suite                                   │
│   • Update tests broken by intentional changes                │
│   • Flag tests broken by unintentional changes (BUG!)         │
│   • Ensure 80%+ coverage maintained                           │
│                                                                │
│ Example: Changed backend/app/services/episode.py              │
│   → Found 15 test files with references                       │
│   → Updated 7 tests with new signatures                       │
│   → Flagged 2 tests with unexpected failures                  │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 6: Integration Validation                               │
├────────────────────────────────────────────────────────────────┤
│ Automated Checks (no agent, pure scripts):                    │
│   ✓ Contract compliance (schemathesis: API matches OpenAPI)  │
│   ✓ Database sync (make schema-check validates schema docs)  │
│   ✓ Full test suite (pytest + coverage report)               │
│   ✓ Type checking (mypy backend/, npm run typecheck)         │
│   ✓ Linting (ruff, eslint)                                   │
│   ✓ Security scan (bandit, npm audit)                        │
│                                                                │
│ Gate: ❌ Auto-fails if any check fails                        │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 7: E2E Testing & Auto-Fix                               │
├────────────────────────────────────────────────────────────────┤
│ E2E Tester (automated):                                        │
│   • Run integration tests (pytest tests/integration/)         │
│   • Run end-to-end tests (Playwright tests)                   │
│                                                                │
│ If failures detected:                                          │
│   Agent: Integration Fixer                                     │
│   • Analyzes failure logs and stack traces                    │
│   • Identifies root cause (contract mismatch vs. logic bug)   │
│   • Applies fixes automatically                               │
│   • Re-runs E2E tests                                         │
│   • Max 2 auto-fix attempts, then escalate to human           │
│                                                                │
│ Success: Auto-commits fixes with detailed message             │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 8: Human Approval & Merge                               │
├────────────────────────────────────────────────────────────────┤
│ GitHub PR Created:                                             │
│   Title: "[READY] Feature: Episode API Enhancement"           │
│   Label: "ready-for-review"                                   │
│   Body: Summary report with all metrics                       │
│                                                                │
│ Summary Report Includes:                                       │
│   • Risk level assessment                                     │
│   • Files changed (additions/deletions per component)         │
│   • Test coverage delta (before/after)                        │
│   • Contract compliance status ✓                              │
│   • Security scan results ✓                                   │
│   • E2E test results ✓                                        │
│   • Documentation updates ✓                                   │
│   • Links to design docs, contracts, migrations              │
│                                                                │
│ Human Decision:                                                │
│   → Approve: Merge to main                                    │
│   → Request Changes: Agent addresses feedback                 │
│   → Reject: Close PR with explanation                         │
│                                                                │
│ ✅ ALWAYS REQUIRED - No auto-merge to main                    │
└────────────────────────────────────────────────────────────────┘
```

### Workflow A Metrics

| Metric | Target |
|--------|--------|
| **Total Phases** | 9 (including Phase 0) |
| **Agent Calls** | 7-10 (depends on failures) |
| **Estimated Duration** | 2-4 hours |
| **Human Checkpoints** | 1-3 (Phase 0 always, Phase 1 if high risk, Phase 8 always) |
| **Test Coverage** | 80%+ required |
| **Auto-Fix Attempts** | Max 2 in Phase 7, then escalate |

---

## Workflow B: Fast Track (Bug Fixes & Small Changes)

**Use for:** Bug fixes, isolated changes, refactoring without API changes

### Streamlined Phase Breakdown

```
┌────────────────────────────────────────────────────────────────┐
│ Phase 0: Task Analysis & Classification                       │
├────────────────────────────────────────────────────────────────┤
│ Agent: Task Analyzer                                           │
│ Determines: Workflow B appropriate? Escalate to A if needed   │
│ Human Checkpoint: ✅ Approve fast-track plan                   │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 1: Impact Analysis (Lightweight)                        │
├────────────────────────────────────────────────────────────────┤
│ Agent: Impact Analyzer                                         │
│ Analyzes:                                                      │
│   • Which files will be modified?                             │
│   • Which tests need updates?                                 │
│   • Any contracts affected? → If YES, escalate to Workflow A  │
│   • Any database schema affected? → If YES, escalate          │
│                                                                │
│ Output: Impact summary and implementation approach            │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 2: Implementation + TDD                                 │
├────────────────────────────────────────────────────────────────┤
│ Agent: Single Implementation Agent (Backend OR Frontend)       │
│ TDD Workflow:                                                  │
│   1. Write failing tests (RED)                                │
│   2. Implement minimal code to pass (GREEN)                   │
│   3. Refactor and clean up (REFACTOR)                         │
│   4. Ensure 80%+ coverage                                     │
│                                                                │
│ Updates documentation if needed (inline comments, docstrings) │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 3: Test Impact Analysis                                 │
├────────────────────────────────────────────────────────────────┤
│ Agent: Test Impact Analyzer                                    │
│   • Identify tests affected by changes                        │
│   • Update broken tests                                       │
│   • Run full test suite                                       │
│   • Verify coverage maintained/improved                       │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 4: Code Review (Automated + AI)                         │
├────────────────────────────────────────────────────────────────┤
│ Automated Checks:                                              │
│   • Linting (ruff, eslint)                                    │
│   • Type checking (mypy, tsc)                                 │
│   • Security scan (bandit, npm audit)                         │
│   • Test suite pass                                           │
│                                                                │
│ Agent: Code Reviewer (lightweight)                            │
│   • Checks for bugs and anti-patterns                         │
│   • Verifies best practices                                   │
│   • Confirms tests are meaningful                             │
│                                                                │
│ Failure: Return to Phase 2 with feedback                      │
└────────────────────────────────────────────────────────────────┘
         ↓
┌────────────────────────────────────────────────────────────────┐
│ Phase 5: Human Approval & Merge                               │
├────────────────────────────────────────────────────────────────┤
│ GitHub PR Created:                                             │
│   Title: "[READY] Fix: Episode date validation bug"           │
│   Label: "ready-for-review"                                   │
│   Body: Concise summary of fix and test results              │
│                                                                │
│ Human Decision: Approve → Merge to main                       │
│                                                                │
│ ✅ ALWAYS REQUIRED - No auto-merge to main                    │
└────────────────────────────────────────────────────────────────┘
```

### Workflow B Metrics

| Metric | Target |
|--------|--------|
| **Total Phases** | 5 (including Phase 0) |
| **Agent Calls** | 3-4 |
| **Estimated Duration** | 30-60 minutes |
| **Human Checkpoints** | 2 (Phase 0, Phase 5) |
| **Test Coverage** | 80%+ maintained |
| **Escalation to Workflow A** | If contracts/schema affected |

---

## Git Workflow & Branch Strategy

### Branch Naming Convention

All AI-driven development uses a **single branch per workflow**:

```
claude/feature-<description>-<session-id>
claude/fix-<description>-<session-id>
claude/refactor-<description>-<session-id>
```

**Examples:**
```
claude/feature-episode-api-01PjcD9GwLWLeBfbsE6K7cqA
claude/fix-date-validation-01PjcE2HxMNOPqRstUvWxYz
```

### Workflow Execution on Branch

**All phases execute on the same branch:**

```
Phase 0: Create branch claude/feature-episode-api-XXX
Phase 1: Commit design docs to branch
Phase 2: Commit generated types to branch
Phase 3: Commit implementation to branch
Phase 4: Commit any auto-fixes from review to branch
Phase 5: Commit test updates to branch
Phase 6: No commits (validation only)
Phase 7: Commit integration fixes to branch
Phase 8: Create PR from branch → main
```

### Human Approval via GitHub PR

**Phase 8 creates a Pull Request with:**

**PR Title Format:**
```
[READY] <Type>: <Brief Description>

Examples:
[READY] Feature: Episode API with multi-segment support
[READY] Fix: Episode date validation returns 400 instead of 500
```

**PR Labels:**
- `ready-for-review` - Awaiting human approval
- `workflow-a-full` or `workflow-b-fast` - Indicates which workflow used
- `risk-high` / `risk-medium` / `risk-low` - Risk assessment from Phase 0

**PR Body Template:**
```markdown
## Summary
Brief description of changes and why they were made.

## Risk Assessment
- **Risk Level:** Medium
- **Complexity:** Multi-component (Backend + Frontend + Database)
- **Workflow Used:** Workflow A (Full Pipeline)

## Changes Overview
- **Backend:** 5 files, 312 additions, 45 deletions
- **Frontend:** 8 files, 421 additions, 67 deletions
- **Database:** 1 migration (adds episode_segments table)
- **Tests:** 23 new tests, 7 updated

## Validation Results
✅ Contract Compliance: All APIs match OpenAPI spec
✅ Type Safety: TypeScript and mypy pass
✅ Security Scan: No vulnerabilities detected
✅ Test Coverage: 87% (+3% from baseline)
✅ E2E Tests: All passing (15/15)
✅ Documentation: Schema docs auto-generated via make schema-docs

## Links
- Design Document: [DD-15-Episode-Segments](docs/design/DD-15-Episode-Segments.md)
- OpenAPI Contract: [episodes.openapi.yaml](api-contracts/v1/episodes.openapi.yaml)
- Migration: [0015_add_episode_segments.py](database/migrations/versions/0015_add_episode_segments.py)

## Human Review Checklist
- [ ] Design approach is sound
- [ ] Implementation matches design document
- [ ] Tests are comprehensive and meaningful
- [ ] Documentation is complete and accurate
- [ ] No security concerns
- [ ] Ready to merge to main

---
**Automated by:** Claude Code Agent (Workflow A)
**Branch:** claude/feature-episode-api-01PjcD9GwLWLeBfbsE6K7cqA
```

### Merge Strategy

**After human approval:**
```bash
# Squash merge to main (clean history)
git checkout main
git merge --squash claude/feature-episode-api-XXX
git commit -m "Add episode segments API

- Implements multi-segment episode structure
- Adds OpenAPI contract for episode endpoints
- Migrates database schema to support segments
- 87% test coverage across all components

Workflow: A (Full Pipeline)
Risk: Medium
Reviewed-by: @username
"

git push origin main

# Delete feature branch
git branch -D claude/feature-episode-api-XXX
git push origin --delete claude/feature-episode-api-XXX
```

---

## OpenAPI Contract Standards

### Contract as Single Source of Truth

**Principle:** OpenAPI contracts are the **enforced specification** that both backend and frontend must follow. They are **code**, not documentation.

### Contract Storage Structure

```
api-contracts/
├── v1/
│   ├── podcasts.openapi.yaml
│   ├── episodes.openapi.yaml
│   ├── casters.openapi.yaml
│   ├── rss.openapi.yaml
│   └── users.openapi.yaml
└── README.md  (explains contract standards)
```

### Contract Versioning Strategy

**Use Git tags for API versioning:**

```bash
# Tag major API releases
git tag -a api-v1.0.0 -m "Initial stable API release"
git tag -a api-v2.0.0 -m "Breaking changes: Episode status enum updated"

# Version field in OpenAPI file tracks semver
# api-contracts/v1/episodes.openapi.yaml
openapi: 3.1.0
info:
  version: "1.2.0"  # Bump on changes (semver)
```

**Versioning Rules:**
- **Patch (1.0.0 → 1.0.1):** Documentation updates, example changes
- **Minor (1.0.0 → 1.1.0):** New optional fields, new endpoints (backwards compatible)
- **Major (1.0.0 → 2.0.0):** Breaking changes (removed fields, changed types, renamed endpoints)

### Type Generation Automation

**Three-layer enforcement ensures types are always generated:**

#### 1. Pre-Commit Hook (Local Development)

```bash
# .git/hooks/pre-commit
#!/bin/bash

echo "Generating types from OpenAPI contracts..."
npm run generate-types

# Stage generated files
git add frontend/src/types/api.generated.ts
git add backend/app/schemas/api.generated.py

echo "✓ Types generated and staged"
```

**Install hook:**
```bash
chmod +x .git/hooks/pre-commit
```

#### 2. GitHub Action (CI Validation)

```yaml
# .github/workflows/validate-contracts.yml
name: Validate OpenAPI Contracts

on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Generate types from OpenAPI
        run: npm run generate-types

      - name: Check for uncommitted changes
        run: |
          git diff --exit-code frontend/src/types/
          git diff --exit-code backend/app/schemas/
        # Fails if generated files differ from committed files

      - name: Validate OpenAPI schemas
        run: npx @apidevtools/swagger-cli validate api-contracts/v1/*.yaml
```

#### 3. Phase 2 Explicit Generation (Agent Workflow)

**Contract Validator agent explicitly runs:**
```bash
# scripts/generate-types-from-openapi.sh
#!/bin/bash

echo "=== Generating TypeScript types from OpenAPI ==="
npx openapi-typescript api-contracts/v1/*.yaml \
  --output frontend/src/types/api.generated.ts

echo "=== Generating Pydantic models from OpenAPI ==="
datamodel-codegen \
  --input api-contracts/v1/ \
  --input-file-type openapi \
  --output backend/app/schemas/api.generated.py \
  --output-model-type pydantic_v2.BaseModel

echo "✓ All types generated successfully"
```

**Agent commits generated files with message:**
```
Phase 2: Generate types from OpenAPI contracts

- Generated TypeScript types from api-contracts/v1/
- Generated Pydantic models for backend schemas
- Validated all OpenAPI specs are syntactically correct

Generated files:
- frontend/src/types/api.generated.ts
- backend/app/schemas/api.generated.py
```

### Contract Compliance Testing

**Phase 6 uses `schemathesis` to validate API implementation matches contract:**

```bash
# Test that running backend actually matches OpenAPI spec
schemathesis run \
  --base-url http://localhost:8000/api \
  --checks all \
  api-contracts/v1/episodes.openapi.yaml
```

**This catches:**
- ❌ Backend returns field `podcastId` but contract says `podcast_id`
- ❌ Backend returns 200 when contract says 202
- ❌ Backend missing required fields
- ❌ Backend returns wrong data types

---

## Test Strategy Framework

### Contract-Driven TDD Approach

**Traditional TDD problem for AI agents:**
- Writing detailed tests too early (before contracts exist) leads to mismatched tests
- Agents write "stub tests" that pass trivially
- Tests get out of sync with evolving design

**Our Solution: Delay test code until contracts solidify**

### Three-Stage Test Development

#### Stage 1: Test Strategy (Phase 1 - Design)

**Design Architect agent writes:**

```markdown
## Test Strategy

### Unit Tests
- **Episode Service:** Mock LLM and database, test episode creation logic
- **Topic Generator:** Mock article fetching, test topic extraction
- **Script Generator:** Mock LLM, verify prompt construction

### Integration Tests
- **Episode Pipeline:** Use test database, test full flow from articles to segments
- **API Endpoints:** Test request/response validation and error handling

### Contract Tests
- **OpenAPI Compliance:** Validate all API responses match schema
- **Database Schema:** Validate migrations match db_datamodel.md

### E2E Tests
- **Episode Generation Flow:** Complete flow from RSS fetch to audio file
- **User Authentication:** Login, access control, session management

### Critical Test Scenarios
1. Episode creation with invalid podcast_id returns 404
2. Concurrent episode generation doesn't create duplicates
3. LLM timeout doesn't leave episode in stuck state
4. Malformed RSS feed doesn't crash fetcher
5. Unauthorized user cannot trigger episode generation

### Coverage Targets
- **Unit Tests:** 90%+ of business logic
- **Integration Tests:** All critical user journeys
- **E2E Tests:** Happy path + major error paths
- **Overall:** 80%+ minimum
```

**No test code written yet - just strategy**

#### Stage 2: Test Scaffolding (Phase 2 - Contract Validation)

**Contract Validator agent auto-generates test stubs from OpenAPI:**

```python
# tests/api/test_episodes.py (AUTO-GENERATED)

import pytest
from fastapi.testclient import TestClient

class TestEpisodeAPI:
    """Test suite for /episodes endpoints

    Auto-generated from api-contracts/v1/episodes.openapi.yaml
    Agents: Fill in implementation during Phase 3
    """

    def test_generate_episode_returns_202_accepted(self, client: TestClient):
        """POST /episodes/generate returns 202 Accepted

        Contract: episodes.openapi.yaml#/paths/~1episodes~1generate/post
        """
        # TODO: Implement in Phase 3
        pass

    def test_generate_episode_invalid_podcast_returns_404(self, client: TestClient):
        """POST /episodes/generate with invalid podcast_id returns 404

        Contract: episodes.openapi.yaml#/components/responses/NotFound
        """
        # TODO: Implement in Phase 3
        pass

    def test_generate_episode_response_schema_matches_contract(self, client: TestClient):
        """Response schema matches OpenAPI definition

        Uses schemathesis for contract validation
        """
        # TODO: Implement in Phase 3
        pass
```

**Benefits:**
- ✅ Test structure matches OpenAPI contracts
- ✅ Agents know exactly what tests to write
- ✅ No ambiguity about expected behavior

#### Stage 3: TDD Implementation (Phase 3 - Implementation)

**Implementation agents follow Red-Green-Refactor:**

```python
# tests/api/test_episodes.py (IMPLEMENTED)

import pytest
from fastapi.testclient import TestClient
from app.models import Podcast, Episode

class TestEpisodeAPI:

    def test_generate_episode_returns_202_accepted(
        self, client: TestClient, db_session, sample_podcast
    ):
        """POST /episodes/generate returns 202 Accepted"""
        # 🔴 RED: Write test first (will fail - endpoint doesn't exist)
        response = client.post(
            "/api/episodes/generate",
            json={
                "podcast_id": sample_podcast.id,
                "date": "2025-11-14"
            }
        )

        assert response.status_code == 202
        data = response.json()
        assert "episode_id" in data
        assert data["status"] == "pending"

        # Verify episode created in database
        episode = db_session.query(Episode).filter_by(
            id=data["episode_id"]
        ).first()
        assert episode is not None
        assert episode.status == "pending"

    def test_generate_episode_invalid_podcast_returns_404(
        self, client: TestClient
    ):
        """POST /episodes/generate with invalid podcast_id returns 404"""
        # 🔴 RED: Test fails - error handling not implemented
        response = client.post(
            "/api/episodes/generate",
            json={
                "podcast_id": 99999,  # Doesn't exist
                "date": "2025-11-14"
            }
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
```

**Then implement minimal code:**

```python
# backend/app/api/episodes/router.py (IMPLEMENTATION)

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.api.generated import EpisodeGenerateRequest, EpisodeGenerateResponse
from app.models import Podcast, Episode
from app.core.database import get_db

router = APIRouter()

@router.post("/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_episode(
    request: EpisodeGenerateRequest,  # ← Uses generated type
    db: AsyncSession = Depends(get_db)
) -> EpisodeGenerateResponse:  # ← Uses generated type
    # 🟢 GREEN: Minimal code to pass tests

    # Verify podcast exists
    podcast = await db.get(Podcast, request.podcast_id)
    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Podcast {request.podcast_id} not found"
        )

    # Create episode
    episode = Episode(
        podcast_id=request.podcast_id,
        date=request.date,
        status="pending"
    )
    db.add(episode)
    await db.commit()
    await db.refresh(episode)

    # TODO: Trigger async episode generation (implement in next iteration)

    return EpisodeGenerateResponse(
        episode_id=episode.id,
        status=episode.status
    )

# 🔵 REFACTOR: Clean up, add error handling, improve structure
```

### Coverage Requirements

**Enforced in Phase 6 (Integration Validation):**

```bash
# Run coverage check
pytest --cov=backend --cov-report=term-missing --cov-fail-under=80

# Must show:
# backend/app/api/episodes/router.py    95%
# backend/app/services/episode.py       87%
# backend/app/models/episode.py         100%
# ----------------------------------------
# TOTAL                                  87%   ✓ PASS
```

**Coverage gates:**
- ❌ Fails if overall coverage < 80%
- ❌ Fails if critical paths untested (episode generation, payment processing)
- ⚠️ Warns if new code decreases coverage percentage

---

## Documentation Standards

### Living Documentation Principle

**Core Rule:** Documentation must be **maintained as code changes**. Outdated docs are worse than no docs.

### Auto-Update Requirements

**Phase 1 (Design) MUST update these docs BEFORE implementation:**

| Document | When to Update | Update Trigger |
|----------|---------------|----------------|
| `docs/database/schema.md` | Auto-generated via `make schema-docs` | Any database model change (pre-commit hook) |
| `docs/architecture.md` | New services, deployment changes | New components or architectural patterns |
| `docs/api-design.md` | New endpoints, auth changes | Any public API modification |
| `docs/project_roadmap.md` | Task completion | Mark tasks ✅ when finished |
| `CLAUDE.md` | New patterns, workflow changes | Architectural decisions affecting AI agents |

### Documentation Update Workflow

**Phase 1 Agent Checklist:**

```markdown
## Documentation Updates Required

Before proceeding to Phase 2, verify:

- [ ] Schema documentation auto-updated via `make schema-docs`
  - [ ] Pre-commit hook ran successfully
  - [ ] Mermaid ERD diagram reflects new tables/columns
  - [ ] CI validation will verify schema docs are current

- [ ] `architecture.md` updated (if applicable)
  - [ ] New services/components documented
  - [ ] Technology stack updated

- [ ] `api-design.md` updated (if applicable)
  - [ ] New endpoints added to endpoint list
  - [ ] Authentication requirements documented

- [ ] `project_roadmap.md` task marked as in-progress
  - [ ] Task moved from "Pending" to "In Progress"
  - [ ] Expected completion date updated

All documentation committed BEFORE implementation begins.
```

**Agent commits docs with message:**
```
Phase 1: Design Episode Segments API + Update Documentation

Design:
- docs/design/DD-15-Episode-Segments.md (1250 lines)
- api-contracts/v1/episodes.openapi.yaml (updated)

Documentation Updates:
- docs/database/schema.md: Auto-updated via make schema-docs
- docs/architecture.md: Document segment generation service
- docs/project_roadmap.md: Mark Task 1.3 as in-progress

Ready for Phase 2: Contract validation
```

### Code Comment Guidelines

**When to Comment:**
- ✅ Complex business logic requiring domain context
- ✅ Non-obvious performance optimizations
- ✅ Security-critical code sections
- ✅ Workarounds for external API limitations

**When NOT to Comment:**
- ❌ Obvious code: `i += 1  # Increment i`
- ❌ TODO comments in production code (use GitHub issues)
- ❌ Commented-out code (use git history)
- ❌ Restating function names

**Good Example:**
```python
# LLM prompt must be under 4096 tokens due to Ollama context limit
# We truncate article content while preserving key information
truncated_content = truncate_with_context(article.content, max_tokens=3000)
```

### Docstring Requirements

**All public functions MUST have Google-style docstrings:**

```python
async def generate_episode_script(
    episode_id: int,
    topics: list[dict],
    casters: list[dict],
    llm_config: dict,
) -> dict:
    """Generate complete episode script with intro, topics, and outro.

    Orchestrates LLM-based script generation for each segment type,
    tracking costs and performance via Langfuse.

    Args:
        episode_id: Database ID of the episode
        topics: List of topic dicts with id, title, description
        casters: List of caster dicts with id, name, voice_id, personality
        llm_config: LLM configuration with provider, model, temperature

    Returns:
        Dict with keys:
            - segments: List of segment dicts (type, script, caster_id)
            - total_tokens: Total tokens used across all generations
            - total_cost_usd: Total cost in USD
            - langfuse_trace_id: Trace ID for observability

    Raises:
        LLMError: If any LLM generation fails
        ValidationError: If topics or casters data is invalid

    Example:
        >>> topics = [{"id": 1, "title": "AI News", "description": "..."}]
        >>> casters = [{"id": 1, "name": "Alex", "voice_id": "voice_1"}]
        >>> llm_config = {"provider": "ollama", "model": "llama3.1"}
        >>> result = await generate_episode_script(123, topics, casters, llm_config)
        >>> print(result["segments"][0]["type"])
        "intro"
    """
    # Implementation...
```

---

## Failure Handling & Learning

### Workflow Failure Routing

**When validation fails, agents return to appropriate phase:**

```
Phase 4 (Code Review) Fails
    ↓
├─ Design flaw (wrong approach)
│  → Return to Phase 1: Redesign with new approach
│
├─ Contract violation (field name mismatch)
│  → Return to Phase 2: Regenerate types, validate contract
│
├─ Implementation bug (logic error)
│  → Return to Phase 3: Fix implementation, re-run tests
│
└─ Minor style issues (formatting, naming)
   → Auto-fix in Phase 4: Apply ruff/eslint fixes, continue
```

**Max retry limits:**
- Phase 3 → Phase 4 loop: **3 attempts**, then escalate to human
- Phase 7 auto-fix: **2 attempts**, then escalate to human

### Post-Mortem Documentation

**When workflows fail after max retries, create post-mortem:**

```
docs/workflow-failures/
├── 2025-11-14-episode-api-contract-drift.md
├── 2025-11-10-test-coverage-regression.md
└── README.md
```

**Post-Mortem Template:**

```markdown
# Workflow Failure Post-Mortem

**Date:** 2025-11-14
**Workflow:** Workflow A (Full Pipeline)
**Task:** Episode API multi-segment support
**Branch:** claude/feature-episode-segments-XXX
**Failed Phase:** Phase 7 (E2E Testing)

## What Happened

E2E tests failed after 2 auto-fix attempts. Integration Fixer agent unable to resolve contract mismatch between frontend and backend.

## Root Cause

Backend implementation used `segment_type` field name, but OpenAPI contract specified `type`. Auto-generated Pydantic model was correct (`type`), but developer manually wrote a custom model that overrode it.

**Why didn't earlier phases catch this?**
- Phase 4 (Code Review) only checked logic, not contract compliance
- Phase 6 (Integration Validation) ran `schemathesis` but only against running API, which wasn't started yet

## Impact

- **Time Lost:** 45 minutes of agent execution
- **Cost:** ~$8 in API calls (3 implementation attempts)
- **Human Intervention Required:** Yes (manual code review)

## Resolution

Human reviewed code, found manual model override, removed it. Tests passed immediately.

## Prevention Strategy

1. **Update Phase 4 Code Review prompt:**
   - Add explicit check: "Are generated types being used, or manually overridden?"
   - Flag any manual Pydantic models that duplicate generated ones

2. **Add Phase 6 validation:**
   - Start API server in test mode
   - Run `schemathesis` against live API before E2E tests

3. **Update Implementation Agent prompt:**
   - Emphasize: "NEVER manually write models when generated types exist"
   - Add validation step: Check no duplicate models exist

## Lessons Learned

- Auto-generated types are only effective if agents actually use them
- Need stricter enforcement in Phase 4 to catch overrides
- Consider adding pre-commit hook to detect duplicate model definitions

## Prompt Updates Applied

- ✅ Updated `code-reviewer-agent.md` with contract compliance check
- ✅ Updated `backend-implementation-agent.md` with generated type requirement
- ✅ Added validation script to Phase 6: `check-duplicate-models.sh`

---
**Created by:** Human (manual analysis)
**Follow-up Issue:** #234 (GitHub issue created for prompt improvements)
```

### Continuous Improvement

**Monthly review process:**
1. Analyze all post-mortems from past month
2. Identify common failure patterns
3. Update agent prompts to prevent recurrence
4. Update workflow phases if systemic issues found
5. Track metrics: success rate, average time, cost per workflow

---

## Cost & Time Estimates

### Workflow A (Full Pipeline)

| Phase | Agent Calls | Est. Time | Notes |
|-------|------------|-----------|-------|
| Phase 0 | 1 | 2-5 min | Task analysis |
| Phase 1 | 1-2 | 15-30 min | Design + contract creation |
| Phase 2 | 1 | 5-10 min | Mostly automated (type generation) |
| Phase 3 | 2 | 30-90 min | Backend + Frontend in parallel |
| Phase 4 | 1 | 10-15 min | Code review |
| Phase 5 | 1 | 10-20 min | Test impact analysis |
| Phase 6 | 0 | 5-10 min | Automated scripts only |
| Phase 7 | 0-2 | 10-30 min | E2E tests + auto-fix if needed |
| Phase 8 | 0 | 5-15 min | Human review |
| **Total** | **7-10** | **2-4 hours** | Includes human review time |

**Cost Estimation (using Claude Sonnet):**
- Average cost per agent call: $0.50 - $2.00 (depends on complexity)
- **Workflow A total cost: $5 - $20 per feature**

### Workflow B (Fast Track)

| Phase | Agent Calls | Est. Time | Notes |
|-------|------------|-----------|-------|
| Phase 0 | 1 | 2-5 min | Task analysis |
| Phase 1 | 1 | 5-10 min | Impact analysis |
| Phase 2 | 1 | 15-30 min | Implementation + TDD |
| Phase 3 | 1 | 5-10 min | Test impact |
| Phase 4 | 1 | 5-10 min | Code review |
| Phase 5 | 0 | 5-10 min | Human review |
| **Total** | **3-4** | **30-60 min** | Includes human review time |

**Cost Estimation:**
- **Workflow B total cost: $2 - $8 per bug fix**

### Cost Optimization Strategies

1. **Use Haiku for simpler phases:**
   - Phase 0 (Task Analysis): Haiku sufficient
   - Phase 2 (Contract Validation): Mostly scripts, Haiku if agent needed
   - Phase 5 (Test Impact): Haiku for test updates

2. **Cache contract generation:**
   - Type generation is deterministic (same OpenAPI → same types)
   - Can skip Phase 2 if contracts unchanged

3. **Parallel execution:**
   - Phase 3 (Backend + Frontend): Reduces wall-clock time
   - No additional cost (same total agent calls)

4. **Early failure detection:**
   - Phase 6 automated checks catch issues before expensive E2E tests
   - Saves Phase 7 Integration Fixer calls

---

## Agent Responsibilities Summary

| Agent | Primary Role | Phases Used | Key Outputs |
|-------|-------------|-------------|-------------|
| **Task Analyzer** | Determine workflow, assess risk | Phase 0 (both workflows) | Risk assessment, workflow selection |
| **Design Architect** | Create design and contracts | Phase 1 (Workflow A) | Design doc, OpenAPI, migration draft, test strategy |
| **Contract Validator** | Validate and generate types | Phase 2 (Workflow A) | Generated TS/Pydantic types, validated contracts |
| **Backend Implementation** | Implement API endpoints | Phase 3 (both workflows) | Backend code, unit tests, migrations |
| **Frontend Implementation** | Implement UI components | Phase 3 (Workflow A) | Frontend code, component tests |
| **Code Reviewer** | Review architecture and security | Phase 4 (both workflows) | Code review report, auto-fixes |
| **Test Impact Analyzer** | Update affected tests | Phase 5 (Workflow A), Phase 3 (Workflow B) | Updated test suite |
| **Integration Fixer** | Repair E2E failures | Phase 7 (Workflow A) | Integration fixes |

---

## Next Steps: Implementation

### Phase 1: Document Creation
- ✅ Master Strategy Document (this document)
- 🔄 Workflow A Detailed Specification
- 🔄 Workflow B Detailed Specification
- 🔄 OpenAPI Contract Standards
- 🔄 Agent Prompt Library (7-8 agent prompts)
- 🔄 Test Strategy Guidelines
- 🔄 Automation Scripts (type generation, validation)

### Phase 2: Infrastructure Setup
- Create `api-contracts/v1/` directory structure
- Set up type generation scripts
- Configure pre-commit hooks
- Create GitHub Actions for CI validation
- Update existing templates (DD, Implementation, Code Review)

### Phase 3: Pilot Testing
- Run Workflow A on a small feature (e.g., add new API endpoint)
- Run Workflow B on a bug fix
- Collect feedback and iterate on prompts
- Measure actual cost and time vs. estimates

### Phase 4: Full Rollout
- Update AI_DEVELOPMENT_GUIDELINE.md to reference new strategy
- Train team (if applicable) on new workflow
- Create workflow failure tracking system
- Establish monthly review process for continuous improvement

---

## Appendices

### A. Glossary

- **Contract-First Development:** Defining API contracts (OpenAPI) before implementation
- **TDD (Test-Driven Development):** Writing tests before implementation code
- **Red-Green-Refactor:** TDD cycle (failing test → minimal code → cleanup)
- **Contract Compliance:** API implementation matches OpenAPI specification
- **Type Generation:** Auto-creating TypeScript/Pydantic types from OpenAPI
- **Risk-Adaptive:** Validation intensity scales with task complexity
- **Integration Fixer:** Specialized agent that repairs E2E test failures

### B. Related Documentation

- `docs/AI_DEVELOPMENT_GUIDELINE.md` - Development philosophy and principles
- `docs/architecture.md` - System architecture and tech stack
- `docs/database/schema.md` - Auto-generated database schema (Mermaid ERD)
- `docs/api-design.md` - API design standards
- `docs/project_roadmap.md` - Feature roadmap and task tracking
- `CLAUDE.md` - Instructions for Claude Code agents

### C. External Resources

- [OpenAPI Specification 3.1](https://spec.openapis.org/oas/v3.1.0)
- [openapi-typescript](https://github.com/drwpow/openapi-typescript) - TypeScript type generator
- [datamodel-code-generator](https://github.com/koxudaxi/datamodel-code-generator) - Pydantic generator
- [Schemathesis](https://schemathesis.readthedocs.io/) - Contract testing tool
- [FastAPI Best Practices](https://github.com/zhanymkanov/fastapi-best-practices)

---

**Document Version:** 1.0
**Authors:** Human + Claude Code
**Last Updated:** 2025-11-14
**Next Review:** 2025-12-14 (30 days)
