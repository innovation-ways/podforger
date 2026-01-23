# Development Workflow

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' dual workflow system for software development. The system recognizes that **different tasks require different levels of rigor**—complex features need comprehensive validation, while simple bug fixes benefit from streamlined processes.

## Why This Matters

A single workflow for all tasks creates problems:
- **Over-engineering simple fixes** wastes time and resources
- **Under-validating complex features** introduces bugs and technical debt
- **Inconsistent processes** confuse teams and reduce quality

The dual workflow system addresses this by matching process rigor to task complexity.

---

## Workflow Selection

### Decision Tree

```
┌─────────────────────────────────────┐
│         Task Received               │
│  (Feature, Bug Fix, Refactoring)    │
└──────────────┬──────────────────────┘
               ↓
┌──────────────────────────────────────┐
│      Analyze Task Characteristics    │
└──────────────┬───────────────────────┘
               ↓
         ┌─────┴─────┐
         ↓           ↓
   [Risk Score ≥ 6]  [Risk Score ≤ 5]
         ↓           ↓
   WORKFLOW A    WORKFLOW B
   (Full Pipeline)   (Fast Track)
```

### Risk Score Calculation

| Factor | Low (1) | Medium (2) | High (3) |
|--------|---------|------------|----------|
| **Database Changes** | None | Column changes | New tables/relations |
| **API Changes** | None | Modify existing | New endpoints |
| **Components Affected** | 1 | 2-3 | 4+ |
| **Security Sensitivity** | None | Auth-adjacent | Payment/PII |
| **External Dependencies** | None | Existing integrations | New integrations |

**Risk Score = Sum of all factors**
- **Score ≤ 5**: Workflow B (Fast Track)
- **Score ≥ 6**: Workflow A (Full Pipeline)

### Quick Reference

| Task Type | Typical Workflow | Reason |
|-----------|------------------|--------|
| New API endpoint | A | Contract changes |
| Database schema change | A | Migration required |
| Multi-component feature | A | Coordination needed |
| Security-related code | A | High risk |
| UI bug fix | B | Isolated change |
| Backend logic fix | B | Single component |
| Refactoring (no API change) | B | Internal only |
| Documentation update | B | No code changes |

---

## Workflow A: Full Pipeline

**Use for**: Complex features, API changes, database schema changes, multi-component work

**Timeline**: 2-4 hours
**Human Checkpoints**: 2-3

### Phase Overview

```
Phase 0: Task Analysis
    ↓
Phase 1: Design & Contracts
    ↓ [Human Checkpoint: Approve Design]
Phase 2: Contract Validation & Type Generation
    ↓
Phase 3: Implementation (Backend + Frontend)
    ↓
Phase 4: Code Review
    ↓ [Loop back if issues found]
Phase 5: Test Impact Analysis
    ↓
Phase 6: Integration Validation
    ↓
Phase 7: E2E Testing
    ↓
Phase 8: Human Approval & Merge
    ↓ [Human Checkpoint: Final Approval]
```

### Phase 0: Task Analysis

**Purpose**: Confirm workflow selection and assess risk.

**Inputs**:
- Task description (issue, feature request, bug report)

**Outputs**:
- Risk assessment score
- Workflow selection confirmation
- High-level execution plan

**Actions**:
1. Calculate risk score using factors table
2. Identify affected components
3. List dependencies and integrations
4. Confirm Workflow A is appropriate

### Phase 1: Design & Contracts

**Purpose**: Create complete technical specification before any code is written.

**Outputs**:
- Design document (`docs/design/DD-XXX-feature-name.md`)
- OpenAPI contract (if API changes)
- Alembic migration draft (if database changes)
- Updated `docs/db_datamodel.md` (if database changes)
- Test strategy document

**Design Document Contents**:
```markdown
# DD-XXX: Feature Name

## Overview
Brief description of the feature

## Requirements
- Functional requirements
- Non-functional requirements (performance, security)

## Technical Design
### Database Changes
- New tables/columns
- Relationships
- Indexes

### API Changes
- New endpoints
- Modified endpoints
- Request/response schemas

### Component Changes
- Backend services affected
- Frontend components affected

## Test Strategy
- Unit test approach
- Integration test scenarios
- E2E test cases

## Rollback Plan
- How to revert if issues arise

## Security Considerations
- Authentication/authorization
- Input validation
- Data protection
```

