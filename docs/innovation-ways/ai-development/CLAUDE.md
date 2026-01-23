# AI-Assisted Development

Guidance for AI coding agents working within the Innovation Ways framework.

## Documents

| File | Purpose |
|------|---------|
| `20-AI_WORKFLOW_OVERVIEW.md` | How AI drives development phases |
| `21-AGENT_CATALOG.md` | 30+ specialized agents and purposes |
| `22-CONTRACT_FIRST_DEVELOPMENT.md` | OpenAPI as source of truth |
| `23-AGENT_PROMPT_TEMPLATES.md` | Standardized prompts for tasks |

## Agent Selection

| Task | Recommended Agent |
|------|-------------------|
| Codebase exploration | Explore |
| Implementation planning | Plan |
| FastAPI development | fastapi-pro |
| Code quality review | code-reviewer |
| Frontend components | frontend-developer |
| Database design | database-architect |
| Test automation | test-automator |

## Contract-First Development

1. Design OpenAPI spec first
2. Generate types (TypeScript + Pydantic)
3. Implement against contract
4. Validate with contract tests

## Critical Rules

- **MUST** validate against `../core/04-QUALITY_STANDARDS.md`
- **MUST** use prompts from `23-AGENT_PROMPT_TEMPLATES.md`
- **MUST** follow workflow from `../process/10-DEVELOPMENT_WORKFLOW.md`
- **NEVER** generate code without understanding existing patterns
- **NEVER** skip test generation phase

## Phase-Specific Guidance

Each development phase has specific agent recommendations and prompts.
See `20-AI_WORKFLOW_OVERVIEW.md` for phase-by-phase instructions.
