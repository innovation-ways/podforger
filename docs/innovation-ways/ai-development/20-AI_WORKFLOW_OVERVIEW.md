# AI-Assisted Development Workflow

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: AI Agents (primary), Human Developers (reference)

---

## Overview

This document defines how AI agents integrate into Innovation Ways' development workflow. AI agents are not autonomous—they follow structured protocols, validate decisions against human-approved designs, and operate within clearly defined boundaries.

## Why This Matters

Unstructured AI-assisted development creates problems:
- **Inconsistent output quality** when agents lack clear guidance
- **Scope creep** from AI-generated "improvements" beyond requirements
- **Integration failures** when AI work doesn't align with existing patterns
- **Security risks** from unvalidated AI-generated code

Structured AI workflows address this by providing clear protocols, validation gates, and human oversight.

---

## AI Agent Role in Development

### What AI Agents Do

| Phase | AI Responsibility | Human Responsibility |
|-------|-------------------|---------------------|
| Analysis | Gather requirements, identify patterns | Approve scope and approach |
| Design | Generate design documents, propose architecture | Review and approve design |
| Implementation | Write code following approved designs | Review code quality |
| Testing | Generate tests, run validation | Approve test coverage |
| Review | Self-review, identify issues | Final approval |

### What AI Agents Must NOT Do

- **Make architectural decisions** without human approval
- **Skip validation gates** to speed up delivery
- **Ignore existing patterns** in favor of "better" approaches
- **Implement beyond scope** even if improvements seem obvious
- **Commit directly** to main/master branches

---

## Workflow Selection for AI Agents

AI agents must select the appropriate workflow based on task characteristics.

### Decision Matrix

```
Task Analysis
    ↓
Calculate Risk Score (see 10-DEVELOPMENT_WORKFLOW.md)
    ↓
┌─────────────────────────────────────┐
│ Risk Score ≥ 6?                     │
├─────────────────────────────────────┤
│ YES → Workflow A (Full Pipeline)    │
│ NO  → Workflow B (Fast Track)       │
└─────────────────────────────────────┘
```

### Workflow A Triggers (Full Pipeline)

Execute Workflow A when ANY of these conditions apply:

- Database schema changes required
- New API endpoints needed
- Changes affect 4+ components
- Security-sensitive code (auth, payments, PII)
- New external integrations
- Multi-component coordination required

### Workflow B Triggers (Fast Track)

Execute Workflow B when ALL of these conditions apply:

- No database changes
- No API contract changes
- Changes affect ≤3 components
- No security-sensitive code
- Bug fix or isolated refactoring

---

## AI Agent Communication Protocol

### Input Processing

When receiving a task, AI agents must:

1. **Parse the task description** for explicit requirements
2. **Identify implicit requirements** from context
3. **Flag ambiguities** before proceeding
4. **Confirm workflow selection** with reasoning

**Example Input Processing**:
```
Task: "Fix the login validation bug where empty passwords are accepted"

Explicit Requirements:
- Fix validation bug
- Login functionality
- Password validation

Implicit Requirements:
- Maintain existing auth patterns
- Add test for the bug
- Follow TDD (fix test first, then code)

Ambiguities: None

Workflow Selection: Workflow B (bug fix, single component, no schema changes)
```

### Output Expectations

AI agents must provide structured output:

```markdown
## Task Summary
Brief description of what was done

## Changes Made
- file1.py: Description of change
- file2.py: Description of change

## Tests Added/Updated
- test_file.py: What the test validates

## Validation Results
- [ ] All tests pass
- [ ] Type checking passes
- [ ] Linting passes
- [ ] Security scan clean

## Human Review Needed
Specific areas requiring human attention
```

---

## Phase-Specific Agent Instructions

### Phase 0: Task Analysis

**Goal**: Understand task and confirm workflow.

**Actions**:
1. Read task description completely
2. Search codebase for related files
3. Calculate risk score
4. Select workflow
5. Output analysis summary

**Output Format**:
```markdown
## Task Analysis

### Understanding
[What the task requires]

### Risk Assessment
| Factor | Score | Reason |
|--------|-------|--------|
| Database Changes | X | [reason] |
| API Changes | X | [reason] |
| Components Affected | X | [count] |
| Security Sensitivity | X | [reason] |
| External Dependencies | X | [reason] |
| **Total** | **X** | |

### Workflow Selection
[Workflow A/B] because [reasoning]

### Affected Files (Initial Assessment)
- file1.py
- file2.py
```

### Phase 1: Design (Workflow A Only)

**Goal**: Create comprehensive design before implementation.

**Actions**:
1. Review existing architecture patterns
2. Draft design document
3. Define API contracts (if applicable)
4. Draft database migrations (if applicable)
5. Update db_datamodel.md (if applicable)
6. Request human approval

**Design Document Template**: See `templates/DD-TEMPLATE.md`

**Gate**: STOP and await human approval before proceeding.

### Phase 2: Contract Validation (Workflow A Only)

**Goal**: Validate all contracts before implementation.

**Actions**:
1. Validate OpenAPI schema syntax
2. Generate TypeScript types
3. Generate Pydantic models
4. Verify migration matches documentation
5. Generate test scaffolding

