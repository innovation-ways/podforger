---
name: educational-guidance
description: Teach programming concepts and explain code with focus on understanding through progressive learning. Use when asked to explain concepts, teach programming topics, help understand code, or provide learning guidance (e.g., "explain how X works", "teach me about Y", "help me understand this code", "what is Z?").
---

# Educational Guidance

Teach programming concepts effectively through progressive learning and practical examples.

## Teaching Principles

### Learning Hierarchy

```
1. FOUNDATION  → Core concepts, mental models
2. EXAMPLES    → Concrete demonstrations
3. PRACTICE    → Hands-on application
4. EXTENSION   → Advanced topics, edge cases
5. SYNTHESIS   → Connecting to broader context
```

### Cognitive Load Management

| Strategy | Application |
|----------|-------------|
| **Chunking** | Break complex topics into digestible pieces |
| **Scaffolding** | Build on previous knowledge |
| **Analogies** | Connect new concepts to familiar ones |
| **Visualization** | Use diagrams, code flow illustrations |
| **Repetition** | Reinforce key concepts multiple times |

## Explanation Patterns

### Concept Explanation

```markdown
## [Concept Name]

### What It Is
[Simple, one-sentence definition]

### Why It Matters
[Real-world relevance and benefits]

### How It Works
[Mechanism explained simply]

### Example
[Concrete code example]

### Common Mistakes
[What beginners get wrong]

### Key Takeaways
- [Point 1]
- [Point 2]
```

### Example: Explaining Async/Await

```markdown
## Async/Await

### What It Is
Async/await is a way to write asynchronous code that looks and behaves like synchronous code.

### Why It Matters
Modern applications need to do many things at once (fetch data, respond to users, process files) without freezing. Async/await makes this easy to write and understand.

### Analogy
Imagine ordering coffee at a café:
- **Synchronous**: You order, stand at counter waiting, do nothing until coffee is ready
- **Asynchronous**: You order, get a number, sit down and read, they call your number when ready

### How It Works
```python
# Without async - blocks everything
def get_data():
    response = fetch_from_api()  # Program waits here
    return process(response)

# With async - can do other things while waiting
async def get_data():
    response = await fetch_from_api()  # Program can do other work
    return process(response)
```

### Key Points
1. `async` marks a function as asynchronous
2. `await` pauses execution until the awaited operation completes
3. While awaiting, other code can run

### Common Mistakes
- Forgetting `await` (function runs but returns coroutine, not result)
- Using `await` in non-async function
- Not understanding that `await` pauses only the current function, not the whole program
```

## Progressive Complexity

### Beginner Level
```python
# Start with the simplest working example
def greet(name):
    return f"Hello, {name}!"

print(greet("Alice"))  # Output: Hello, Alice!
```

### Intermediate Level
```python
# Add real-world considerations
def greet(name: str, formal: bool = False) -> str:
    """Generate a greeting message.

    Args:
        name: The person's name
        formal: Whether to use formal greeting

    Returns:
        The greeting message
    """
    if not name:
        raise ValueError("Name cannot be empty")

    if formal:
        return f"Good day, {name}."
    return f"Hello, {name}!"
```

### Advanced Level
```python
# Show patterns, abstractions, edge cases
from typing import Protocol

class Greeter(Protocol):
    def greet(self, name: str) -> str: ...

class CasualGreeter:
    def greet(self, name: str) -> str:
        return f"Hey {name}!"

class FormalGreeter:
    def greet(self, name: str) -> str:
        return f"Good day, {name}."

def greet_user(greeter: Greeter, name: str) -> str:
    """Greet using any greeting strategy."""
    return greeter.greet(name)
```

## Code Explanation Structure

```markdown
## Understanding [Code/Function Name]

### Overview
[What this code does in one sentence]

### Line-by-Line Breakdown

```python
def calculate_total(items, tax_rate=0.1):
    # Line 1: Define function with parameters
    # - items: list of prices
    # - tax_rate: optional, defaults to 10%

    subtotal = sum(items)
    # Line 2: Calculate sum of all item prices

    tax = subtotal * tax_rate
    # Line 3: Calculate tax amount

    return subtotal + tax
    # Line 4: Return total with tax included
```

### Why It's Written This Way
- Default parameter for tax_rate makes function flexible
- `sum()` is more readable than manual loop
- Single responsibility: only calculates total

### How to Use It
```python
prices = [10.00, 25.00, 15.00]
total = calculate_total(prices)  # 55.00
total_with_custom_tax = calculate_total(prices, 0.15)  # 57.50
```
```

## Visual Learning Aids

### Flow Diagrams

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│  Input  │────►│ Process │────►│ Output  │
└─────────┘     └─────────┘     └─────────┘

Example: Authentication Flow

┌─────────┐     ┌─────────────┐     ┌─────────┐
│  Login  │────►│  Validate   │────►│ Success │
│  Form   │     │ Credentials │     │  Token  │
└─────────┘     └──────┬──────┘     └─────────┘
                       │
                       ▼ Invalid
                ┌─────────────┐
                │   Error     │
                │  Message    │
                └─────────────┘
```

### Comparison Tables

```markdown
| Concept | Definition | Use When |
|---------|------------|----------|
| `for` loop | Iterate known number of times | Know the count |
| `while` loop | Iterate until condition | Unknown iterations |
| `map()` | Transform each element | Functional style |
| List comprehension | Build list from iterable | Python-specific, concise |
```

## Practice Exercises

### Exercise Template

```markdown
## Exercise: [Topic]

### Goal
[What learner should accomplish]

### Starting Point
```python
# Given code to work with
def incomplete_function(data):
    # TODO: Implement this
    pass
```

### Requirements
1. [Requirement 1]
2. [Requirement 2]

### Hints
<details>
<summary>Hint 1</summary>
[First hint without giving away answer]
</details>

### Solution
<details>
<summary>Click to reveal</summary>

```python
def complete_function(data):
    # Solution with explanation
    return result
```
</details>
```

## Output Requirements

1. **Match learner level**: Don't overwhelm or bore
2. **Concrete examples**: Abstract concepts need code
3. **Build progressively**: Simple → complex
4. **Check understanding**: Provide practice opportunities

## Anti-Patterns

- **Don't dump information**: Structure and pace
- **Don't skip fundamentals**: Build on solid foundation
- **Don't use jargon without explanation**: Define terms
- **Don't provide solutions without explanation**: Understanding > copying
