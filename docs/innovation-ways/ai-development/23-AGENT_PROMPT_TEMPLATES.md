# Agent Prompt Templates

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: AI Agents (primary), Human Developers (launching agents)

---

## Overview

This document provides standardized prompt templates for launching AI agents. Consistent prompts ensure reproducible results, clear expectations, and efficient agent execution.

## Why This Matters

Ad-hoc prompts lead to:
- **Inconsistent output quality** from varying instructions
- **Missing context** that agents need for good decisions
- **Scope creep** from unclear boundaries
- **Wasted iterations** from misunderstandings

Standardized templates address this by providing proven, tested prompt structures.

---

## Prompt Structure

### Required Sections

Every agent prompt should include:

```markdown
## Task
[Clear description of what needs to be done]

## Context
[Relevant background information]

## Scope
[What is in scope / out of scope]

## Constraints
[Rules and limitations]

## Expected Output
[What the agent should deliver]
```

### Optional Sections

```markdown
## Related Files
[Files the agent should examine]

## Existing Patterns
[Patterns to follow or reference]

## Validation Criteria
[How to verify success]
```

---

## Phase-Specific Templates

### Phase 0: Task Analysis

```markdown
## Task
Analyze the following task and determine the appropriate workflow.

**Task Description**:
{task_description}

## Context
- Project: {project_name}
- Current sprint: {sprint_info}
- Related features: {related_features}

## Analysis Requirements
1. Identify explicit requirements
2. Identify implicit requirements
3. Flag any ambiguities
4. Calculate risk score:
   - Database Changes: 1 (none), 2 (columns), 3 (new tables)
   - API Changes: 1 (none), 2 (modify), 3 (new endpoints)
   - Components Affected: 1 (single), 2 (2-3), 3 (4+)
   - Security Sensitivity: 1 (none), 2 (auth-adjacent), 3 (PII/payment)
   - External Dependencies: 1 (none), 2 (existing), 3 (new)

## Expected Output
```
### Task Analysis

#### Understanding
[What the task requires]

#### Risk Assessment
| Factor | Score | Reason |
|--------|-------|--------|
| Database Changes | X | ... |
| API Changes | X | ... |
| Components Affected | X | ... |
| Security Sensitivity | X | ... |
| External Dependencies | X | ... |
| **Total** | **X** | |

#### Workflow Selection
[Workflow A/B] because [reasoning]

#### Initial File Assessment
- [file1.py] - [reason]
- [file2.ts] - [reason]

#### Ambiguities Requiring Clarification
- [Question 1]
- [Question 2]
```
```

---

### Phase 1: Design Document Creation

```markdown
## Task
Create a design document for the following feature.

**Feature**: {feature_name}
**Task ID**: {task_id}

## Context
- Related design docs: {related_docs}
- Affected systems: {affected_systems}
- Stakeholders: {stakeholders}

## Requirements
{requirements_list}

## Constraints
- Must follow existing patterns in: {pattern_files}
- Must maintain backward compatibility with: {compatibility_requirements}
- Performance requirements: {performance_requirements}
- Security requirements: {security_requirements}

## Expected Output
Create a design document following this structure:

```markdown
# DD-{task_id}: {feature_name}

## Overview
[Brief description]

## Requirements
### Functional Requirements
- FR-1: [requirement]
- FR-2: [requirement]

### Non-Functional Requirements
- NFR-1: [requirement]

## Technical Design

### Database Changes
[Table definitions, migrations needed]

### API Changes
[New/modified endpoints, request/response schemas]

### Component Changes
#### Backend
- [service/file]: [changes]

#### Frontend
- [component/file]: [changes]

## Test Strategy
### Unit Tests
- [what to test]

### Integration Tests
- [scenarios]

### E2E Tests
- [user journeys]

## Rollback Plan
[How to revert if issues arise]

## Security Considerations
[Auth, validation, data protection]

## Open Questions
[Any unresolved decisions]
```
```

---

### Phase 2: Contract Validation

```markdown
## Task
Validate all contracts for feature {feature_name} before implementation.

## Contracts to Validate
1. OpenAPI: {openapi_path}
2. Database: docs/db_datamodel.md (section: {table_name})
3. Migration: {migration_path}

## Validation Steps
1. Parse OpenAPI specification and verify:
   - Valid YAML syntax
   - All endpoints have operationId
   - All schemas are complete
   - Examples provided

2. Generate TypeScript types and verify:
   - Types compile without errors
   - All required fields present
   - Nullable fields marked correctly

3. Verify database documentation:
   - Table documented in db_datamodel.md
   - All columns documented
   - Foreign keys documented
   - Indexes documented

4. Cross-reference migration:
   - Migration SQL matches db_datamodel.md
   - Rollback function exists
   - Migration is atomic

## Expected Output
```
### Contract Validation Report

