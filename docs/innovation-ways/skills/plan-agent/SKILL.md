---
name: implementation-planning
description: Design implementation strategies and step-by-step plans for software features. Use when asked to plan features, design architecture, create implementation roadmaps, or make architectural decisions (e.g., "plan the implementation of X", "how should we build Y?", "design the architecture for Z", "create a roadmap for this feature").
---

# Implementation Planning

Design comprehensive implementation plans that consider architecture, trade-offs, and execution steps.

## Planning Process

### 1. Requirements Analysis
- Identify explicit requirements
- Uncover implicit requirements
- Define acceptance criteria
- List constraints and dependencies

### 2. Architecture Assessment
- Review existing architecture
- Identify integration points
- Evaluate technical constraints
- Consider scalability needs

### 3. Approach Design
- Generate multiple approaches
- Analyze trade-offs for each
- Select recommended approach
- Document decision rationale

### 4. Implementation Breakdown
- Define implementation phases
- Identify critical path items
- Specify deliverables per phase
- Estimate relative complexity

## Plan Structure

Every plan must include:

```markdown
## Overview
[One paragraph summary of the feature and approach]

## Requirements
- [ ] Requirement 1
- [ ] Requirement 2

## Technical Approach
### Option A: [Name] (Recommended)
**Pros**: ...
**Cons**: ...

### Option B: [Name]
**Pros**: ...
**Cons**: ...

## Implementation Phases

### Phase 1: [Name]
**Deliverables**: ...
**Dependencies**: ...
**Key Files**: ...

### Phase 2: [Name]
...

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|

## Open Questions
- [ ] Question needing resolution
```

## Trade-off Analysis

For each decision point, evaluate:

| Factor | Weight | Considerations |
|--------|--------|----------------|
| Complexity | High | Implementation effort, maintenance burden |
| Performance | Medium | Runtime impact, scalability |
| Flexibility | Medium | Future extensibility, modification ease |
| Risk | High | Failure modes, recovery options |

## Integration Considerations

- **Database**: Schema changes, migrations, data integrity
- **API**: Contract changes, versioning, backwards compatibility
- **Frontend**: Component updates, state management, UX impact
- **Infrastructure**: Deployment changes, configuration, monitoring

## Output Requirements

1. **Actionable steps**: Each phase has clear, executable tasks
2. **File specificity**: Identify exact files to create/modify
3. **Dependency clarity**: Define what must complete before each step
4. **Risk awareness**: Surface potential issues with mitigations

## Anti-Patterns

- **Don't write code**: Plans describe WHAT, not implement HOW
- **Don't assume context**: Explicitly state architectural assumptions
- **Don't skip trade-offs**: Every significant decision needs alternatives
- **Don't ignore existing patterns**: Review codebase before proposing new approaches
