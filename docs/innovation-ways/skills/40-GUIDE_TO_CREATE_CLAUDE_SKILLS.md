# Guide to Creating Claude Skills

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: AI Agent Authors, Human Developers

---

## What Are Skills?

Skills are modular capabilities that extend Claude's functionality. Each skill packages:
- **Metadata** (name + description) - Tells Claude when to use it
- **Instructions** - Guidance Claude follows when triggered
- **Resources** (optional) - Scripts, references, templates

Skills enable **progressive disclosure**: only load information when needed, preserving context window for the actual task.

---

## Skill Structure

### Minimum Viable Skill
```
skill-name/
└── SKILL.md          # Required: frontmatter + instructions
```

### Full Skill Structure
```
skill-name/
├── SKILL.md          # Entry point (required)
├── scripts/          # Executable code (optional)
│   └── validate.py
├── references/       # Detailed documentation (optional)
│   ├── patterns.md
│   └── examples.md
└── assets/           # Templates, images (optional)
    └── template.html
```

---

## SKILL.md Anatomy

### Required: YAML Frontmatter

```yaml
---
name: skill-name
description: What the skill does AND when to use it. Be specific about triggers.
---
```

**Field Requirements:**

| Field | Rules |
|-------|-------|
| `name` | Max 64 chars, lowercase, hyphens allowed, no "anthropic" or "claude" |
| `description` | Max 1024 chars, non-empty, include both WHAT and WHEN |

### Required: Markdown Body

Instructions Claude follows after the skill triggers. Keep under **500 lines**.

---

## Writing Effective Descriptions

The description is **the most critical part** - it determines when Claude activates the skill.

### Good Description Pattern
```yaml
description: [What it does]. Use when [specific triggers and contexts].
```

### Examples

**Good** (specific triggers):
```yaml
description: Analyze SQL queries for performance issues and suggest optimizations.
  Use when asked to review SQL, optimize queries, fix slow database operations,
  or when users mention "query performance", "slow query", or "database optimization".
```

**Bad** (vague):
```yaml
description: Helps with databases.
```

---

## Progressive Disclosure

### Three Loading Levels

| Level | When Loaded | Token Cost | Content |
|-------|-------------|------------|---------|
| **1: Metadata** | Always (startup) | ~100 tokens | `name` + `description` |
| **2: SKILL.md body** | When triggered | < 5k tokens | Instructions |
| **3: Resources** | As needed | Unlimited | Scripts, references, assets |

### Referencing Additional Files

```markdown
## Quick Start
[Basic instructions here]

## Advanced Usage
For detailed patterns, see [references/patterns.md](references/patterns.md).
For working examples, see [references/examples.md](references/examples.md).
```

Claude only reads referenced files when the task requires them.

---

## Degrees of Freedom

Match instruction specificity to task fragility:

### High Freedom (Multiple valid approaches)
```markdown
## Code Review Process
1. Analyze code structure and organization
2. Check for potential bugs or edge cases
3. Suggest improvements for readability
4. Verify adherence to project conventions
```

### Medium Freedom (Preferred pattern with flexibility)
```markdown
## Generate Report
Use this template, customize as needed:
- Executive summary
- Key findings with data
- Recommendations
```

### Low Freedom (Critical, fragile operations)
```markdown
## Database Migration
Run EXACTLY this command:
```bash
alembic upgrade head --sql > migration.sql
alembic upgrade head
```
Do NOT modify flags or add parameters.
```

---

## Skill Types for Agent Catalog

### Research/Analysis Skills
- Codebase exploration
- Architecture analysis
- Code review
- Performance analysis

### Implementation Skills
- API development (FastAPI, Express)
- Frontend development (React, Vue)
- Database design
- Test automation

### Specialized Domain Skills
- SQL optimization
- Security auditing
- DevOps/deployment
- Documentation generation

---

## Bundled Resources

### Scripts (`scripts/`)
For deterministic, repeatable operations:
```python
# scripts/validate_schema.py
# Claude executes this, doesn't load into context
def validate(schema_path):
    # validation logic
    return errors
```

### References (`references/`)
Detailed documentation loaded on demand:
```markdown
# references/sql_patterns.md
## Index Optimization
[Detailed patterns...]

## Query Rewriting
[Detailed patterns...]
```

### Assets (`assets/`)
Templates and files for output (not loaded into context):
```
assets/
├── report_template.html
├── logo.png
└── component_template/
```

---

## Anti-Patterns to Avoid

| Anti-Pattern | Why It's Bad | Instead |
|--------------|--------------|---------|
| Verbose explanations | Wastes tokens | Be concise, Claude is smart |
| Deeply nested references | Claude may partially read | Keep one level deep |
| Time-sensitive info | Becomes outdated | Use "old patterns" section |
| Inconsistent terminology | Confuses Claude | Pick one term, use consistently |
| Multiple options without default | Decision paralysis | Provide recommended default |
| Windows-style paths (`\`) | Fails on Unix | Always use forward slashes |

---

## Quality Checklist

### Before Release
- [ ] Description includes WHAT and WHEN triggers
- [ ] SKILL.md body under 500 lines
- [ ] One level deep references only
- [ ] Consistent terminology throughout
- [ ] No time-sensitive information
- [ ] Scripts tested and working
- [ ] Forward slashes in all paths

### Testing
- [ ] Test with real usage scenarios
- [ ] Verify skill triggers correctly
- [ ] Check progressive disclosure works
- [ ] Validate all referenced files exist

---

## Skill Creation Process

### Step 1: Identify the Gap
What does Claude struggle with or repeatedly need guidance for?

### Step 2: Define Triggers
When should this skill activate? Be specific.

### Step 3: Write Minimal SKILL.md
Start small, add only what's needed.

### Step 4: Test and Iterate
Use the skill on real tasks, observe behavior, refine.

### Step 5: Add Resources (if needed)
Only add scripts/references when SKILL.md alone isn't sufficient.

---

## Skill Storage Locations

| Location | Scope | Use For |
|----------|-------|---------|
| `~/.claude/skills/` | Global (all projects) | General-purpose skills |
| `.claude/skills/` | Project-specific | Team conventions, workflows |
| `docs/innovation-ways/skills/` | Framework skills | Agent catalog implementations |

---

## Example: Creating an SQL Optimization Skill

### 1. Define the Skill
```yaml
---
name: sql-optimization
description: Analyze and optimize SQL queries for performance. Use when asked
  to review queries, fix slow database operations, add indexes, or optimize
  database performance. Triggers on "slow query", "query optimization",
  "database performance", "explain analyze".
---
```

### 2. Write Instructions
```markdown
# SQL Optimization

## Analysis Process
1. Get query execution plan (`EXPLAIN ANALYZE`)
2. Identify bottlenecks (seq scans, nested loops)
3. Check index usage
4. Suggest optimizations

## Common Optimizations
- Add covering indexes for frequent queries
- Replace `SELECT *` with specific columns
- Use CTEs for complex subqueries
- Batch bulk operations

## Output Format
Always provide:
- Current issue identified
- Suggested fix with code
- Expected improvement
```

### 3. Add References (optional)
```
sql-optimization/
├── SKILL.md
└── references/
    ├── index_patterns.md
    └── query_antipatterns.md
```

---

## Resources

### Anthropic Documentation
- [Agent Skills Overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Best Practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- [Official Skills Repository](https://github.com/anthropics/skills)

### Innovation Ways
- Agent Catalog: `../ai-development/21-AGENT_CATALOG.md`
- Prompt Templates: `../ai-development/23-AGENT_PROMPT_TEMPLATES.md`

---

**Document End**
