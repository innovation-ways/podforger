# F025 Agent Prompts Summary

**Feature**: Public/Private Episode Publishing Control
**Purpose**: Quick reference for all agent prompts
**Related Docs**: All `F025-*-Prompt.md` files

---

## Overview

This file provides a comprehensive overview of all agent prompts for F025 implementation. Each module (Database, Backend, Frontend) has three prompts:

1. **Implementation Prompt**: TDD-driven implementation guide
2. **Code Review Prompt**: Comprehensive review checklist
3. **Code Fix Prompt**: Issue resolution guide

---

## Database Module Prompts

### Implementation
**File**: `F025-Database-Implementation-Prompt.md`
**Purpose**: Create Alembic migration for `is_public` and `published_at` fields
**Estimated Time**: 1-2 hours
**Key Steps**:
1. Create migration file
2. Add columns with constraints
3. Add partial indexes
4. Update SQLAlchemy model
5. Update Pydantic schemas
6. Update documentation

### Code Review
**File**: `F025-Database-Code-Review-Prompt.md`
**Purpose**: Review migration, models, schemas, and documentation
**Estimated Time**: 1-2 hours
**Review Areas**:
- Architecture & Design (30 pts)
- Security (20 pts)
- Performance (15 pts)
- Code Quality (15 pts)
- Testing (10 pts)
- Documentation (10 pts)

### Code Fix
**File**: `F025-Database-Code-Fix-Prompt.md`
**Purpose**: Fix issues identified during code review
**Estimated Time**: 30 min - 2 hours
**Common Issues**:
- Check constraint too restrictive/permissive
- Missing or incorrect indexes
- Model doesn't match schema
- Schema type mismatches
- Documentation incomplete
- Migration downgrade incomplete

---

## Backend Module Prompts

### Implementation
**File**: `F025-Backend-Implementation-Prompt.md`
**Purpose**: Implement publish/unpublish API endpoints with TDD
**Estimated Time**: 4-6 hours
**Key Endpoints**:
- POST /episodes/{id}/publish
- POST /episodes/{id}/unpublish
- GET /episodes/{id} (updated access control)
- GET /podcasts/{id}/episodes (updated filtering)

### Code Review
**File**: `F025-Backend-Code-Review-Prompt.md`
**Purpose**: Review API implementation, tests, and integrations
**Estimated Time**: 2-3 hours
**Review Areas**:
- API Design & Contract Compliance
- Security & Access Control
- TierService Integration
- AuditService Integration
- Error Handling
- Test Coverage (80%+)

### Code Fix
**File**: `F025-Backend-Code-Fix-Prompt.md`
**Purpose**: Fix backend implementation issues
**Estimated Time**: 1-3 hours
**Common Issues**:
- Missing tier validation
- Incorrect access control logic
- Audit logging not working
- Error responses incorrect
- Test coverage insufficient
- Type hints missing

---

## Frontend Module Prompts

### Implementation
**File**: `F025-Frontend-Implementation-Prompt.md`
**Purpose**: Implement React components and page updates
**Estimated Time**: 4-6 hours
**Key Components**:
- PublishButton
- PublicPrivateIndicator
- UpgradePrompt
- Episode detail page updates

### Code Review
**File**: `F025-Frontend-Code-Review-Prompt.md`
**Purpose**: Review components, hooks, and E2E tests
**Estimated Time**: 2-3 hours
**Review Areas**:
- Component Implementation
- TypeScript Types
- API Integration
- Accessibility (WCAG 2.1 AA)
- E2E Test Coverage
- Performance

### Code Fix
**File**: `F025-Frontend-Code-Fix-Prompt.md`
**Purpose**: Fix frontend implementation issues
**Estimated Time**: 1-3 hours
**Common Issues**:
- TypeScript type errors
- API client integration issues
- Accessibility violations
- Missing ARIA labels
- E2E test failures
- Performance issues

---

## Workflow Summary

### Phase 1: Database (2-4 hours)
1. Run `F025-Database-Implementation-Prompt.md`
2. Run `F025-Database-Code-Review-Prompt.md`
3. If issues found, run `F025-Database-Code-Fix-Prompt.md`
4. Merge database branch

### Phase 2: Backend (6-10 hours)
1. Run `F025-Backend-Implementation-Prompt.md`
2. Run `F025-Backend-Code-Review-Prompt.md`
3. If issues found, run `F025-Backend-Code-Fix-Prompt.md`
4. Merge backend branch

### Phase 3: Frontend (6-10 hours)
1. Run `F025-Frontend-Implementation-Prompt.md`
2. Run `F025-Frontend-Code-Review-Prompt.md`
3. If issues found, run `F025-Frontend-Code-Fix-Prompt.md`
4. Merge frontend branch

### Phase 4: Integration Testing (2-3 hours)
1. Test full workflow end-to-end
2. Verify all acceptance criteria
3. Create final PR for review

**Total Estimated Time**: 16-27 hours (2-3.5 days)

---

## Human Usage Instructions

### For Copy-Paste Execution

Each prompt file contains **executable commands** that can be copied directly into the terminal. Follow these steps:

1. **Open the appropriate prompt file** (e.g., `F025-Database-Implementation-Prompt.md`)

2. **Read the "Prerequisites" section** to ensure your environment is ready

3. **Copy commands from each step** and paste into your terminal:
   ```bash
   # Example from Database Implementation Prompt
   cd backend
   alembic revision -m "add_episode_publishing_fields_for_f025"
   ```

4. **Follow the TDD cycle**: Red → Green → Refactor for each step

5. **Verify at each checkpoint** using the provided verification commands

6. **Create git commits** using the provided commit message templates

### For AI Agent Execution

To run with an AI agent (like Claude Code):

1. **Load the prompt file**:
   ```
   Read @docs/design/F025-Database-Implementation-Prompt.md
   ```

2. **Execute the prompt**:
   ```
   Implement the database changes specified in the prompt file.
   Follow TDD principles and verify each step.
   ```

3. **Agent will**:
   - Read the design document
   - Execute commands step-by-step
   - Run tests and verify results
   - Create git commits
   - Report completion status

---

## Quality Gates

Each module must pass these gates before proceeding:

### Database
- ✅ Migration upgrade/downgrade works
- ✅ Check constraint validates correctly
- ✅ Indexes created and used
- ✅ Model and schemas match schema
- ✅ Documentation updated

### Backend
- ✅ All unit tests pass (16+ tests)
- ✅ All integration tests pass (3+ tests)
- ✅ Test coverage ≥ 80%
- ✅ Type checking passes (mypy)
- ✅ Linting passes (ruff)
- ✅ OpenAPI docs generated

### Frontend
- ✅ All component tests pass
- ✅ All E2E tests pass
- ✅ TypeScript compilation succeeds
- ✅ Accessibility tests pass (WCAG 2.1 AA)
- ✅ Build succeeds
- ✅ Bundle size acceptable

---

## Document Status

**Version**: 1.0
**Last Updated**: 2025-11-20
**Status**: Complete

All 13 prompt files created:
- ✅ 4 Design Documents
- ✅ 3 Database Prompts
- ✅ 3 Backend Prompts
- ✅ 3 Frontend Prompts

Ready for implementation!