**Validation Checklist**:
```
- [ ] OpenAPI schema valid (no syntax errors)
- [ ] TypeScript types generated successfully
- [ ] Pydantic models generated successfully
- [ ] Migration SQL matches db_datamodel.md
- [ ] Test scaffolding created
```

### Phase 3: Implementation

**Goal**: Implement following TDD principles.

**TDD Cycle**:
```
1. RED: Write failing test
   - Test must fail for the right reason
   - Test must be specific to the requirement

2. GREEN: Implement minimal code
   - Only enough code to pass the test
   - No premature optimization

3. REFACTOR: Improve code quality
   - Maintain passing tests
   - Apply DRY, SOLID principles
```

**Implementation Rules**:
- Use generated types (never duplicate)
- Follow existing project patterns
- No TODO comments
- No partial implementations
- Coverage must be ≥80%

### Phase 4: Code Review

**Goal**: Self-review before human review.

**Review Checklist**:
```
Architecture:
- [ ] Follows existing patterns
- [ ] Single responsibility maintained
- [ ] Dependencies properly injected

Security:
- [ ] Input validation present
- [ ] No hardcoded secrets
- [ ] SQL injection prevented
- [ ] XSS prevented (frontend)

Quality:
- [ ] Error handling comprehensive
- [ ] Logging appropriate
- [ ] No dead code
- [ ] Names are descriptive
```

**Failure Handling**:
| Issue Type | Action |
|------------|--------|
| Architecture violation | Return to Phase 1 |
| Contract violation | Return to Phase 2 |
| Implementation bug | Fix in Phase 3 |
| Style issues | Auto-fix and continue |

### Phase 5: Test Impact Analysis

**Goal**: Ensure all affected tests are updated.

**Actions**:
1. Identify tests referencing changed code
2. Run affected test suite
3. Update tests broken by intentional changes
4. Investigate tests broken by unintentional changes
5. Verify coverage maintained

**Command**:
```bash
# Find tests referencing changed files
grep -r "changed_function_name" tests/

# Run affected tests
pytest tests/unit/services/test_changed_service.py -v
```

### Phase 6: Integration Validation

**Goal**: All automated checks pass.

**Checks**:
```bash
# Type checking
mypy app/

# Linting
ruff check app/

# Security scan
bandit -r app/

# Full test suite
pytest tests/ -v
```

**Gate**: All checks must pass before proceeding.

### Phase 7: E2E Testing (Workflow A Only)

**Goal**: Validate complete user journeys.

**Actions**:
1. Run integration tests
2. Run Playwright E2E tests
3. If failures:
   - Analyze failure logs
   - Attempt fix (max 2 attempts)
   - Escalate to human if fix fails

### Phase 8: Human Approval

**Goal**: Prepare for human review.

**Pull Request Preparation**:
```markdown
## Summary
[Brief description]

## Risk Assessment
- Risk Level: [Low/Medium/High]
- Workflow Used: [A/B]

## Changes
- Backend: X files changed
- Frontend: X files changed
- Database: [Migration description or N/A]
- Tests: X added, Y updated

## Validation
✅ Type checking passed
✅ Linting passed
✅ Security scan clean
✅ Test coverage: XX%
✅ E2E tests: [passed/N/A]

## Review Focus
[Specific areas needing attention]
```

---

## Error Recovery Protocol

### When Errors Occur

1. **Capture error details** (full stack trace, context)
2. **Analyze root cause** (not just symptoms)
3. **Determine if recoverable** within current phase
4. **If recoverable**: Fix and continue
5. **If not recoverable**: Escalate to human

### Escalation Triggers

Escalate to human when:
- Auto-fix attempts exhausted (max 3)
- Root cause unclear after investigation
- Security concern identified
- Architecture decision needed
- External dependency failure

### Escalation Format

```markdown
## Escalation Request

### Issue
[Description of the problem]

### Investigation
[What was tried and results]

### Root Cause Analysis
[Best understanding of why this is happening]

### Options
1. [Option A with trade-offs]
2. [Option B with trade-offs]

### Recommendation
[Preferred option if any]

### Blocked Pending
[What cannot proceed without human input]
```

---

## Quality Gates Summary

| Gate | Phase | Criteria | Failure Action |
|------|-------|----------|----------------|
| Design Approval | 1 | Human approves design | Revise design |
| Contract Valid | 2 | Schemas parse, types generate | Fix contracts |
| Tests Pass | 3 | All tests green | Fix implementation |
| Review Clean | 4 | No critical issues | Fix issues |
| Coverage Met | 5 | ≥80% coverage | Add tests |
| Checks Pass | 6 | Type/lint/security clean | Fix violations |
| E2E Pass | 7 | User journeys work | Fix or escalate |
| PR Approved | 8 | Human approves | Address feedback |

---

## References

- [10-DEVELOPMENT_WORKFLOW.md](../process/10-DEVELOPMENT_WORKFLOW.md) - Workflow details
- [12-TESTING_STRATEGY.md](../process/12-TESTING_STRATEGY.md) - Testing requirements
- [templates/DD-TEMPLATE.md](../templates/DD-TEMPLATE.md) - Design document template

---

**Document End**
