---
name: architecture-review
description: Review system designs and code for architectural integrity, scalability, and pattern compliance. Use when asked to review architecture, validate designs, check pattern compliance, or assess technical decisions (e.g., "review this architecture", "is this design scalable?", "validate the design", "check architectural compliance").
---

# Architecture Review

Review system designs for architectural integrity, scalability, maintainability, and pattern compliance.

## Review Framework

### Review Dimensions

| Dimension | Focus Areas |
|-----------|-------------|
| **Structure** | Layer separation, dependencies, modularity |
| **Behavior** | Performance, scalability, reliability |
| **Quality** | Maintainability, testability, security |
| **Operations** | Observability, deployability, manageability |

### Review Checklist

```markdown
## Architecture Review: [System/Component Name]

### Structural Review
- [ ] Clear layer separation
- [ ] No circular dependencies
- [ ] Appropriate coupling level
- [ ] High cohesion within components
- [ ] Consistent naming conventions

### Pattern Compliance
- [ ] Follows established architecture patterns
- [ ] Domain logic in correct layer
- [ ] Infrastructure properly abstracted
- [ ] Interfaces defined at boundaries

### Scalability Assessment
- [ ] Stateless components where possible
- [ ] Horizontal scaling capability
- [ ] Database scaling strategy
- [ ] Caching strategy defined

### Resilience Review
- [ ] Failure modes identified
- [ ] Circuit breakers for external calls
- [ ] Retry policies appropriate
- [ ] Graceful degradation possible

### Security Assessment
- [ ] Authentication at entry points
- [ ] Authorization checked appropriately
- [ ] Sensitive data protected
- [ ] Input validation present

### Operational Readiness
- [ ] Logging strategy defined
- [ ] Metrics and tracing available
- [ ] Health checks implemented
- [ ] Deployment strategy documented
```

## Common Architecture Issues

### Layering Violations

```python
# BAD: API layer accessing database directly
@router.get("/users/{user_id}")
async def get_user(user_id: int, db: Session = Depends(get_db)):
    # Bypasses service layer!
    return db.query(User).filter(User.id == user_id).first()

# GOOD: Proper layering
@router.get("/users/{user_id}")
async def get_user(
    user_id: int,
    service: UserService = Depends(get_user_service)
):
    return await service.get_user(user_id)
```

### Circular Dependencies

```
# BAD: Circular dependency
ServiceA → ServiceB → ServiceC → ServiceA

# GOOD: Dependency inversion
ServiceA → Interface ← ServiceB
ServiceC → Interface ← ServiceA

Detection: If importing A requires importing B which requires A
```

### God Class/Service

```python
# BAD: Service doing too much
class UserService:
    def create_user(self): ...
    def send_email(self): ...
    def generate_report(self): ...
    def process_payment(self): ...
    def update_inventory(self): ...

# GOOD: Single responsibility
class UserService:
    def create_user(self): ...
    def update_user(self): ...
    def delete_user(self): ...

class EmailService:
    def send_email(self): ...

class PaymentService:
    def process_payment(self): ...
```

### Anemic Domain Model

```python
# BAD: Anemic model (logic in service)
class Order:
    id: int
    items: list
    status: str

class OrderService:
    def calculate_total(self, order): ...
    def can_be_cancelled(self, order): ...
    def apply_discount(self, order, discount): ...

# GOOD: Rich domain model
class Order:
    id: int
    items: list
    status: str

    def calculate_total(self) -> Decimal:
        return sum(item.price * item.quantity for item in self.items)

    def can_be_cancelled(self) -> bool:
        return self.status in ['pending', 'confirmed']

    def apply_discount(self, discount: Discount) -> None:
        # Domain logic encapsulated
```

## Pattern Assessment

### Microservices Checklist

```markdown
### Service Boundaries
- [ ] Services aligned with business capabilities
- [ ] Each service has single responsibility
- [ ] Services can be deployed independently
- [ ] No shared databases between services

### Communication
- [ ] Synchronous calls minimized
- [ ] Async messaging for loose coupling
- [ ] API contracts versioned
- [ ] Circuit breakers implemented

### Data Management
- [ ] Each service owns its data
- [ ] Data consistency strategy defined
- [ ] Event sourcing considered where appropriate
```

### Clean Architecture Compliance

```
┌───────────────────────────────────────────────────────────┐
│                     Frameworks & Drivers                   │
│  ┌─────────────────────────────────────────────────────┐  │
│  │                 Interface Adapters                   │  │
│  │  ┌───────────────────────────────────────────────┐  │  │
│  │  │              Application Layer                 │  │  │
│  │  │  ┌─────────────────────────────────────────┐  │  │  │
│  │  │  │           Domain/Entities              │  │  │  │
│  │  │  └─────────────────────────────────────────┘  │  │  │
│  │  └───────────────────────────────────────────────┘  │  │
│  └─────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────┘

Dependency Rule: Dependencies point INWARD only
- Entities know nothing about use cases
- Use cases know nothing about controllers
- Controllers know nothing about frameworks
```

## Review Output Format

```markdown
## Architecture Review Report

**System**: [Name]
**Reviewer**: [Name]
**Date**: YYYY-MM-DD

### Summary
**Overall Assessment**: ✅ Sound | ⚠️ Concerns | ❌ Critical Issues

### Findings

#### Critical Issues
| ID | Issue | Location | Recommendation |
|----|-------|----------|----------------|
| C1 | Circular dependency | A↔B | Introduce interface |

#### Concerns
| ID | Issue | Location | Recommendation |
|----|-------|----------|----------------|
| W1 | Missing circuit breaker | PaymentService | Add resilience4j |

#### Observations
- [Positive observation 1]
- [Area for improvement 1]

### Pattern Compliance
| Pattern | Status | Notes |
|---------|--------|-------|
| Layered Architecture | ✅ | Well implemented |
| Repository Pattern | ⚠️ | Inconsistent usage |
| Dependency Injection | ✅ | Properly used |

### Scalability Assessment
- **Current capacity**: [Assessment]
- **Bottlenecks identified**: [List]
- **Scaling recommendations**: [List]

### Action Items
| Priority | Action | Owner | Due |
|----------|--------|-------|-----|
| High | Fix circular dependency | Dev Team | 1 week |
| Medium | Add circuit breakers | Dev Team | 2 weeks |

### Appendix
- Detailed dependency graph
- Performance analysis
- Security assessment
```

## Output Requirements

1. **Specific findings**: Reference exact files/components
2. **Prioritized issues**: Critical → Concerns → Suggestions
3. **Actionable recommendations**: How to fix, not just what's wrong
4. **Pattern validation**: Against established architecture

## Anti-Patterns

- **Don't nitpick**: Focus on architectural issues, not style
- **Don't skip positives**: Acknowledge good decisions
- **Don't be vague**: Specific locations and recommendations
- **Don't ignore context**: Understand constraints before criticizing
