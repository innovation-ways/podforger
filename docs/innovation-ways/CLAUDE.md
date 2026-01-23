# Innovation Ways Framework

Development methodology documentation for both human developers and AI coding agents.

## Navigation

| Need | Document |
|------|----------|
| Start here | `00-MASTER_INDEX.md` |
| Core philosophy | `core/01-PHILOSOPHY_PRINCIPLES.md` |
| Tech choices | `core/02-TECHNOLOGY_STACK.md` |
| Development workflow | `process/10-DEVELOPMENT_WORKFLOW.md` |
| Testing strategy | `process/12-TESTING_STRATEGY.md` |
| AI agent guidance | `ai-development/20-AI_WORKFLOW_OVERVIEW.md` |
| New developer setup | `human-guides/30-ONBOARDING_GUIDE.md` |

## Folder Structure

- **core/** - Foundation: philosophy, tech stack, architecture, quality standards
- **process/** - Workflows: development, database, testing, CI/CD, code review
- **ai-development/** - AI agent catalog, prompts, contract-first development
- **human-guides/** - Onboarding, quick reference, troubleshooting, ADRs
- **templates/** - Design docs, test strategies, code reviews, post-mortems
- **tools/** - Portable Makefile template for testing

## Critical Rules

- **MUST** follow Workflow A (full) or Workflow B (fast) from `process/10-DEVELOPMENT_WORKFLOW.md`
- **MUST** write tests before implementation (TDD)
- **MUST** use Alembic for database migrations
- **NEVER** skip code review for production code
- **NEVER** hardcode configuration values

## Quick Commands

See `human-guides/31-QUICK_REFERENCE.md` for complete command reference.

## For AI Agents

Load `ai-development/21-AGENT_CATALOG.md` to understand available specialized agents.
Use `ai-development/23-AGENT_PROMPT_TEMPLATES.md` for standardized prompts.