**Human Checkpoint**: Review and approve design before implementation.

### Phase 2: Contract Validation & Type Generation

**Purpose**: Ensure contracts are valid and generate types.

**Actions**:
1. Validate OpenAPI schema syntax
2. Generate TypeScript types for frontend
3. Generate Pydantic models for backend
4. Validate migration against `db_datamodel.md`
5. Generate test scaffolding from contracts

**Gate**: Auto-fails if contracts invalid or documentation inconsistent.

### Phase 3: Implementation

**Purpose**: Implement the feature following TDD.

**Backend Implementation**:
1. Write failing tests (RED)
2. Implement minimal code to pass (GREEN)
3. Refactor while keeping tests green (REFACTOR)
4. Execute Alembic migration
5. Verify coverage ≥ 80%

**Frontend Implementation** (parallel if independent):
1. Write component tests
2. Implement components using generated types
3. Connect to backend APIs
4. Verify type safety

**Key Rules**:
- Use generated types—never manually duplicate
- Follow existing project patterns
- No TODO comments or partial implementations

### Phase 4: Code Review

**Purpose**: Validate implementation quality.

**Review Checklist**:
- [ ] Architecture patterns followed
- [ ] Security best practices applied
- [ ] Performance considerations addressed
- [ ] Error handling comprehensive
- [ ] Contract compliance verified
- [ ] Documentation complete

**Failure Routing**:
| Issue Type | Action |
|------------|--------|
| Design flaw | Return to Phase 1 |
| Contract violation | Return to Phase 2 |
| Implementation bug | Return to Phase 3 |
| Style issues | Auto-fix and continue |

### Phase 5: Test Impact Analysis

**Purpose**: Ensure all affected tests are updated.

**Actions**:
1. Scan codebase for tests referencing changed code
2. Run affected test suite
3. Update tests broken by intentional changes
4. Flag tests broken by unintentional changes (investigate!)
5. Verify coverage maintained/improved

### Phase 6: Integration Validation

**Purpose**: Automated checks before E2E testing.

**Checks**:
- [ ] Contract compliance (API matches OpenAPI)
- [ ] Database sync (migration matches `db_datamodel.md`)
- [ ] Full test suite passes
- [ ] Type checking passes (mypy, tsc)
- [ ] Linting passes (ruff, eslint)
- [ ] Security scan passes (bandit)

**Gate**: Auto-fails if any check fails.

### Phase 7: E2E Testing

**Purpose**: Validate complete user journeys.

**Actions**:
1. Run integration tests
2. Run Playwright E2E tests
3. If failures detected:
   - Analyze failure logs
   - Attempt auto-fix (max 2 attempts)
   - Escalate to human if auto-fix fails

### Phase 8: Human Approval & Merge

**Purpose**: Final human validation before merge.

**Pull Request Contents**:
```markdown
## Summary
Brief description of changes

## Risk Assessment
- Risk Level: [Low/Medium/High]
- Workflow Used: Workflow A

## Changes Overview
- Backend: X files, Y additions, Z deletions
- Frontend: X files, Y additions, Z deletions
- Database: Migration description
- Tests: X new, Y updated

## Validation Results
✅ Contract Compliance
✅ Type Safety
✅ Security Scan
✅ Test Coverage: XX%
✅ E2E Tests: All passing

## Links
- Design Document: [link]
- Migration: [link]
```

**Human Checkpoint**: Approve or request changes.

---

## Workflow B: Fast Track

**Use for**: Bug fixes, isolated changes, refactoring without API changes

**Timeline**: 30-60 minutes
**Human Checkpoints**: 1

### Phase Overview

```
Phase 0: Task Analysis & Validation
    ↓
Phase 1: Impact Analysis
    ↓
Phase 2: Implementation + TDD
    ↓
Phase 3: Test Impact Analysis
    ↓
Phase 4: Code Review (Automated + AI)
    ↓
Phase 5: Human Approval & Merge
    ↓ [Human Checkpoint: Final Approval]
```

### Phase 0: Task Analysis & Validation

**Purpose**: Confirm Workflow B is appropriate.

