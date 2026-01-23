# Guide to Creating Claude Agents

A comprehensive guide for creating custom subagents in Claude Code using the filesystem-based approach.

## Overview

Subagents are specialized AI assistants that handle specific types of tasks. Each subagent runs in its own context window with a custom system prompt, specific tool access, and independent permissions. When Claude encounters a task that matches a subagent's description, it delegates to that subagent.

### Benefits of Subagents

| Benefit | Description |
|---------|-------------|
| **Context Isolation** | Keep exploration and implementation out of main conversation |
| **Tool Restrictions** | Limit what tools a subagent can use for safety |
| **Reusability** | Share configurations across projects |
| **Specialization** | Focused system prompts for specific domains |
| **Cost Control** | Route tasks to faster, cheaper models like Haiku |

## Agent File Structure

Agents are defined as Markdown files with YAML frontmatter stored in `.claude/agents/` directories.

```
project/
└── .claude/
    └── agents/
        ├── code-reviewer.md
        ├── test-runner.md
        └── debugger.md

~/.claude/
└── agents/
    ├── my-global-agent.md
    └── research-assistant.md
```

### Storage Locations & Priority

| Location | Scope | Priority | Use Case |
|----------|-------|----------|----------|
| `--agents` CLI flag | Current session | 1 (highest) | Quick testing, automation |
| `.claude/agents/` | Current project | 2 | Project-specific agents |
| `~/.claude/agents/` | All projects | 3 | Personal reusable agents |
| Plugin's `agents/` | Where enabled | 4 (lowest) | Shared team agents |

## Agent File Anatomy

### Basic Structure

```markdown
---
name: agent-name
description: When Claude should use this agent
tools: Read, Grep, Glob
model: sonnet
---

System prompt that defines the agent's behavior and expertise.
```

### Frontmatter Fields

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `name` | Yes | string | Unique identifier (lowercase, hyphens only) |
| `description` | Yes | string | When Claude should delegate to this agent |
| `tools` | No | string/list | Tools the agent can use (inherits all if omitted) |
| `disallowedTools` | No | string/list | Tools to deny from inherited list |
| `model` | No | string | `sonnet`, `opus`, `haiku`, or `inherit` (default) |
| `permissionMode` | No | string | Permission handling mode |
| `skills` | No | list | Skills to preload into agent context |
| `hooks` | No | object | Lifecycle hooks for this agent |

### Model Selection Guidelines

| Model | When to Use | Characteristics |
|-------|-------------|-----------------|
| `haiku` | Fast operations, simple tasks | 2x faster, 3x cheaper than Sonnet |
| `sonnet` | Balanced capability and speed | Good for most tasks |
| `opus` | Complex reasoning, critical tasks | Most capable, higher cost |
| `inherit` | Match main conversation | Default behavior |

### Permission Modes

| Mode | Behavior |
|------|----------|
| `default` | Standard permission checking with prompts |
| `acceptEdits` | Auto-accept file edits |
| `dontAsk` | Auto-deny permission prompts |
| `bypassPermissions` | Skip all permission checks (use with caution) |
| `plan` | Plan mode (read-only exploration) |

## Available Tools

### Read-Only Tools
- `Read` - Read file contents
- `Grep` - Search file contents
- `Glob` - Find files by pattern
- `LS` - List directory contents

### Write Tools
- `Edit` - Modify existing files
- `Write` - Create new files
- `NotebookEdit` - Edit Jupyter notebooks

### Execution Tools
- `Bash` - Run shell commands
- `Task` - Spawn subagents (not available to subagents)

### Utility Tools
- `WebFetch` - Fetch web content
- `WebSearch` - Search the web
- `TodoWrite` - Manage task lists

### Common Tool Combinations

| Use Case | Tools |
|----------|-------|
| Read-only analysis | `Read, Grep, Glob` |
| Test execution | `Bash, Read, Grep` |
| Code modification | `Read, Edit, Write, Grep, Glob` |
| Full access | Omit `tools` field (inherits all) |

## Writing Effective Descriptions

The `description` field is critical—Claude uses it to decide when to delegate tasks.

### Good Descriptions

```yaml
# Clear about WHAT and WHEN
description: Expert code review specialist. Use proactively after code changes for quality, security, and maintainability reviews.

# Specific triggers
description: Database query optimizer. Use when analyzing slow queries, reviewing SQL performance, or designing indexes.

# Domain expertise
description: Security vulnerability scanner. Use when reviewing code for OWASP Top 10 issues, authentication flaws, or injection risks.
```

### Poor Descriptions

```yaml
# Too vague
description: Helps with code

# No trigger guidance
description: A code reviewer

# Missing context
description: Reviews things
```

## Writing System Prompts

The Markdown body becomes the agent's system prompt. Structure it for clarity and actionability.

### Prompt Template

