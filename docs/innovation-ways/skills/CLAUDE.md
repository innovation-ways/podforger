# Agent Skills

Skill files that extend Claude's capabilities for specific agent types.

## Documents

| File | Purpose |
|------|---------|
| `40-GUIDE_TO_CREATE_CLAUDE_SKILLS.md` | How to create skill files |
| `explore_agent.md` | Codebase exploration skill |

## Skill File Format

Each skill file follows the SKILL.md format:
```yaml
---
name: skill-name
description: What it does AND when to trigger
---

# Instructions
[Guidance Claude follows when skill activates]
```

## Creating New Skills

1. Read `40-GUIDE_TO_CREATE_CLAUDE_SKILLS.md` for structure and best practices
2. Reference `../ai-development/21-AGENT_CATALOG.md` for agent types needing skills
3. Create skill file with YAML frontmatter + markdown instructions
4. Keep under 500 lines, use references for detailed content

## Critical Rules

- **MUST** include both WHAT and WHEN in description
- **MUST** keep SKILL.md body under 500 lines
- **NEVER** use Windows-style paths (use `/` not `\`)
- **NEVER** include time-sensitive information

## Related

- Agent Catalog: `../ai-development/21-AGENT_CATALOG.md`
- Prompt Templates: `../ai-development/23-AGENT_PROMPT_TEMPLATES.md`
- Anthropic Skills: https://github.com/anthropics/skills
