# Post-Mortem Report: [Incident Title]

**Incident ID**: INC-YYYY-XXX
**Date of Incident**: YYYY-MM-DD HH:MM UTC
**Date of Report**: YYYY-MM-DD
**Report Author**: [Name]
**Severity**: P1 (Critical) | P2 (High) | P3 (Medium) | P4 (Low)

---

## Executive Summary

[2-3 sentence summary of what happened, impact, and resolution]

---

## Incident Timeline

All times in UTC.

| Time | Event |
|------|-------|
| HH:MM | [First indication of problem] |
| HH:MM | [Alert triggered / User report received] |
| HH:MM | [Team notified] |
| HH:MM | [Initial investigation began] |
| HH:MM | [Root cause identified] |
| HH:MM | [Fix deployed] |
| HH:MM | [Service restored] |
| HH:MM | [Incident closed] |

**Total Duration**: X hours Y minutes
**Time to Detection**: X minutes
**Time to Resolution**: X hours Y minutes

---

## Impact Assessment

### User Impact

| Metric | Value |
|--------|-------|
| Users affected | [Number or percentage] |
| Duration of impact | [Time] |
| Feature(s) affected | [List] |
| Data loss | Yes/No (if yes, describe) |

### Business Impact

| Metric | Value |
|--------|-------|
| Revenue impact | $X (estimated) |
| SLA violation | Yes/No |
| Customer complaints | [Number] |
| Support tickets | [Number] |

### Technical Impact

| Metric | Value |
|--------|-------|
| Services affected | [List] |
| Error rate during incident | X% |
| Failed requests | [Number] |
| Data corruption | Yes/No |

---

## Root Cause Analysis

### The Five Whys

1. **Why did the incident occur?**
   [Direct cause]

2. **Why did [direct cause] happen?**
   [Underlying cause 1]

3. **Why did [underlying cause 1] happen?**
   [Underlying cause 2]

4. **Why did [underlying cause 2] happen?**
   [Underlying cause 3]

5. **Why did [underlying cause 3] happen?**
   [Root cause]

### Root Cause Summary

[Clear statement of the fundamental root cause]

### Contributing Factors

- [Factor 1 that made the incident more likely or worse]
- [Factor 2]
- [Factor 3]

---

## Technical Details

### What Happened

[Detailed technical description of the failure]

### System State During Incident

```
[Relevant logs, metrics, or error messages]
```

### Why Detection Was Delayed (if applicable)

[Explain why it took time to detect the issue]

### Why Resolution Took Time (if applicable)

[Explain challenges in resolving the issue]

---

## Response Evaluation

### What Went Well

- [Effective aspect of response 1]
- [Effective aspect of response 2]
- [Team coordination that worked]

### What Could Be Improved

- [Area for improvement 1]
- [Area for improvement 2]
- [Process gap identified]

### Response Team

| Role | Person | Contribution |
|------|--------|--------------|
| Incident Commander | [Name] | [Role in response] |
| Technical Lead | [Name] | [Role in response] |
| Communications | [Name] | [Role in response] |
| Support | [Name] | [Role in response] |

---

## Action Items

### Immediate (Complete within 1 week)

| ID | Action | Owner | Due Date | Status |
|----|--------|-------|----------|--------|
| AI-001 | [Action description] | [Name] | YYYY-MM-DD | ⬜ Open |
| AI-002 | [Action description] | [Name] | YYYY-MM-DD | ⬜ Open |

### Short-term (Complete within 1 month)

| ID | Action | Owner | Due Date | Status |
|----|--------|-------|----------|--------|
| AI-003 | [Action description] | [Name] | YYYY-MM-DD | ⬜ Open |
| AI-004 | [Action description] | [Name] | YYYY-MM-DD | ⬜ Open |

### Long-term (Complete within 1 quarter)

| ID | Action | Owner | Due Date | Status |
|----|--------|-------|----------|--------|
| AI-005 | [Action description] | [Name] | YYYY-MM-DD | ⬜ Open |

### Prevention Measures

| Category | Measure |
|----------|---------|
| Monitoring | [New alert or dashboard to add] |
| Testing | [New test to prevent regression] |
| Process | [Process change to prevent recurrence] |
| Documentation | [Documentation to update] |
| Training | [Training needed for team] |

---

## Lessons Learned

### Technical Lessons

1. [Technical lesson 1]
2. [Technical lesson 2]

### Process Lessons

1. [Process lesson 1]
2. [Process lesson 2]

### Cultural Lessons

1. [Cultural lesson 1]

---

## Appendix

### Related Incidents

| Incident ID | Date | Relation |
|-------------|------|----------|
| INC-YYYY-XXX | YYYY-MM-DD | [How related] |

### References

- [Link to monitoring dashboard]
- [Link to relevant code change]
- [Link to Slack thread]
- [Link to support tickets]

### Glossary

| Term | Definition |
|------|------------|
| [Technical term] | [Explanation] |

---

## Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Author | [Name] | YYYY-MM-DD | |
| Reviewer | [Name] | YYYY-MM-DD | |
| Engineering Manager | [Name] | YYYY-MM-DD | |

---

## Post-Mortem Meeting Notes

**Meeting Date**: YYYY-MM-DD
**Attendees**: [List]

### Discussion Points

1. [Point discussed]
2. [Point discussed]

### Decisions Made

1. [Decision]
2. [Decision]

### Additional Action Items from Meeting

| ID | Action | Owner | Due Date |
|----|--------|-------|----------|
| AI-006 | [Action] | [Name] | YYYY-MM-DD |

---

## Follow-up Review

**30-Day Review Date**: YYYY-MM-DD

### Action Item Status

| ID | Status | Notes |
|----|--------|-------|
| AI-001 | ✅ Complete | [Notes] |
| AI-002 | 🔄 In Progress | [Notes] |
| AI-003 | ⬜ Not Started | [Notes] |

### Effectiveness Assessment

[Assessment of whether actions taken have been effective in preventing similar incidents]

---

**Document End**
