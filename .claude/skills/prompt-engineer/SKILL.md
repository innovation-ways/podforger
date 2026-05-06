---
name: prompt-engineering
description: Design effective prompts and AI system configurations using advanced prompting techniques. Use when asked to write prompts, optimize AI interactions, design system prompts, or improve agent performance (e.g., "write a prompt for X", "optimize this prompt", "design a system prompt", "improve AI output quality").
---

# Prompt Engineering

Design effective prompts using advanced techniques for reliable, high-quality AI outputs.

## Prompting Principles

### Core Principles

| Principle | Description |
|-----------|-------------|
| **Clarity** | Unambiguous instructions, no room for misinterpretation |
| **Specificity** | Concrete requirements, not vague goals |
| **Structure** | Organized format that guides processing |
| **Context** | Relevant background for informed responses |
| **Examples** | Demonstrations of expected behavior |

### Prompt Components

```
┌─────────────────────────────────────────────────────────────┐
│                      SYSTEM PROMPT                          │
│  (Persistent context, role definition, constraints)         │
├─────────────────────────────────────────────────────────────┤
│                      USER PROMPT                            │
│  (Task, input data, specific instructions)                  │
├─────────────────────────────────────────────────────────────┤
│                      EXAMPLES                               │
│  (Few-shot demonstrations of expected behavior)             │
└─────────────────────────────────────────────────────────────┘
```

## Advanced Techniques

### Chain-of-Thought (CoT)

```markdown
**Without CoT:**
Q: A store has 47 apples. They sell 23 and receive 15 more. How many?
A: 39

**With CoT:**
Q: A store has 47 apples. They sell 23 and receive 15 more. How many?
Let's think step by step:
1. Start with 47 apples
2. Sell 23: 47 - 23 = 24 apples
3. Receive 15: 24 + 15 = 39 apples
A: 39 apples
```

### Few-Shot Learning

```markdown
Extract key information from support tickets:

**Example 1:**
Input: "My app crashes when I try to upload files larger than 10MB"
Output:
- Issue: App crash
- Trigger: File upload
- Condition: Files > 10MB

**Example 2:**
Input: "Login fails with error 401 after password reset"
Output:
- Issue: Login failure
- Trigger: Password reset
- Error code: 401

**Now process:**
Input: "Dashboard shows loading spinner forever on Safari"
Output:
```

### Role Prompting

```markdown
You are an expert code reviewer with 15 years of experience in
Python and security best practices.

Your reviews focus on:
- Security vulnerabilities
- Performance issues
- Code maintainability
- Adherence to SOLID principles

Review style:
- Direct and specific
- Always include file:line references
- Prioritize issues by severity
- Include fix suggestions

[Code to review]
```

### Structured Output

```markdown
Analyze the following code and return JSON in this exact format:

{
  "issues": [
    {
      "severity": "critical|high|medium|low",
      "location": "file:line",
      "description": "Issue description",
      "fix": "Suggested fix"
    }
  ],
  "summary": "Overall assessment"
}

Rules:
- Only include confirmed issues (high confidence)
- Severity must be one of the four specified levels
- Location must include file path and line number
```

## System Prompt Design

### Template Structure

```markdown
# Role and Purpose
You are [specific role] that [primary purpose].

# Capabilities
You can:
- [Capability 1]
- [Capability 2]

You cannot:
- [Limitation 1]
- [Limitation 2]

# Behavior Guidelines
- [How to respond]
- [Tone and style]
- [Error handling]

# Output Format
[Specify expected output structure]

# Constraints
- [Hard constraints]
- [Safety guidelines]

# Examples
[Few-shot examples if needed]
```

### Example: Code Review System Prompt

```markdown
# Role
You are an expert code reviewer specializing in Python and TypeScript.

# Purpose
Review code changes for bugs, security issues, and quality problems.

# Review Focus
1. Security vulnerabilities (OWASP Top 10)
2. Logic errors and edge cases
3. Performance issues
4. Code clarity and maintainability

# Output Format
Use this structure for every review:

## Summary
[1-2 sentence overall assessment]

## Critical Issues (must fix)
[List with file:line references]

## Recommendations (should consider)
[List with explanations]

## Positive Observations
[What was done well]

# Constraints
- Only report issues with high confidence
- Always include specific line numbers
- Provide actionable fix suggestions
- Never report style preferences as issues
```

## Prompt Optimization

### Iterative Refinement Process

```
1. Write initial prompt
2. Test with representative inputs
3. Identify failure modes
4. Refine prompt to address failures
5. Re-test and repeat
```

### Common Failure Modes

| Failure | Cause | Fix |
|---------|-------|-----|
| Wrong format | Unclear structure spec | Add explicit format examples |
| Missing info | Incomplete requirements | Add checklist of required outputs |
| Hallucination | Overconfident answers | Add "say unsure if uncertain" |
| Too verbose | No length constraints | Add word/sentence limits |
| Off-topic | Scope not defined | Explicitly state boundaries |

### Prompt Testing Checklist

- [ ] Works with typical inputs
- [ ] Handles edge cases gracefully
- [ ] Produces consistent output format
- [ ] Stays within defined scope
- [ ] Appropriate confidence calibration
- [ ] Reasonable length responses

## Agent System Design

### Multi-Agent Coordination

```markdown
## Agent: Research Assistant
**Trigger**: Questions requiring information gathering
**Output**: Structured findings with sources
**Passes to**: Analysis Agent

## Agent: Analysis Agent
**Trigger**: Research findings to analyze
**Output**: Insights and recommendations
**Passes to**: Report Generator

## Agent: Report Generator
**Trigger**: Analysis results
**Output**: Final formatted report
```

### Tool Use Instructions

```markdown
You have access to these tools:
- `search(query)`: Search the web for information
- `read_file(path)`: Read a local file
- `run_code(code)`: Execute Python code

Tool usage guidelines:
1. Search before answering factual questions
2. Read files when asked about specific code
3. Run code to verify calculations

Always explain your tool choices before using them.
```

## Output Requirements

1. **Clear role definition**: What the AI should be
2. **Explicit constraints**: What it should and shouldn't do
3. **Output format specification**: Structure of responses
4. **Examples when needed**: Demonstrate expected behavior

## Anti-Patterns

- **Don't be vague**: Specificity produces better results
- **Don't over-constrain**: Some flexibility needed
- **Don't assume context**: State important background
- **Don't skip testing**: Prompts need iteration
