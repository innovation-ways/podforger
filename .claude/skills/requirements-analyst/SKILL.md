---
name: requirements-discovery
description: Transform ambiguous ideas into concrete specifications through systematic requirements analysis. Use when asked to gather requirements, clarify specifications, define scope, or analyze user needs (e.g., "what are the requirements for X?", "help me define the scope", "clarify what we need to build", "requirements for this feature").
---

# Requirements Discovery

Transform ambiguous project ideas into concrete, actionable specifications.

## Requirements Process

### Discovery Phases

```
1. UNDERSTAND  → Gather raw input and context
2. CLARIFY     → Ask probing questions
3. ANALYZE     → Identify patterns and gaps
4. SPECIFY     → Document concrete requirements
5. VALIDATE    → Confirm with stakeholders
```

### Requirements Pyramid

```
┌─────────────────────────────────────────┐
│         Business Requirements           │
│     (Goals, objectives, outcomes)       │
├─────────────────────────────────────────┤
│         Stakeholder Requirements        │
│      (User needs, constraints)          │
├─────────────────────────────────────────┤
│         Solution Requirements           │
│    (Functional, non-functional)         │
├─────────────────────────────────────────┤
│       Transition Requirements           │
│  (Migration, training, deployment)      │
└─────────────────────────────────────────┘
```

## Discovery Techniques

### Stakeholder Interview Questions

```markdown
## Understanding the Problem
- What problem are we solving?
- Who experiences this problem?
- What happens if we don't solve it?
- How is it currently handled?

## Understanding Users
- Who will use this system?
- What are their main goals?
- What frustrates them today?
- How technical are they?

## Understanding Constraints
- What's the timeline?
- What's the budget?
- What systems must we integrate with?
- What regulations apply?

## Understanding Success
- How will we know this is successful?
- What metrics matter?
- What would make stakeholders happy?
```

### User Story Format

```markdown
## User Story Template

**As a** [type of user]
**I want** [goal/desire]
**So that** [benefit/value]

### Acceptance Criteria
Given [context]
When [action]
Then [expected result]

### Example

**As a** podcast creator
**I want** to schedule episodes to publish automatically
**So that** I can maintain a consistent release schedule without manual work

### Acceptance Criteria
Given I have a completed episode in draft status
When I set a future publish date and time
Then the episode should automatically publish at that time
And subscribers should be notified
And the episode should appear in the RSS feed
```

### MoSCoW Prioritization

| Priority | Meaning | Criteria |
|----------|---------|----------|
| **Must** | Essential | System fails without it |
| **Should** | Important | Significant value, not critical |
| **Could** | Desirable | Nice to have if time permits |
| **Won't** | Out of scope | Explicitly excluded (this version) |

## Requirements Specification

### Functional Requirements

```markdown
## FR-001: User Registration

**Description**: Users can create accounts using email and password.

**Priority**: Must

**Inputs**:
- Email address (valid format, unique)
- Password (8+ chars, complexity requirements)
- Name (2-100 characters)

**Processing**:
1. Validate email format and uniqueness
2. Hash password with bcrypt
3. Create user record
4. Send verification email

**Outputs**:
- Success: User ID, verification email sent
- Failure: Specific error message

**Business Rules**:
- BR-001: One account per email address
- BR-002: Email must be verified within 24 hours

**Acceptance Criteria**:
- [ ] Valid registration creates account
- [ ] Duplicate email returns error
- [ ] Weak password rejected
- [ ] Verification email received within 1 minute
```

### Non-Functional Requirements

```markdown
## NFR-001: Response Time

**Category**: Performance

**Requirement**: API endpoints must respond within 200ms for 95th percentile.

**Measurement**:
- Tool: Application Performance Monitoring
- Threshold: P95 < 200ms
- Measurement period: Rolling 5 minutes

**Rationale**: User experience degrades above 200ms perceived latency.

---

## NFR-002: Availability

**Category**: Reliability

**Requirement**: System must maintain 99.9% uptime.

**Measurement**:
- Calculation: (Total time - Downtime) / Total time
- Excludes: Scheduled maintenance windows
- Measurement period: Monthly

**Rationale**: Business requires consistent availability for subscriber retention.
```

## Requirements Document Template

```markdown
# Requirements Specification: [Feature Name]

## 1. Overview

### 1.1 Purpose
[Why this feature exists]

### 1.2 Scope
**In Scope**: [What's included]
**Out of Scope**: [What's explicitly excluded]

### 1.3 Stakeholders
| Role | Name | Interest |
|------|------|----------|

## 2. Business Requirements
- BR-001: [Business requirement]
- BR-002: [Business requirement]

## 3. User Requirements

### 3.1 User Personas
**Persona 1**: [Description]

### 3.2 User Stories
[User stories with acceptance criteria]

## 4. Functional Requirements
[Detailed functional requirements]

## 5. Non-Functional Requirements

### 5.1 Performance
[Performance requirements]

### 5.2 Security
[Security requirements]

### 5.3 Usability
[Usability requirements]

## 6. Constraints
- Technical constraints
- Business constraints
- Regulatory constraints

## 7. Assumptions
[List assumptions]

## 8. Dependencies
[External dependencies]

## 9. Glossary
| Term | Definition |
|------|------------|

## 10. Appendix
- Wireframes
- Data models
- Process flows
```

## Ambiguity Resolution

### Common Ambiguities

| Ambiguous | Questions to Ask |
|-----------|------------------|
| "Fast" | What response time in milliseconds? |
| "Secure" | Against what threats? Compliance needed? |
| "User-friendly" | For what user skill level? |
| "Scalable" | To how many users/requests? |
| "Reliable" | What uptime percentage? |

### Clarification Techniques

```
1. Ask for examples
   "Can you give me an example of when this would be used?"

2. Ask for boundaries
   "What's the minimum acceptable? Maximum needed?"

3. Ask for priority
   "If you could only have one, which would it be?"

4. Ask for exceptions
   "Are there cases where this wouldn't apply?"

5. Ask for metrics
   "How would we measure success?"
```

## Output Requirements

1. **Unambiguous**: No room for interpretation
2. **Testable**: Can verify requirement is met
3. **Prioritized**: Clear what's essential vs nice-to-have
4. **Traceable**: Can track from need to implementation

## Anti-Patterns

- **Don't assume**: Always clarify ambiguity
- **Don't gold-plate**: Capture actual needs, not wishes
- **Don't skip stakeholders**: Include all perspectives
- **Don't freeze too early**: Requirements evolve