**Actions**:
1. Calculate risk score
2. Verify no contract/schema changes needed
3. If risk score ≥ 6 or contracts affected → escalate to Workflow A

### Phase 1: Impact Analysis

**Purpose**: Understand scope of changes.

**Outputs**:
- List of files to modify
- List of tests to update
- Confirmation no contracts affected

### Phase 2: Implementation + TDD

**Purpose**: Fix the issue using TDD.

**TDD Cycle**:
1. Write failing test that reproduces the bug
2. Implement minimal fix
3. Verify test passes
4. Refactor if needed
5. Ensure coverage maintained

### Phase 3: Test Impact Analysis

**Purpose**: Update affected tests.

**Actions**:
1. Identify tests referencing changed code
2. Update broken tests
3. Run full test suite
4. Verify coverage

### Phase 4: Code Review

**Purpose**: Validate fix quality.

**Automated Checks**:
- Linting (ruff, eslint)
- Type checking (mypy, tsc)
- Security scan (bandit)
- Test suite pass

**AI Review Focus**:
- Bug fix correctness
- No regression introduction
- Best practices followed

### Phase 5: Human Approval & Merge

**Purpose**: Final validation.

**Pull Request (Simplified)**:
```markdown
## Summary
Brief description of fix

## Root Cause
What caused the bug

## Fix
How it was fixed

## Testing
- Test added/updated: [description]
- All tests passing: ✅
```

---

## Git Workflow

### Branch Naming

```
feature/<description>-<ticket>    # New features
fix/<description>-<ticket>        # Bug fixes
refactor/<description>-<ticket>   # Refactoring
docs/<description>                # Documentation
```

**Examples**:
```
feature/user-authentication-123
fix/login-validation-456
refactor/episode-service-789
```

### Commit Messages

Follow conventional commits:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types**:
| Type | Purpose |
|------|---------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation |
| `refactor` | Code refactoring |
| `test` | Adding/updating tests |
| `chore` | Maintenance tasks |

**Examples**:
```
feat(auth): add JWT token refresh endpoint

fix(episodes): correct date validation for future dates

refactor(services): extract common database operations
```

### Pull Request Guidelines

**Size**: Keep PRs under 400 lines when possible.

**Review Timeline**: Reviews should happen within 24 hours.

**Merge Strategy**: Squash merge to main for clean history.

---

## Failure Handling

### Retry Limits

| Phase | Max Retries | Then |
|-------|-------------|------|
| Phase 3→4 loop | 3 | Escalate to human |
| Phase 7 auto-fix | 2 | Escalate to human |

### When to Escalate

Escalate to human intervention when:
- Auto-fix attempts exhausted
- Root cause unclear
- Architecture decision needed
- Security concern identified

### Post-Mortem Process

When workflows fail after max retries:

1. Create post-mortem document
2. Identify root cause
3. Document lessons learned
4. Update workflow/prompts to prevent recurrence

---

## Metrics & Monitoring

### Key Metrics

| Metric | Target | Purpose |
|--------|--------|---------|
| Workflow A completion time | < 4 hours | Efficiency |
| Workflow B completion time | < 1 hour | Efficiency |
| First-pass review approval | > 80% | Quality |
| Test coverage | ≥ 80% | Quality |
| E2E test pass rate | > 95% | Reliability |

### Continuous Improvement

Monthly review process:
1. Analyze failed workflows
2. Identify common patterns
3. Update workflow documentation
4. Measure improvement

---

## State of the Art (2025)

### Current Trends

1. **Feature Toggles**: Deploy incomplete features safely
2. **Trunk-Based Development**: Short-lived branches, frequent integration
3. **AI-Assisted Review**: Automated code review augmentation
4. **Shift-Left Testing**: Test earlier in the pipeline

### Our Approach

We balance agile principles with quality gates:
- Small, incremental changes
- Automated quality enforcement
- Human oversight for critical decisions
- Continuous feedback loops

---

## References

- [Agile Software Development Life Cycle 2025](https://monday.com/blog/rnd/agile-sdlc/)
- [Agile Trends 2025](https://www.easyagile.com/blog/agile-trends-predictions-2025)
- [Software Engineering Best Practices 2025](https://meetzest.com/blog/software-engineering-best-practices)

---

**Document End**