#### OpenAPI Validation
- [ ] Valid syntax
- [ ] operationIds present
- [ ] Schemas complete
- [ ] Examples provided
Issues: [list any]

#### TypeScript Generation
- [ ] Types generated
- [ ] Types compile
Issues: [list any]

#### Database Documentation
- [ ] Table documented
- [ ] Columns complete
- [ ] Relationships documented
Issues: [list any]

#### Migration Verification
- [ ] Matches documentation
- [ ] Downgrade exists
- [ ] Is atomic
Issues: [list any]

#### Overall Status
[PASS/FAIL with summary]
```
```

---

### Phase 3: Backend Implementation

```markdown
## Task
Implement backend functionality for {feature_name} following TDD.

## Design Document
{design_doc_path}

## Approved Contracts
- OpenAPI: {openapi_path}
- Database: docs/db_datamodel.md

## Implementation Requirements
1. Follow TDD cycle (Red → Green → Refactor)
2. Use generated types from contracts
3. Follow existing patterns in {pattern_files}
4. Achieve ≥80% test coverage

## Files to Create/Modify
- Model: {model_path}
- Schema: {schema_path}
- Service: {service_path}
- API: {api_path}
- Tests: {test_path}

## Constraints
- No TODO comments
- No partial implementations
- All error cases handled
- Logging at appropriate levels
- Async/await for all database operations

## Existing Patterns to Follow
Reference these files for patterns:
- {example_service_path}
- {example_api_path}
- {example_test_path}

## Expected Output
1. Working implementation matching design
2. Unit tests with ≥80% coverage
3. All validation checks passing
4. Summary of changes made
```

---

### Phase 3: Frontend Implementation

```markdown
## Task
Implement frontend functionality for {feature_name}.

## Design Document
{design_doc_path}

## Approved Contracts
- TypeScript types: {types_path}

## Implementation Requirements
1. Use generated types (do not duplicate)
2. Use TanStack Query for data fetching
3. Follow existing component patterns
4. Ensure accessibility (WCAG 2.1 AA)
5. Handle loading and error states

## Files to Create/Modify
- API client: {api_client_path}
- Hook: {hook_path}
- Component: {component_path}
- Tests: {test_path}

## Existing Patterns to Follow
Reference these files:
- API pattern: {example_api_path}
- Hook pattern: {example_hook_path}
- Component pattern: {example_component_path}

## Constraints
- No inline styles (use Tailwind)
- No prop drilling (use context or hooks)
- All text must be accessible
- Responsive design required

## Expected Output
1. Working components matching design
2. Type-safe API integration
3. Unit tests for components
4. Summary of changes made
```

---

### Phase 4: Code Review

```markdown
## Task
Review the implementation of {feature_name} for quality and correctness.

## Files to Review
{file_list}

## Review Checklist

### Architecture
- [ ] Follows existing patterns
- [ ] Single responsibility maintained
- [ ] Dependencies properly injected
- [ ] No circular dependencies

### Security
- [ ] Input validation present
- [ ] No hardcoded secrets
- [ ] SQL injection prevented
- [ ] XSS prevented (frontend)
- [ ] Authentication checked
- [ ] Authorization enforced

### Quality
- [ ] Error handling comprehensive
- [ ] Logging appropriate
- [ ] No dead code
- [ ] Names are descriptive
- [ ] Comments where necessary
- [ ] No TODO comments

### Performance
- [ ] N+1 queries prevented
- [ ] Appropriate caching
- [ ] No unnecessary re-renders (frontend)
- [ ] Large lists virtualized

### Testing
- [ ] Coverage ≥80%
- [ ] Edge cases covered
- [ ] Error paths tested
- [ ] Mocking appropriate

## Expected Output
```
### Code Review Report

#### Summary
[Overall assessment]

#### Critical Issues (Must Fix)
- [file:line] [issue description]

#### Important Issues (Should Fix)
- [file:line] [issue description]

#### Minor Issues (Consider Fixing)
- [file:line] [issue description]

#### Positive Observations
- [good patterns observed]

#### Recommendation
[APPROVE / REQUEST CHANGES / BLOCK]
```
```

---

### Phase 5: Test Impact Analysis

```markdown
## Task
Analyze test impact for changes in {feature_name}.

## Changed Files
{changed_file_list}

## Analysis Requirements
1. Find all tests that reference changed code
2. Identify tests that may be affected indirectly
3. Run affected tests and capture results
4. Identify tests needing updates

## Commands to Run
```bash
# Find tests referencing changed code
grep -r "{function_name}" tests/

# Run affected test suite
pytest {test_paths} -v --tb=short

# Check coverage
pytest {test_paths} --cov={module_path} --cov-report=term-missing
```

## Expected Output
```
### Test Impact Analysis

