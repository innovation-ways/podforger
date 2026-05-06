---
name: test-strategy-design
description: Design comprehensive testing strategies with systematic edge case detection. Use when asked to plan testing, identify test cases, design test coverage, or analyze quality requirements (e.g., "what tests do we need for X?", "design test strategy", "identify edge cases", "plan test coverage").
---

# Test Strategy Design

Design comprehensive testing strategies that ensure quality through systematic coverage and edge case detection.

## Strategy Framework

### Coverage Dimensions
- **Functional**: Features work as specified
- **Edge Cases**: Boundary conditions handled
- **Error Paths**: Failures handled gracefully
- **Integration**: Components work together
- **Performance**: Response times acceptable
- **Security**: Vulnerabilities prevented

### Test Pyramid

```
        /\
       /  \  E2E (10%)
      /----\  Critical user journeys
     /      \
    /--------\  Integration (20%)
   /          \  API contracts, DB operations
  /------------\
 /              \  Unit (70%)
/________________\  Business logic, utilities
```

## Test Case Identification

### Equivalence Partitioning
```
Input Range: 1-100

Partitions:
- Valid: 1, 50, 100 (boundaries + middle)
- Below: 0, -1, -100
- Above: 101, 1000
- Invalid type: "abc", null, undefined
```

### Boundary Value Analysis
```
Valid range: 1-100

Test values:
- 0 (just below)
- 1 (lower boundary)
- 2 (just above lower)
- 50 (nominal)
- 99 (just below upper)
- 100 (upper boundary)
- 101 (just above)
```

### Decision Table Testing
```
| Condition A | Condition B | Expected Result |
|-------------|-------------|-----------------|
| True        | True        | Action 1        |
| True        | False       | Action 2        |
| False       | True        | Action 3        |
| False       | False       | Action 4        |
```

## Edge Case Categories

### Input Edge Cases
- Empty values (null, undefined, "", [], {})
- Maximum length/size
- Special characters
- Unicode/emoji
- Negative numbers
- Zero
- Floating point precision

### State Edge Cases
- First item (empty → one)
- Last item (one → empty)
- Concurrent modifications
- Race conditions
- Session expiration
- Network timeout

### Data Edge Cases
- Duplicate entries
- Circular references
- Missing relationships
- Orphaned records
- Large datasets (pagination)

## Test Strategy Document

```markdown
## Test Strategy: [Feature Name]

### Scope
**In Scope:**
- User registration flow
- Email verification
- Password validation

**Out of Scope:**
- Third-party OAuth (separate story)

### Test Levels

#### Unit Tests
| Component | Test Cases | Priority |
|-----------|------------|----------|
| Validator | Email format, password strength | High |
| Service | Create user, handle duplicates | High |

#### Integration Tests
| Scenario | Systems | Priority |
|----------|---------|----------|
| User creation | API → DB | High |
| Email sending | Service → Email | Medium |

#### E2E Tests
| Journey | Steps | Priority |
|---------|-------|----------|
| Sign up | Form → verify → login | High |

### Edge Cases
| Category | Test Case | Expected |
|----------|-----------|----------|
| Empty email | Submit "" | Validation error |
| Long password | 1000 chars | Accepts or truncates |
| Duplicate email | Existing user | 409 Conflict |

### Test Data Requirements
- Valid user fixtures
- Edge case inputs
- Performance test data (1000 users)

### Quality Gates
- Unit: 80% coverage
- Integration: All critical paths
- E2E: All user journeys pass
- Performance: < 200ms response
```

## Quality Metrics

### Coverage Targets
| Test Type | Target | Measure |
|-----------|--------|---------|
| Unit | 80% | Line coverage |
| Integration | 100% | Critical paths |
| E2E | 100% | User journeys |

### Quality Indicators
- Test pass rate > 99%
- Flaky test rate < 1%
- Bug escape rate < 5%
- Mean time to detect < 1 day

## Output Requirements

1. **Complete coverage map**: All test types identified
2. **Prioritized test cases**: Critical first
3. **Edge case matrix**: Systematic boundary analysis
4. **Quality gates defined**: Clear pass/fail criteria

## Anti-Patterns

- **Don't test everything equally**: Focus on risk
- **Don't ignore edge cases**: They cause production bugs
- **Don't skip integration tests**: Unit tests aren't enough
- **Don't hardcode test data**: Use factories
