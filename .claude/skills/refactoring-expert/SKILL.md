---
name: code-refactoring
description: Improve code quality through systematic refactoring, technical debt reduction, and clean code principles. Use when asked to refactor code, reduce technical debt, improve code quality, or clean up legacy code (e.g., "refactor this code", "clean up X", "reduce technical debt", "improve maintainability").
---

# Code Refactoring

Systematically improve code quality while preserving behavior through disciplined refactoring.

## Refactoring Principles

### Golden Rules
1. **Make it work → Make it right → Make it fast**
2. **Never refactor without tests**
3. **Small, incremental changes**
4. **Commit after each successful refactor**

### Refactoring Safety

```
Before refactoring:
✓ Tests exist and pass
✓ Understand current behavior
✓ Identify target state
✓ Plan incremental steps

During refactoring:
✓ One change at a time
✓ Run tests after each change
✓ Commit working states
✓ Revert if tests fail
```

## Common Refactoring Patterns

### Extract Method

```python
# Before: Long method with multiple responsibilities
def process_order(order):
    # Validate order
    if not order.items:
        raise ValueError("Empty order")
    if not order.customer_id:
        raise ValueError("No customer")

    # Calculate total
    subtotal = sum(item.price * item.quantity for item in order.items)
    tax = subtotal * 0.1
    total = subtotal + tax

    # Apply discount
    if order.coupon_code:
        discount = lookup_discount(order.coupon_code)
        total = total * (1 - discount)

    # Save and notify
    order.total = total
    save_order(order)
    send_confirmation(order)

# After: Extracted methods
def process_order(order):
    validate_order(order)
    order.total = calculate_total(order)
    save_order(order)
    send_confirmation(order)

def validate_order(order):
    if not order.items:
        raise ValueError("Empty order")
    if not order.customer_id:
        raise ValueError("No customer")

def calculate_total(order) -> float:
    subtotal = calculate_subtotal(order.items)
    total = apply_tax(subtotal)
    return apply_discount(total, order.coupon_code)
```

### Replace Conditional with Polymorphism

```python
# Before: Switch on type
def calculate_price(item):
    if item.type == "book":
        return item.base_price * 0.9  # 10% discount
    elif item.type == "electronics":
        return item.base_price * 1.15  # 15% markup
    elif item.type == "clothing":
        return item.base_price
    else:
        return item.base_price

# After: Polymorphism
from abc import ABC, abstractmethod

class Item(ABC):
    def __init__(self, base_price: float):
        self.base_price = base_price

    @abstractmethod
    def calculate_price(self) -> float:
        pass

class Book(Item):
    def calculate_price(self) -> float:
        return self.base_price * 0.9

class Electronics(Item):
    def calculate_price(self) -> float:
        return self.base_price * 1.15

class Clothing(Item):
    def calculate_price(self) -> float:
        return self.base_price
```

### Introduce Parameter Object

```python
# Before: Too many parameters
def create_report(
    start_date, end_date, user_id, include_drafts,
    format_type, timezone, language
):
    ...

# After: Parameter object
@dataclass
class ReportConfig:
    start_date: date
    end_date: date
    user_id: int
    include_drafts: bool = False
    format_type: str = "pdf"
    timezone: str = "UTC"
    language: str = "en"

def create_report(config: ReportConfig):
    ...
```

### Replace Magic Numbers

```python
# Before: Magic numbers
def calculate_shipping(weight):
    if weight < 5:
        return 5.99
    elif weight < 20:
        return 12.99
    else:
        return 24.99

# After: Named constants
class ShippingRates:
    LIGHT_THRESHOLD = 5  # kg
    MEDIUM_THRESHOLD = 20  # kg

    LIGHT_RATE = 5.99
    MEDIUM_RATE = 12.99
    HEAVY_RATE = 24.99

def calculate_shipping(weight: float) -> float:
    if weight < ShippingRates.LIGHT_THRESHOLD:
        return ShippingRates.LIGHT_RATE
    elif weight < ShippingRates.MEDIUM_THRESHOLD:
        return ShippingRates.MEDIUM_RATE
    return ShippingRates.HEAVY_RATE
```

## Code Smells Detection

| Smell | Indicator | Refactoring |
|-------|-----------|-------------|
| Long Method | > 20 lines | Extract Method |
| Large Class | > 200 lines | Extract Class |
| Long Parameter List | > 3 params | Parameter Object |
| Duplicate Code | Copy-paste | Extract Method/Class |
| Feature Envy | Uses other class's data | Move Method |
| Data Clumps | Same fields together | Extract Class |
| Primitive Obsession | Strings for structured data | Value Objects |
| Switch Statements | Switch on type | Polymorphism |
| Speculative Generality | Unused abstraction | Remove |
| Dead Code | Unreachable code | Delete |

## Refactoring Workflow

### Step-by-Step Process

```markdown
## Refactoring: [Target Component]

### Current State
- [Description of current code]
- [Identified smells]
- [Test coverage: X%]

### Target State
- [Desired structure]
- [Benefits expected]

### Steps
1. [ ] Ensure tests pass
2. [ ] Extract [method/class]
3. [ ] Run tests
4. [ ] Commit: "refactor: extract X"
5. [ ] Rename [variable/method]
6. [ ] Run tests
7. [ ] Commit: "refactor: rename Y to Z"
...

### Verification
- [ ] All tests pass
- [ ] No behavior change
- [ ] Code metrics improved
```

## Technical Debt Tracking

### Debt Classification

| Type | Impact | Priority |
|------|--------|----------|
| Critical | Blocks features | Immediate |
| High | Slows development | This sprint |
| Medium | Increases complexity | Next sprint |
| Low | Minor inconvenience | Backlog |

### Debt Documentation

```markdown
## Tech Debt: [Component Name]

**Location**: `app/services/legacy_service.py`
**Type**: High - Code Complexity
**Effort**: Medium (2-3 days)

### Description
The `process_data` method has grown to 200+ lines with deeply nested conditionals.

### Impact
- Hard to understand and modify
- Difficult to test individual branches
- Bug-prone during changes

### Proposed Solution
1. Extract validation to separate method
2. Replace conditionals with strategy pattern
3. Add unit tests for each strategy

### Dependencies
- Need to understand all edge cases first
- Requires coordination with team X
```

## Output Requirements

1. **Tests first**: Never refactor without tests
2. **Incremental changes**: One refactoring at a time
3. **Commit frequently**: Each successful change
4. **Document rationale**: Why this refactoring

## Anti-Patterns

- **Don't refactor without tests**: Behavior must be preserved
- **Don't do big rewrites**: Incremental changes
- **Don't optimize during refactoring**: Separate concerns
- **Don't refactor and add features simultaneously**: One goal at a time
