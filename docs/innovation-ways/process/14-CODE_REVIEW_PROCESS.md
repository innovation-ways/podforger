# Code Review Process

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' code review process, including review requirements, severity levels, and feedback guidelines. Code review is a critical quality gate that catches issues before they reach production.

## Why This Matters

Without effective code review:
- **Bugs escape** to production that a second pair of eyes would catch
- **Knowledge silos** form when only one person understands the code
- **Technical debt** accumulates from unchallenged shortcuts
- **Junior developers** miss learning opportunities

Structured code review addresses this by providing consistent, constructive feedback.

---

## Review Requirements

### Who Reviews What

| Change Type | Required Reviewers | Approval Count |
|-------------|-------------------|----------------|
| Bug fix (< 50 lines) | Any team member | 1 |
| Feature (50-200 lines) | Team member with domain knowledge | 1 |
| Large feature (> 200 lines) | 2 team members, 1 senior | 2 |
| Architecture change | Tech lead + 1 team member | 2 |
| Security-sensitive | Security champion + 1 team member | 2 |
| Database migration | DBA or senior backend + 1 | 2 |

### Review Timeline

| PR Size | Expected Review Time | Maximum |
|---------|---------------------|---------|
| Small (< 100 lines) | 4 hours | 1 day |
| Medium (100-400 lines) | 8 hours | 2 days |
| Large (> 400 lines) | 24 hours | 3 days |

**Note**: Large PRs should be broken into smaller, reviewable chunks when possible.

---

## Review Checklist

### Automated Checks (Required to Pass)

- [ ] CI pipeline passes
- [ ] All tests pass
- [ ] Coverage threshold met (≥ 80%)
- [ ] No linting errors
- [ ] No type errors
- [ ] Security scan clean

### Code Quality

- [ ] Code is readable and well-organized
- [ ] Functions/methods have single responsibility
- [ ] No unnecessary complexity
- [ ] No code duplication
- [ ] Naming is clear and consistent
- [ ] No magic numbers (use constants)

### Architecture & Design

- [ ] Follows established patterns
- [ ] Appropriate abstraction level
- [ ] Dependencies flow correctly (no circular deps)
- [ ] Changes are in the right layer
- [ ] No tight coupling introduced

### Testing

- [ ] Tests cover happy path
- [ ] Tests cover error cases
- [ ] Tests cover edge cases
- [ ] Tests are readable and maintainable
- [ ] No tests skipped without reason
- [ ] Mocking is appropriate (not excessive)

### Security

- [ ] Input validation present
- [ ] No hardcoded secrets
- [ ] SQL injection prevented
- [ ] XSS prevented
- [ ] Auth/authorization checked
- [ ] Sensitive data handled properly

### Documentation

- [ ] Public APIs documented
- [ ] Complex logic explained
- [ ] README updated if needed
- [ ] API docs updated if endpoints changed
- [ ] Database changes in db_datamodel.md

### Performance

- [ ] No N+1 queries
- [ ] Appropriate indexing considered
- [ ] No unnecessary database calls
- [ ] Large collections paginated
- [ ] Caching considered where appropriate

---

## Issue Severity Levels

### Critical (Must Fix Before Merge)

Issues that **block merge** and must be resolved:

- Security vulnerabilities
- Data corruption risks
- Breaking changes to API contracts
- Production crash scenarios
- Major performance regressions
- Missing authentication/authorization

**Example Comments**:
```
🚨 CRITICAL: SQL injection vulnerability. User input is interpolated directly into query.

🚨 CRITICAL: This endpoint exposes user data without authorization check.

🚨 CRITICAL: This migration will delete existing data. Needs data preservation strategy.
```

### High (Should Fix Before Merge)

Issues that **should be fixed** but can be discussed:

- Significant code quality issues
- Missing error handling
- Missing tests for critical paths
- Performance issues (but not critical)
- Architecture violations
- Incomplete implementation

**Example Comments**:
```
⚠️ HIGH: Missing error handling for network failures. This will crash in production.

⚠️ HIGH: No tests for the error case. Please add test_create_with_invalid_data.

⚠️ HIGH: This violates our service layer pattern. Business logic should be in the service, not the router.
```

### Medium (Request Changes)

Issues that **should be addressed** but won't block merge:

- Code readability improvements
- Minor performance optimizations
- Better naming suggestions
- Documentation improvements
- Test coverage gaps (non-critical paths)

**Example Comments**:
```
📝 MEDIUM: Consider renaming `data` to `user_preferences` for clarity.

📝 MEDIUM: This could be simplified using a list comprehension.

📝 MEDIUM: Missing docstring for public method.
```

### Low (Suggestion/Nitpick)

Issues that are **optional** to address:

- Style preferences
- Alternative approaches
- Minor optimizations
- Educational comments

**Example Comments**:
```
💡 LOW: Nitpick - consider using f-string here for consistency.

💡 LOW: FYI - Python 3.12 supports this syntax natively.

💡 LOW: Optional - could extract this to a helper function for reuse.
```

---

## Providing Feedback

### Good Feedback Characteristics

1. **Specific**: Point to exact lines, provide examples
2. **Actionable**: Explain what to change and how
3. **Educational**: Explain why the change matters
4. **Respectful**: Critique code, not the person
5. **Balanced**: Acknowledge good work too

### Feedback Templates

#### Pointing Out Issues

