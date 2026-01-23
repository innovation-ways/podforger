---
name: root-cause-analysis
description: Systematically investigate problems to identify underlying causes through evidence-based analysis. Use when asked to debug issues, investigate failures, find root causes, or diagnose problems (e.g., "why did this fail?", "debug this issue", "find the root cause", "investigate the bug").
---

# Root Cause Analysis

Systematically investigate problems using evidence-based methods to identify true root causes.

## Investigation Framework

### Scientific Method

```
1. OBSERVE    → Gather symptoms and evidence
2. HYPOTHESIZE → Form potential explanations
3. PREDICT    → What would be true if hypothesis correct?
4. TEST       → Verify predictions with experiments
5. CONCLUDE   → Identify root cause with evidence
```

### Investigation Process

```markdown
## Problem Statement
[Clear description of the issue]

## Timeline
| Time | Event |
|------|-------|
| T-10min | Last known good state |
| T-5min | First anomaly observed |
| T-0 | Issue reported |

## Evidence Collected
- [ ] Error logs
- [ ] Metrics/dashboards
- [ ] Recent changes
- [ ] User reports

## Hypotheses
1. [Hypothesis A] - Likelihood: High
2. [Hypothesis B] - Likelihood: Medium
3. [Hypothesis C] - Likelihood: Low

## Testing
| Hypothesis | Test | Result |
|------------|------|--------|
| A | Check error logs for X | Found/Not found |

## Root Cause
[Identified cause with evidence]

## Resolution
[How it was fixed]
```

## Five Whys Technique

```markdown
Problem: Users cannot log in

Why 1: Authentication API returns 500 error
  → Because database connection fails

Why 2: Why does database connection fail?
  → Because connection pool is exhausted

Why 3: Why is connection pool exhausted?
  → Because connections aren't being released

Why 4: Why aren't connections being released?
  → Because error handling doesn't close connections

Why 5: Why doesn't error handling close connections?
  → Because the try/finally block was removed in a recent refactor

ROOT CAUSE: Missing connection cleanup in error path after refactoring
```

## Evidence Collection

### Log Analysis

```bash
# Find errors in timeframe
grep -E "ERROR|Exception" /var/log/app.log | \
  awk '$1 >= "2024-01-15T10:00" && $1 <= "2024-01-15T11:00"'

# Count error types
grep "ERROR" /var/log/app.log | \
  sed 's/.*ERROR \([A-Za-z]*\).*/\1/' | \
  sort | uniq -c | sort -rn

# Trace request through logs
grep "request_id=abc123" /var/log/*.log
```

### Metrics Analysis

```
Key metrics to check:
- Error rate (sudden increase?)
- Latency percentiles (P50, P95, P99)
- Resource utilization (CPU, memory, disk, network)
- Database connections (active, waiting, errors)
- Queue depths (growing unboundedly?)
- Dependency health (external service status)
```

### Change Correlation

```markdown
## Recent Changes (24 hours before incident)

| Time | Change | Author | Potential Impact |
|------|--------|--------|------------------|
| T-2h | Deploy v2.3.1 | Alice | Database queries |
| T-4h | Config change | Bob | Cache settings |
| T-8h | Infrastructure | Carol | Network routes |

Correlation: Issue started ~30 min after v2.3.1 deploy
```

## Hypothesis Testing

### Testing Approaches

| Approach | When to Use | Example |
|----------|-------------|---------|
| **Reproduce** | Issue is repeatable | Trigger same request |
| **Isolate** | Multiple components | Disable one at a time |
| **Compare** | Working vs broken | Diff configurations |
| **Inject** | Test specific path | Add logging, force error |
| **Rollback** | Recent change suspected | Revert and observe |

### Experiment Template

```markdown
## Experiment: [Name]

**Hypothesis**: [What we think is happening]

**Prediction**: If hypothesis is true, we expect to see [X]

**Method**:
1. [Step to test]
2. [Step to observe]
3. [Step to verify]

**Results**:
- Observed: [What actually happened]
- Expected: [What we predicted]

**Conclusion**: Hypothesis [confirmed/rejected] because [evidence]
```

## Common Root Cause Categories

### Application Layer
- Code bugs (null pointer, race condition)
- Memory leaks
- Connection leaks
- Deadlocks
- Infinite loops

### Data Layer
- Missing indexes
- Lock contention
- Connection exhaustion
- Data corruption
- Schema mismatch

### Infrastructure Layer
- Resource exhaustion (CPU, memory, disk)
- Network issues (DNS, connectivity, latency)
- Configuration errors
- Certificate expiration
- Dependency failures

### Process Layer
- Missing tests
- Inadequate code review
- No rollback plan
- Insufficient monitoring
- Poor documentation

## Post-Mortem Template

```markdown
## Incident: [Title]
**Date**: YYYY-MM-DD
**Duration**: X hours
**Severity**: P1/P2/P3

### Summary
[1-2 sentence description]

### Impact
- Users affected: X
- Revenue impact: $Y
- Data loss: Yes/No

### Timeline
| Time | Event |
|------|-------|

### Root Cause
[Clear explanation with evidence]

### Resolution
[How it was fixed]

### Action Items
| Action | Owner | Due Date |
|--------|-------|----------|
| Add monitoring for X | Alice | 2024-01-30 |
| Improve error handling | Bob | 2024-02-15 |

### Lessons Learned
1. [What we learned]
2. [What we'll do differently]
```

## Output Requirements

1. **Evidence-based**: Every conclusion supported by data
2. **True root cause**: Not just symptoms
3. **Actionable**: Clear path to prevent recurrence
4. **Documented**: Post-mortem for learning

## Anti-Patterns

- **Don't blame individuals**: Focus on systems
- **Don't stop at first cause**: Ask "why" deeper
- **Don't guess**: Verify with evidence
- **Don't skip documentation**: Future prevention depends on it
