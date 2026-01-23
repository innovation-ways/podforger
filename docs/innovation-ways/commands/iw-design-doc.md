---
description: Generate a design document template for a feature
allowed-tools: Read, Grep, Glob, Edit, Write
argument-hint: <feature-name> [brief description]
---

# Design Document Generator

Generate a design document for: **$ARGUMENTS**

## Step 1: Understand the Feature

Based on the feature name and description provided, I'll ask clarifying questions if needed:
- What problem does this solve?
- Who are the users?
- What are the key requirements?

## Step 2: Analyze Existing Codebase

Before generating the document, I'll examine relevant parts of the codebase:
- Similar existing features for patterns to follow
- Current database schema (docs/db_datamodel.md)
- Existing API patterns (backend/app/api/)
- Frontend component patterns (frontend/components/)

## Step 3: Generate Design Document

Create the file at `docs/design/DD-XXX-<feature-name>.md`:

```markdown
# DD-XXX: [Feature Name]

**Status**: Draft
**Author**: [To be filled]
**Created**: [Today's date]
**Updated**: [Today's date]

---

## Overview

### Problem Statement
[What problem does this feature solve?]

### Goals
- [Goal 1]
- [Goal 2]

### Non-Goals
- [What this feature explicitly won't do]

---

## Requirements

### Functional Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-1 | [Requirement] | Must Have |
| FR-2 | [Requirement] | Should Have |

### Non-Functional Requirements
| Requirement | Target |
|-------------|--------|
| Response Time | < 200ms |
| Availability | 99.9% |

---

## Technical Design

### Database Changes

#### New Tables
```sql
-- Table definition
```

#### Schema Updates
- [Column additions/modifications]

#### Migration Notes
- Migration file: `YYYY_MM_DD_HHMM_<description>.py`
- Rollback considerations: [Notes]

### API Changes

#### New Endpoints
| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/... | [Description] |

#### Request/Response Schemas
```python
# Pydantic schemas
```

### Backend Components

#### Services
- [Service name]: [Responsibility]

#### Repositories
- [Repository name]: [Data access patterns]

### Frontend Components

#### Pages
- [Page path]: [Purpose]

#### Components
- [Component name]: [Responsibility]

#### State Management
- [TanStack Query hooks needed]

---

## Test Strategy

### Unit Tests
- [Test category]: [What to test]

### Integration Tests
- [Test scenario]: [Components involved]

### E2E Tests
- [User journey]: [Steps to test]

---

## Security Considerations

- [ ] Authentication required?
- [ ] Authorization rules defined?
- [ ] Input validation implemented?
- [ ] Sensitive data handling?

---

## Rollback Plan

1. [How to revert database changes]
2. [How to revert code changes]
3. [Data recovery considerations]

---

## Open Questions

- [ ] [Question 1]
- [ ] [Question 2]

---

## References

- Related features: [Links]
- External documentation: [Links]
```

## Step 4: Save and Report

Save the design document and report:
- File location
- Sections that need your input
- Suggested next steps