```markdown
**Issue**: [Brief description]
**Location**: `file.py:123`
**Why it matters**: [Explanation]
**Suggested fix**:
```python
# Instead of this:
current_code()

# Consider this:
better_code()
```
```

#### Asking Questions

```markdown
**Question**: I'm not sure I understand the intent here.

Could you explain why we're [doing X] instead of [doing Y]?
This might be intentional, but I want to make sure I'm not missing something.
```

#### Suggesting Alternatives

```markdown
**Suggestion**: There might be a simpler approach here.

Have you considered using [X]? It would:
- Reduce code complexity
- Improve readability
- Follow the pattern we use in [similar_file.py]

Happy to discuss if you prefer the current approach!
```

### Feedback Anti-Patterns

**Avoid**:

| Bad | Better |
|-----|--------|
| "This is wrong" | "This could cause [specific issue]. Consider [alternative]" |
| "Why did you do it this way?" | "I'm curious about the reasoning here. Could you explain?" |
| "Obviously you should..." | "A common pattern for this is..." |
| "This is ugly" | "This could be more readable if we..." |
| "LGTM" (with no context) | "Looks good! I especially liked how you handled [X]" |

---

## Responding to Feedback

### Author Responsibilities

1. **Respond to all comments** - Even if just "Done" or "Will address"
2. **Ask for clarification** - If feedback is unclear
3. **Explain your reasoning** - If you disagree with feedback
4. **Be open to learning** - Reviews are learning opportunities
5. **Don't take it personally** - Feedback is about the code, not you

### Handling Disagreements

1. **Understand first**: Make sure you understand the concern
2. **Explain your reasoning**: Share why you chose your approach
3. **Find common ground**: Look for compromise solutions
4. **Escalate if needed**: Involve tech lead for architectural decisions
5. **Document the decision**: If going against feedback, document why

### Response Templates

#### Agreeing with Feedback

```markdown
Great catch! Fixed in [commit SHA].
```

#### Partially Agreeing

```markdown
Good point about [X]. I've addressed that.

For [Y], I'd like to keep the current approach because [reason].
Let me know if you have concerns.
```

#### Disagreeing Respectfully

```markdown
Thanks for the suggestion! I considered [alternative] but went with this approach because:
1. [Reason 1]
2. [Reason 2]

Would you like to discuss further, or is this explanation sufficient?
```

---

## Pull Request Best Practices

### PR Title Format

```
<type>(<scope>): <description>

Examples:
feat(auth): add password reset functionality
fix(episodes): correct date validation for future dates
refactor(services): extract common database operations
docs(api): update endpoint documentation
test(podcasts): add integration tests for CRUD operations
```

### PR Description Template

```markdown
## Summary
[Brief description of changes]

## Type of Change
- [ ] Bug fix (non-breaking change fixing an issue)
- [ ] New feature (non-breaking change adding functionality)
- [ ] Breaking change (fix or feature causing existing functionality to change)
- [ ] Refactoring (no functional changes)
- [ ] Documentation update

## Related Issues
Closes #123

## Changes Made
- [Change 1]
- [Change 2]

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] E2E tests added/updated (if applicable)

## Screenshots (if applicable)
[Add screenshots for UI changes]

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests pass locally
- [ ] No console.log/print statements
- [ ] No TODO comments without issue links

## Reviewer Notes
[Any specific areas you'd like reviewers to focus on]
```

### Keeping PRs Reviewable

| Guideline | Reason |
|-----------|--------|
| < 400 lines preferred | Easier to review thoroughly |
| Single concern per PR | Clearer review focus |
| Working commit | Each commit should pass tests |
| Clear commit messages | Easier to understand history |
| No unrelated changes | Don't sneak in "while I'm here" fixes |

---

## Self-Review Checklist

Before requesting review, authors should:

- [ ] Read through all changed files
- [ ] Verify all tests pass locally
- [ ] Remove debugging code (print statements, console.log)
- [ ] Remove commented-out code
- [ ] Verify no TODOs without issue references
- [ ] Update documentation if needed
- [ ] Write clear PR description
- [ ] Assign appropriate reviewers

---

## Review Meeting Guidelines

For complex PRs requiring discussion:

### Pre-Meeting

1. Author provides written summary of key decisions
2. Reviewers document main concerns
3. Schedule 30-minute meeting max

### During Meeting

1. Author walks through changes (10 min)
2. Reviewers ask questions (10 min)
3. Discuss disagreements (5 min)
4. Agree on action items (5 min)

### Post-Meeting

1. Author updates PR based on discussion
2. Document decisions in PR comments
3. Re-review changed sections

---

## Metrics & Continuous Improvement

### Review Metrics to Track

| Metric | Target | Purpose |
|--------|--------|---------|
| Review turnaround time | < 24 hours | Maintain velocity |
| Comments per PR | 2-10 | Ensure thorough review |
| Review cycles | < 3 | Minimize back-and-forth |
| Post-merge bugs | < 5% | Measure effectiveness |

### Monthly Review Retrospective

1. Review metrics from past month
2. Identify common issues found in reviews
3. Update coding standards if patterns emerge
4. Share learning opportunities team-wide
5. Adjust process if needed

---

## References

- [04-QUALITY_STANDARDS.md](../core/04-QUALITY_STANDARDS.md) - Quality criteria
- [Google Code Review Guidelines](https://google.github.io/eng-practices/review/)
- [Conventional Commits](https://www.conventionalcommits.org/)

---

**Document End**
