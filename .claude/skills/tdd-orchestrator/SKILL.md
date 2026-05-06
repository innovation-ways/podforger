---
name: tdd-workflow
description: Enforce test-driven development with red-green-refactor discipline and test-first practices. Use when asked to implement TDD, write test-first code, or coordinate TDD workflows (e.g., "implement X using TDD", "write tests first", "use test-driven development", "TDD for this feature").
---

# TDD Workflow Orchestration

Enforce disciplined test-driven development using the red-green-refactor cycle.

## TDD Cycle

```
┌─────────────────────────────────────────┐
│                                         │
│   RED → GREEN → REFACTOR → RED → ...   │
│                                         │
└─────────────────────────────────────────┘

RED:      Write a failing test
GREEN:    Write minimum code to pass
REFACTOR: Improve code, tests still pass
```

## TDD Process

### Step 1: RED - Write Failing Test

```python
# Write test FIRST - before any implementation
def test_calculate_discount_applies_percentage():
    # Arrange
    price = 100.00
    discount_percent = 10

    # Act
    result = calculate_discount(price, discount_percent)

    # Assert
    assert result == 90.00

# Run test → FAILS (function doesn't exist)
```

### Step 2: GREEN - Minimum Implementation

```python
# Write ONLY enough code to pass
def calculate_discount(price: float, discount_percent: int) -> float:
    return price - (price * discount_percent / 100)

# Run test → PASSES
```

### Step 3: REFACTOR - Improve

```python
# Improve design while keeping tests green
from decimal import Decimal

def calculate_discount(price: Decimal, discount_percent: int) -> Decimal:
    """Apply percentage discount to price.

    Args:
        price: Original price
        discount_percent: Discount percentage (0-100)

    Returns:
        Discounted price
    """
    discount_multiplier = Decimal(100 - discount_percent) / 100
    return price * discount_multiplier

# Run test → STILL PASSES
```

## TDD Checklist

For each feature/function:

```markdown
## TDD Progress: [Feature Name]

### Iteration 1: Basic Case
- [ ] RED: Write failing test for happy path
- [ ] GREEN: Implement minimum to pass
- [ ] REFACTOR: Clean up code

### Iteration 2: Edge Cases
- [ ] RED: Test for empty input
- [ ] GREEN: Handle empty input
- [ ] REFACTOR: Simplify handling

### Iteration 3: Error Cases
- [ ] RED: Test for invalid input
- [ ] GREEN: Add validation
- [ ] REFACTOR: Extract validator

### Iteration 4: Integration
- [ ] RED: Integration test
- [ ] GREEN: Wire up components
- [ ] REFACTOR: Improve interfaces
```

## Test Ordering Strategy

### Start Simple, Build Complexity

1. **Simplest case**: Empty or trivial input
2. **One item**: Single valid input
3. **Multiple items**: Collection handling
4. **Edge cases**: Boundaries, limits
5. **Error cases**: Invalid inputs, failures
6. **Integration**: Component interactions

### Example Progression

```python
# 1. Simplest case
def test_empty_list_returns_zero():
    assert sum_prices([]) == 0

# 2. One item
def test_single_price_returns_price():
    assert sum_prices([100]) == 100

# 3. Multiple items
def test_multiple_prices_returns_sum():
    assert sum_prices([100, 50, 25]) == 175

# 4. Edge case
def test_negative_price_raises_error():
    with pytest.raises(ValueError):
        sum_prices([-10])

# 5. Error case
def test_non_numeric_raises_error():
    with pytest.raises(TypeError):
        sum_prices(["invalid"])
```

## TDD Discipline Rules

### MUST Follow
1. **Never write production code without a failing test**
2. **Write only enough test to fail**
3. **Write only enough code to pass**
4. **Run tests after every change**
5. **Refactor only when tests are green**

### NEVER Do
1. **Write multiple tests before any implementation**
2. **Write more code than needed to pass**
3. **Skip the refactor step**
4. **Leave tests failing overnight**
5. **Refactor when tests are red**

## Test Quality Standards

### Good Test Characteristics
- **Fast**: Milliseconds, not seconds
- **Independent**: No test order dependency
- **Repeatable**: Same result every time
- **Self-validating**: Clear pass/fail
- **Timely**: Written before code

### Test Naming Convention
```
test_<unit>_<scenario>_<expected_result>

Examples:
test_calculate_discount_zero_percent_returns_original_price
test_validate_email_invalid_format_raises_validation_error
test_create_user_duplicate_email_returns_conflict
```

## Output Format

When implementing with TDD:

```markdown
## TDD Implementation: [Function Name]

### RED Phase
```python
def test_function_basic_case():
    result = function(input)
    assert result == expected
```
**Status**: ❌ FAILING (function not defined)

### GREEN Phase
```python
def function(input):
    return expected
```
**Status**: ✅ PASSING

### REFACTOR Phase
```python
def function(input: InputType) -> OutputType:
    """Clear docstring."""
    # Improved implementation
    return result
```
**Status**: ✅ STILL PASSING
```

## Output Requirements

1. **Show each phase**: RED → GREEN → REFACTOR explicitly
2. **Run tests after each phase**: Verify state
3. **Incremental complexity**: Simple → complex
4. **Complete coverage**: All paths tested

## Anti-Patterns

- **Don't skip RED**: Always start with failing test
- **Don't over-engineer in GREEN**: Minimum code only
- **Don't skip REFACTOR**: Technical debt accumulates
- **Don't test implementation**: Test behavior
