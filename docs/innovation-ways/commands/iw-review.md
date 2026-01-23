---
description: Run comprehensive code review with project-specific checklist
allowed-tools: Read, Grep, Glob, Bash(git:*)
---

# Code Review with Innovation Ways Checklist

## Step 1: Identify Changes to Review

Get the current changes:
- Staged changes: !`git diff --cached --name-only`
- Unstaged changes: !`git diff --name-only`
- All changed vs main: !`git diff main..HEAD --name-only`

## Step 2: Read Changed Files

For each changed file, read and analyze the actual code changes.

## Step 3: Apply Review Checklist

### Architecture & Patterns

| Check | Status | Notes |
|-------|--------|-------|
| Follows layered architecture (API → Service → Repository) | ⬜ | |
| No business logic in API endpoints | ⬜ | |
| No ORM usage in presentation layer | ⬜ | |
| Dependency injection used for testability | ⬜ | |
| Existing project patterns followed | ⬜ | |

### Security (OWASP Top 10)

| Check | Status | Notes |
|-------|--------|-------|
| Input validation on all user inputs | ⬜ | |
| No SQL injection vulnerabilities | ⬜ | |
| No hardcoded secrets/credentials | ⬜ | |
| Authentication/authorization checked | ⬜ | |
| Prompt injection protection (if LLM inputs) | ⬜ | |
| Sensitive data not logged | ⬜ | |

### Code Quality

| Check | Status | Notes |
|-------|--------|-------|
| No TODO comments (use GitHub issues) | ⬜ | |
| No commented-out code | ⬜ | |
| No debug statements (print, console.log) | ⬜ | |
| Functions < 50 lines | ⬜ | |
| Clear, descriptive naming | ⬜ | |
| Type hints on all functions (Python) | ⬜ | |
| TypeScript strict mode compliance | ⬜ | |

### Error Handling

| Check | Status | Notes |
|-------|--------|-------|
| Exceptions caught and handled appropriately | ⬜ | |
| Meaningful error messages | ⬜ | |
| No bare except clauses | ⬜ | |
| API errors return proper status codes | ⬜ | |

### Database (if applicable)

| Check | Status | Notes |
|-------|--------|-------|
| Async operations used (async/await) | ⬜ | |
| N+1 query patterns avoided | ⬜ | |
| Indexes considered for new queries | ⬜ | |
| Migration has downgrade() function | ⬜ | |
| db_datamodel.md updated | ⬜ | |

### Testing

| Check | Status | Notes |
|-------|--------|-------|
| New code has tests | ⬜ | |
| Tests follow Arrange-Act-Assert pattern | ⬜ | |
| Edge cases covered | ⬜ | |
| Mocking used appropriately | ⬜ | |

### Frontend Specific (if applicable)

| Check | Status | Notes |
|-------|--------|-------|
| TanStack Query for server state | ⬜ | |
| No direct API calls (use lib/api/) | ⬜ | |
| Accessibility considered (ARIA) | ⬜ | |
| Loading and error states handled | ⬜ | |

## Step 4: Generate Review Report

```markdown
# Code Review Report

## Summary
- **Files Reviewed**: [count]
- **Issues Found**: [count by severity]
- **Overall**: ✅ Ready / ⚠️ Minor Issues / ❌ Needs Work

## Critical Issues (Must Fix)
[List any blocking issues]

## Warnings (Should Fix)
[List any significant concerns]

## Suggestions (Nice to Have)
[List any improvements]

## What's Good
[Highlight positive aspects]
```

## Step 5: Offer Assistance

If issues were found, ask if you want me to:
1. Fix the issues automatically
2. Explain any findings in more detail
3. Focus on a specific area