#### Directly Affected Tests
- [test_file.py::test_name] - [reason]

#### Indirectly Affected Tests
- [test_file.py::test_name] - [reason]

#### Test Execution Results
| Test | Status | Notes |
|------|--------|-------|
| test_name | PASS/FAIL | [notes] |

#### Tests Needing Updates
- [test_file.py::test_name] - [what needs changing]

#### Coverage Report
- Previous: X%
- Current: Y%
- Delta: +/-Z%

#### Recommendation
[Test suite status and required actions]
```
```

---

### Bug Fix (Workflow B)

```markdown
## Task
Fix the following bug using TDD approach.

**Bug Description**:
{bug_description}

**Steps to Reproduce**:
{reproduction_steps}

**Expected Behavior**:
{expected_behavior}

**Actual Behavior**:
{actual_behavior}

## Context
- Affected files: {affected_files}
- Related code: {related_code_paths}
- Environment: {environment_info}

## Fix Requirements
1. Write a failing test that reproduces the bug
2. Implement the minimal fix
3. Verify all tests pass
4. Ensure no regressions introduced

## Constraints
- Do not refactor unrelated code
- Do not change API contracts
- Do not modify database schema
- Keep changes minimal and focused

## Expected Output
```
### Bug Fix Summary

#### Root Cause
[What caused the bug]

#### Fix Applied
[What was changed]

#### Files Modified
- [file]: [change description]

#### Test Added
- [test_file::test_name]: [what it validates]

#### Verification
- [ ] New test passes
- [ ] All existing tests pass
- [ ] No type errors
- [ ] No lint errors

#### Regression Risk
[Assessment of potential side effects]
```
```

---

### E2E Test Creation

```markdown
## Task
Create E2E tests for {feature_name} user journeys.

## User Journeys to Test
1. {journey_1_description}
2. {journey_2_description}

## Test Requirements
- Use Playwright
- Follow Page Object pattern
- Include assertions for:
  - UI elements present
  - Data displayed correctly
  - Navigation works
  - Error states handled

## Existing Test Patterns
Reference: {existing_e2e_test_path}

## Test Data Setup
{test_data_requirements}

## Expected Output
1. E2E test files in {test_directory}
2. Page objects if needed
3. Test passing in headless mode
4. Screenshots captured on failure
```

---

## Utility Templates

### Codebase Exploration

```markdown
## Task
Explore the codebase to understand {topic}.

## Questions to Answer
1. {question_1}
2. {question_2}

## Starting Points
- {file_1}: {why_relevant}
- {file_2}: {why_relevant}

## Thoroughness
{quick | medium | very thorough}

## Expected Output
```
### Exploration Report: {topic}

#### Summary
[Brief overview]

#### Key Findings
1. [Finding 1]
2. [Finding 2]

#### File Locations
| What | Where |
|------|-------|
| [concept] | [path:line] |

#### Architecture Notes
[Relevant architectural insights]

#### Recommendations
[Next steps based on findings]
```
```

### Migration Creation

```markdown
## Task
Create an Alembic migration for {schema_change}.

## Database Change
{description_of_change}

## Migration Requirements
1. Include both upgrade() and downgrade()
2. Use server_default for new non-nullable columns
3. Batch data migrations appropriately
4. Test both directions

## Documentation Update
Update docs/db_datamodel.md with:
- New table/column documentation
- Updated table count if applicable
- New foreign keys/indexes

## Expected Output
1. Migration file at {migration_path}
2. Updated db_datamodel.md
3. Verification commands:
```bash
# Apply migration
alembic upgrade head

# Verify
psql -c "\d {table_name}"

# Rollback test
alembic downgrade -1

# Re-apply
alembic upgrade head
```
```

---

## Template Variables

When using templates, replace these variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `{task_description}` | The user's task request | "Add user notification preferences" |
| `{feature_name}` | Name of the feature | "notification-preferences" |
| `{task_id}` | Task/ticket ID | "F095" |
| `{project_name}` | Project name | "podforger" |
| `{file_path}` | Path to a file | "backend/app/services/user_service.py" |
| `{table_name}` | Database table name | "user_preferences" |

---

## Best Practices

### Writing Effective Prompts

1. **Be specific**: Vague prompts produce vague results
2. **Provide context**: Include relevant background information
3. **Set boundaries**: Clearly define what's in/out of scope
4. **Define success**: Describe what good output looks like
5. **Reference examples**: Point to existing patterns to follow

### Avoiding Common Mistakes

1. **Don't assume knowledge**: Include necessary file paths and patterns
2. **Don't be ambiguous**: "Improve" is vague; "Fix N+1 query" is specific
3. **Don't skip validation criteria**: Define how to verify success
4. **Don't forget constraints**: State what should NOT be changed

---

**Document End**
