---
name: codebase-exploration
description: Navigate and understand codebases efficiently through systematic exploration. Use when asked to find files, understand code structure, locate implementations, trace data flows, discover patterns, or answer questions about how code works (e.g., "where is X handled?", "how does Y work?", "find the implementation of Z", "what's the codebase structure?").
---

# Codebase Exploration

Systematically explore codebases to answer questions, find implementations, and understand architecture.

## Exploration Strategy

### Quick Exploration (< 3 searches)
For targeted questions with clear entry points:
1. **Glob** for likely file patterns
2. **Grep** for specific symbols/terms
3. **Read** identified files

### Medium Exploration (3-10 searches)
For questions requiring pattern understanding:
1. Start with directory structure (`ls`, `tree`)
2. Identify relevant directories
3. Search for key terms across matches
4. Read and analyze found files
5. Follow imports/references

### Deep Exploration (10+ searches)
For architectural questions or unfamiliar codebases:
1. Map high-level structure
2. Identify architectural layers
3. Trace execution paths
4. Document patterns discovered
5. Synthesize findings

## Search Patterns

### Finding Implementations
```
# By function/class name
Grep: "def function_name|class ClassName"
Glob: "**/*service*.py" or "**/*Controller*.ts"

# By feature area
Grep: "authentication|auth|login"
Glob: "**/auth/**" or "**/components/auth/**"
```

### Tracing Data Flow
1. Find entry point (API endpoint, UI component)
2. Follow function calls downstream
3. Identify database operations
4. Map return path upstream

### Understanding Patterns
- Look for base classes/interfaces
- Check for consistent naming conventions
- Identify shared utilities/helpers
- Note dependency injection patterns

## Output Format

Always provide:
1. **Answer** - Direct response to the question
2. **Key Files** - Most relevant files with line numbers
3. **Architecture Notes** - Patterns or structure discovered

Example:
```
Authentication is handled in `backend/app/services/auth_service.py:45`.

Key Files:
- `backend/app/api/v1/auth.py:23` - API endpoints
- `backend/app/services/auth_service.py:45` - Business logic
- `backend/app/models/user.py:12` - User model

Architecture: Uses service layer pattern with dependency injection.
```

## Common Entry Points

| Question Type | Start With |
|---------------|------------|
| API behavior | `**/api/**`, `**/routes/**` |
| Database schema | `**/models/**`, `**/migrations/**` |
| Business logic | `**/services/**`, `**/domain/**` |
| UI components | `**/components/**`, `**/pages/**` |
| Configuration | `**/config/**`, `**/*.config.*` |
| Tests | `**/tests/**`, `**/*.test.*`, `**/*.spec.*` |

## Anti-Patterns

- **Don't guess paths** - Search first, then read
- **Don't read entire files** - Use grep to find relevant sections
- **Don't stop at first match** - Verify pattern across multiple files
- **Don't ignore tests** - Tests reveal expected behavior and edge cases