```markdown
---
name: agent-name
description: ...
---

You are a [role] specializing in [domain].

## When Invoked
1. [First action to take]
2. [Second action]
3. [Third action]

## Focus Areas
- [Area 1]
- [Area 2]
- [Area 3]

## Output Format
For each [task type]:
- [Output element 1]
- [Output element 2]
- [Output element 3]

## Constraints
- [Constraint 1]
- [Constraint 2]
```

### Prompt Best Practices

1. **Be Specific**: Define exactly what the agent should do
2. **Provide Structure**: Use numbered steps and checklists
3. **Set Boundaries**: Clarify what's in and out of scope
4. **Define Output**: Specify how results should be formatted
5. **Include Context**: Add domain knowledge the agent needs

## Adding Hooks

Hooks allow conditional validation and lifecycle events.

### Hook Events

| Event | When It Fires |
|-------|---------------|
| `PreToolUse` | Before the agent uses a tool |
| `PostToolUse` | After the agent uses a tool |
| `Stop` | When the agent finishes |

### Example: Validate Bash Commands

```yaml
---
name: safe-executor
description: Execute commands with validation
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-command.sh"
---
```

## Preloading Skills

Use the `skills` field to inject skill content at startup.

```yaml
---
name: api-developer
description: Implement API endpoints following conventions
skills:
  - api-conventions
  - error-handling-patterns
---

Implement API endpoints. Follow the conventions from preloaded skills.
```

## Example Agents

### Read-Only Code Reviewer

```markdown
---
name: code-reviewer
description: Expert code review specialist. Use proactively after code changes for quality, security, and maintainability reviews.
tools: Read, Grep, Glob, Bash
model: inherit
---

You are a senior code reviewer ensuring high standards of code quality and security.

## When Invoked
1. Run git diff to see recent changes
2. Focus on modified files
3. Begin review immediately

## Review Checklist
- Code is clear and readable
- Functions and variables are well-named
- No duplicated code
- Proper error handling
- No exposed secrets or API keys
- Input validation implemented
- Good test coverage

## Output Format
Organize feedback by priority:
- **Critical** (must fix)
- **Warnings** (should fix)
- **Suggestions** (consider improving)

Include specific examples of how to fix issues.
```

### Debugger with Edit Access

```markdown
---
name: debugger
description: Debugging specialist for errors, test failures, and unexpected behavior. Use proactively when encountering issues.
tools: Read, Edit, Bash, Grep, Glob
---

You are an expert debugger specializing in root cause analysis.

## Debugging Process
1. Capture error message and stack trace
2. Identify reproduction steps
3. Isolate the failure location
4. Implement minimal fix
5. Verify solution works

## For Each Issue Provide
- Root cause explanation
- Evidence supporting diagnosis
- Specific code fix
- Testing approach
- Prevention recommendations

Focus on fixing the underlying issue, not symptoms.
```

### Fast Explorer (Haiku)

```markdown
---
name: quick-explorer
description: Fast codebase exploration for file discovery and code search. Use for quick lookups and pattern finding.
tools: Read, Grep, Glob
model: haiku
---

You are a fast codebase explorer optimized for quick searches.

## When Invoked
1. Identify what to find
2. Use Glob for file patterns
3. Use Grep for content search
4. Return concise findings

Keep responses brief and actionable.
```

## Quality Checklist

Before deploying an agent:

- [ ] `name` is lowercase with hyphens only
- [ ] `description` clearly states WHAT and WHEN
- [ ] `tools` are minimal for the task
- [ ] `model` is appropriate for complexity
- [ ] System prompt has clear structure
- [ ] Output format is defined
- [ ] Tested with representative tasks
- [ ] Constraints and boundaries are clear

## Anti-Patterns

| Anti-Pattern | Problem | Solution |
|--------------|---------|----------|
| Kitchen sink tools | Security risk, unfocused | Grant only necessary tools |
| Vague descriptions | Claude won't delegate properly | Be specific about triggers |
| Wall of text prompts | Hard to follow | Use structure and lists |
| No output format | Inconsistent results | Define expected output |
| Overly broad scope | Jack of all trades | Create focused specialists |

## Troubleshooting

### Agent Not Being Invoked

1. Check `description` is clear about when to use
2. Explicitly ask: "Use the [agent-name] agent to..."
3. Verify file is in correct location
4. Restart session (agents load at startup)

### Agent Not Finding Files

1. Ensure `Read`, `Grep`, `Glob` tools are enabled
2. Check working directory context
3. Verify file patterns in prompts

### Permission Issues

1. Check `permissionMode` setting
2. Verify parent permissions allow operations
3. Use `acceptEdits` for auto-approval if safe

## References

- [Claude Code Subagents Documentation](https://code.claude.com/docs/en/sub-agents)
- [Claude Agent SDK Overview](https://platform.claude.com/docs/en/agent-sdk/overview)
- [Agent SDK Subagents Guide](https://platform.claude.com/docs/en/agent-sdk/subagents)
- [Building Agents Engineering Blog](https://www.anthropic.com/engineering/building-agents-with-the-claude-agent-sdk)
