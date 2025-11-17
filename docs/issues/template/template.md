# Issue Template

## Metadata
- **Document ID**: `ISSUE-{MODULE}-{NUMBER}` (e.g., ISSUE-API-001)
- **Created**: YYYY-MM-DD
- **Status**: `Open` | `In Progress` | `Fixed` | `Verified`
- **Priority**: `Critical` | `High` | `Medium` | `Low`
- **Module**: (e.g., API, Services, Tasks, Audio Pipeline)
- **Type**: `Unimplemented Feature` | `Bug Fix` | `Test Update` | `Integration Issue`
- **Workflow**: `Workflow A - Full Pipeline` | `Workflow B - Fast Track`

---

## AI Development Strategy Context

**For Bug Fixes and Small Changes**:
- Use **Workflow B (Fast Track)** - 6 phases, 45-90 minutes
- Streamlined process: Impact Analysis → TDD Implementation → Test Sync → Code Review → Merge
- Reference: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

**For Feature Implementation or Contract Changes**:
- Use **Workflow A (Full Pipeline)** - 9 phases, 2-4 hours
- Complete process with contract validation, type generation, comprehensive review
- Reference: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`

**Quick Reference**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Agent Prompts: `docs/prompts/agents/`
- Automation Scripts: `scripts/AUTOMATION_SCRIPTS.md`

---

## Summary
Brief one-line description of the issue group.

---

## Affected Test Cases

### Test 1: `test_name_here`
**File**: `path/to/test_file.py:line_number`
**Status**: ❌ Failing | ⚠️ Error | ⏸️ Skipped

**Error Type**:
- `NotImplementedError` - Feature not yet implemented (TDD test)
- `AssertionError` - Logic bug causing assertion failure
- `AttributeError` - Missing attribute/method
- `TypeError` - Type mismatch
- `IntegrityError` - Database constraint violation
- `Other` - (specify)

**Error Message**:
```
Paste exact error message here
```

**Root Cause**:
Explain why the test is failing (unimplemented service, incorrect logic, schema mismatch, etc.)

**Implementation Required**:
- [ ] Task 1: Description
- [ ] Task 2: Description
- [ ] Task 3: Description

---

### Test 2: `test_name_here`
(Repeat structure for each test in this issue group)

---

## Implementation Plan

### Phase 1: Foundation
1. **Task**: Description
   - **Files to Create/Modify**: List files
   - **Dependencies**: Prerequisites or related issues
   - **Estimated Complexity**: Low | Medium | High

### Phase 2: Core Logic
(Continue with phased breakdown)

### Phase 3: Integration
(Integration steps)

### Phase 4: Testing & Validation
- [ ] All affected tests pass
- [ ] Coverage increases by X%
- [ ] No new test failures introduced
- [ ] Code review completed

---

## TDD Workflow

### 🔴 RED
- Current state: Tests are failing (expected for TDD)
- Verify tests are written correctly and test the right behavior

### 🟢 GREEN
- Implement minimal code to make tests pass
- Focus on correctness, not optimization

### 🔵 REFACTOR
- Clean up implementation
- Improve structure and readability
- Ensure tests still pass

---

## Success Criteria
- [ ] All tests in this group pass
- [ ] Code coverage meets 80%+ target
- [ ] No regression in other test suites
- [ ] Documentation updated
- [ ] Code review approved

---

## Notes
Additional context, dependencies, or considerations.

---

## Related Issues
- Links to related issue documents
- Dependencies between issues
