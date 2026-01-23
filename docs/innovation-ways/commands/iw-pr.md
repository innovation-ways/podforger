---
description: Generate a comprehensive PR description from branch commits
allowed-tools: Bash(git:*), Bash(gh:*), Read, Grep, Glob
---

# Pull Request Description Generator

## Step 1: Understand the Branch

Gather context about this branch:
- Current branch: !`git branch --show-current`
- Commits on this branch: !`git log main..HEAD --oneline`
- Files changed: !`git diff main..HEAD --stat`

## Step 2: Analyze All Changes

Read the full diff to understand the complete picture:
```bash
git diff main..HEAD
```

Identify:
- What feature/fix was implemented
- Which components were modified (backend, frontend, database)
- Any breaking changes or API modifications
- Database migrations added
- Tests added or modified

## Step 3: Calculate Risk Assessment

Based on the changes, determine the risk level using these factors:

| Factor | Low (1) | Medium (2) | High (3) |
|--------|---------|------------|----------|
| Database Changes | None | Column changes | New tables |
| API Changes | None | Modify existing | New endpoints |
| Components Affected | 1 | 2-3 | 4+ |
| Security Sensitivity | None | Auth-adjacent | Payment/PII |

**Risk Score = Sum of factors**
- Score ≤ 5: Low Risk (Workflow B)
- Score ≥ 6: Medium/High Risk (Workflow A)

## Step 4: Generate PR Description

Create a PR description following this template:

```markdown
## Summary
[2-3 sentences describing what this PR does and why]

## Risk Assessment
- **Risk Level**: [Low/Medium/High]
- **Risk Score**: [X/12]
- **Workflow Used**: [A (Full Pipeline) / B (Fast Track)]

## Changes

### Backend
- [List backend changes]

### Frontend
- [List frontend changes]

### Database
- [Migration description if applicable]

### Tests
- [X] Unit tests added/updated
- [X] Integration tests added/updated
- [X] E2E tests added/updated (if applicable)

## Validation Checklist
- [ ] Tests pass locally
- [ ] Linting passes
- [ ] Type checking passes
- [ ] No TODO comments in new code
- [ ] Documentation updated (if applicable)

## Related Issues
Closes #[issue-number]
```

## Step 5: Offer to Create PR

Ask if you want me to create the PR using:
```bash
gh pr create --title "<title>" --body "<body>"
```

Or just output the description for you to copy.
