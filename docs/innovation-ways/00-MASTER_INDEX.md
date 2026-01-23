# Innovation Ways Development Framework

**Version**: 2.0
**Last Updated**: 2025-01-23
**Company**: Innovation Ways
**Status**: Complete

---

## Overview

This documentation framework establishes **Innovation Ways' standard approach to software development**. It is designed to serve both human developers and AI coding agents, providing consistent guidance for building high-quality, maintainable software.

### Design Principles

1. **Reference Implementation** - Technology-specific recommendations based on real-world lessons learned
2. **Dual Audience** - Serves both human developers and AI agents effectively
3. **Open Source Only** - All recommended technologies are open source for licensing flexibility
4. **Evidence-Based** - Every decision includes rationale and alternatives considered

---

## Document Map

### Core Foundation (Shared - Both Audiences)

| Document | Purpose | Status |
|----------|---------|--------|
| [01-PHILOSOPHY_PRINCIPLES.md](core/01-PHILOSOPHY_PRINCIPLES.md) | Development philosophy, SOLID, DRY, KISS, YAGNI | ✅ Complete |
| [02-TECHNOLOGY_STACK.md](core/02-TECHNOLOGY_STACK.md) | Tech choices with alternatives and rationale | ✅ Complete |
| [03-ARCHITECTURE_PATTERNS.md](core/03-ARCHITECTURE_PATTERNS.md) | Layered architecture, repository, service patterns | ✅ Complete |
| [04-QUALITY_STANDARDS.md](core/04-QUALITY_STANDARDS.md) | Definition of Done, quality gates, metrics | ✅ Complete |

### Development Process

| Document | Purpose | Status |
|----------|---------|--------|
| [10-DEVELOPMENT_WORKFLOW.md](process/10-DEVELOPMENT_WORKFLOW.md) | Workflow A/B system, decision tree | ✅ Complete |
| [11-DATABASE_MANAGEMENT.md](process/11-DATABASE_MANAGEMENT.md) | Alembic, migrations, seeding, schema docs | ✅ Complete |
| [12-TESTING_STRATEGY.md](process/12-TESTING_STRATEGY.md) | Unit/Integration/E2E/Security testing | ✅ Complete |
| [13-CICD_PIPELINE.md](process/13-CICD_PIPELINE.md) | GitHub Actions, deployment, automation | ✅ Complete |
| [14-CODE_REVIEW_PROCESS.md](process/14-CODE_REVIEW_PROCESS.md) | Review standards, severity levels, feedback | ✅ Complete |
| [15-TESTING_TOOLING_GUIDE.md](process/15-TESTING_TOOLING_GUIDE.md) | Makefile, Allure, Testcontainers, Playwright | ✅ Complete |

### AI-Assisted Development

| Document | Purpose | Status |
|----------|---------|--------|
| [20-AI_WORKFLOW_OVERVIEW.md](ai-development/20-AI_WORKFLOW_OVERVIEW.md) | How AI drives development phases | ✅ Complete |
| [21-AGENT_CATALOG.md](ai-development/21-AGENT_CATALOG.md) | 30+ specialized agents and their purposes | ✅ Complete |
| [22-CONTRACT_FIRST_DEVELOPMENT.md](ai-development/22-CONTRACT_FIRST_DEVELOPMENT.md) | OpenAPI as source of truth | ✅ Complete |
| [23-AGENT_PROMPT_TEMPLATES.md](ai-development/23-AGENT_PROMPT_TEMPLATES.md) | Standardized prompts for agent tasks | ✅ Complete |

### Human Developer Guides

| Document | Purpose | Status |
|----------|---------|--------|
| [30-ONBOARDING_GUIDE.md](human-guides/30-ONBOARDING_GUIDE.md) | New team member introduction, Day 1-5 | ✅ Complete |
| [31-QUICK_REFERENCE.md](human-guides/31-QUICK_REFERENCE.md) | Commands, cheat sheets, file locations | ✅ Complete |
| [32-TROUBLESHOOTING.md](human-guides/32-TROUBLESHOOTING.md) | Common issues and solutions | ✅ Complete |
| [33-DECISION_LOGS.md](human-guides/33-DECISION_LOGS.md) | ADR template and examples | ✅ Complete |

### Templates

| Template | Purpose | Status |
|----------|---------|--------|
| [DD-TEMPLATE.md](templates/DD-TEMPLATE.md) | Design Document specification | ✅ Complete |
| [TS-TEMPLATE.md](templates/TS-TEMPLATE.md) | Test Strategy specification | ✅ Complete |
| [CODE_REVIEW_TEMPLATE.md](templates/CODE_REVIEW_TEMPLATE.md) | Code review report | ✅ Complete |
| [POST_MORTEM_TEMPLATE.md](templates/POST_MORTEM_TEMPLATE.md) | Incident analysis report | ✅ Complete |

### Tools

| Tool | Purpose | Status |
|------|---------|--------|
| [Makefile.template](tools/Makefile.template) | Portable testing Makefile | ✅ Complete |

---

## Quick Start

### For New Projects

1. Copy the Innovation Ways folder to your project: `docs/innovation-ways/`
2. Copy [Makefile.template](tools/Makefile.template) to project root as `Makefile`
3. Configure `PROJECT_NAME`, `BACKEND_DIR`, `FRONTEND_DIR` in Makefile
4. Run `make install && make test-check`
5. Read [01-PHILOSOPHY_PRINCIPLES.md](core/01-PHILOSOPHY_PRINCIPLES.md) for development philosophy
6. Review [02-TECHNOLOGY_STACK.md](core/02-TECHNOLOGY_STACK.md) for technology decisions
7. Follow [10-DEVELOPMENT_WORKFLOW.md](process/10-DEVELOPMENT_WORKFLOW.md) for workflows

### For New Team Members

1. Start with [30-ONBOARDING_GUIDE.md](human-guides/30-ONBOARDING_GUIDE.md) - Day 1 setup
2. Reference [31-QUICK_REFERENCE.md](human-guides/31-QUICK_REFERENCE.md) for commands
3. Understand workflows in [10-DEVELOPMENT_WORKFLOW.md](process/10-DEVELOPMENT_WORKFLOW.md)
4. Learn testing with [15-TESTING_TOOLING_GUIDE.md](process/15-TESTING_TOOLING_GUIDE.md)
5. Use [32-TROUBLESHOOTING.md](human-guides/32-TROUBLESHOOTING.md) when stuck

### For AI Agents

1. Load [20-AI_WORKFLOW_OVERVIEW.md](ai-development/20-AI_WORKFLOW_OVERVIEW.md) for workflow context
2. Reference [21-AGENT_CATALOG.md](ai-development/21-AGENT_CATALOG.md) for agent selection
3. Use [23-AGENT_PROMPT_TEMPLATES.md](ai-development/23-AGENT_PROMPT_TEMPLATES.md) for prompts
4. Follow [22-CONTRACT_FIRST_DEVELOPMENT.md](ai-development/22-CONTRACT_FIRST_DEVELOPMENT.md) for API work
5. Validate against [04-QUALITY_STANDARDS.md](core/04-QUALITY_STANDARDS.md)

---

## Technology Stack Summary

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Backend** | FastAPI + SQLAlchemy 2.0 | Async-native, high performance, type safety |
| **Frontend** | Next.js + React | Industry standard, SSR/SSG flexibility |
| **Database** | PostgreSQL | Enterprise-grade, extensible, ACID compliant |
| **Migrations** | Alembic | SQLAlchemy integration, version control |
| **Testing** | pytest + Testcontainers + Playwright | Real databases, cross-browser E2E |
| **Reporting** | Allure | Visual reports, history tracking |
| **CI/CD** | GitHub Actions | Cloud-native, GitHub integration |
| **Security** | Trivy + Bandit | CVE scanning, SAST coverage |

See [02-TECHNOLOGY_STACK.md](core/02-TECHNOLOGY_STACK.md) for detailed rationale and alternatives.

---

## Testing Quick Reference

```bash
# Backend testing with Allure
make allure-unit              # Run unit tests
make allure-integration       # Run integration tests
make allure-all               # Run all backend tests
make allure-serve             # View Allure dashboard at localhost:9999

# E2E testing with Playwright
make e2e                      # Run E2E tests (headless)
make e2e-headed               # Run with browser visible
make e2e-ui                   # Open Playwright UI

# Security scanning
make security                 # Quick vulnerability scan
make security-all             # Full security suite

# Selective testing
make allure-unit FILTER="auth"           # Run tests matching "auth"
make e2e-file FILE=tests/e2e/auth.spec.ts  # Run single E2E file

# Quality checks
make lint                     # Linting
make format                   # Auto-format code
make type-check               # Type checking
make quality                  # All quality checks
```

See [15-TESTING_TOOLING_GUIDE.md](process/15-TESTING_TOOLING_GUIDE.md) for complete reference.

---

## Directory Structure

```
docs/innovation-ways/
├── 00-MASTER_INDEX.md           # This file - navigation hub
│
├── core/                        # Foundation documents
│   ├── 01-PHILOSOPHY_PRINCIPLES.md
│   ├── 02-TECHNOLOGY_STACK.md
│   ├── 03-ARCHITECTURE_PATTERNS.md
│   └── 04-QUALITY_STANDARDS.md
│
├── process/                     # Development process
│   ├── 10-DEVELOPMENT_WORKFLOW.md
│   ├── 11-DATABASE_MANAGEMENT.md
│   ├── 12-TESTING_STRATEGY.md
│   ├── 13-CICD_PIPELINE.md
│   ├── 14-CODE_REVIEW_PROCESS.md
│   └── 15-TESTING_TOOLING_GUIDE.md
│
├── ai-development/              # AI agent guidance
│   ├── 20-AI_WORKFLOW_OVERVIEW.md
│   ├── 21-AGENT_CATALOG.md
│   ├── 22-CONTRACT_FIRST_DEVELOPMENT.md
│   └── 23-AGENT_PROMPT_TEMPLATES.md
│
├── human-guides/                # Human developer guides
│   ├── 30-ONBOARDING_GUIDE.md
│   ├── 31-QUICK_REFERENCE.md
│   ├── 32-TROUBLESHOOTING.md
│   └── 33-DECISION_LOGS.md
│
├── templates/                   # Reusable templates
│   ├── DD-TEMPLATE.md
│   ├── TS-TEMPLATE.md
│   ├── CODE_REVIEW_TEMPLATE.md
│   └── POST_MORTEM_TEMPLATE.md
│
└── tools/                       # Portable tooling
    └── Makefile.template
```

---

## Document Statistics

| Category | Documents | Pages | Status |
|----------|-----------|-------|--------|
| Core Foundation | 4 | ~80 | ✅ Complete |
| Development Process | 6 | ~120 | ✅ Complete |
| AI Development | 4 | ~100 | ✅ Complete |
| Human Guides | 4 | ~60 | ✅ Complete |
| Templates | 4 | ~30 | ✅ Complete |
| Tools | 1 | ~10 | ✅ Complete |
| **Total** | **23** | **~400** | **✅ Complete** |

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.0 | 2025-01-23 | Complete framework - all documents finished |
| 1.1 | 2025-01-23 | Added AI development docs, templates, tooling |
| 1.0 | 2025-01-23 | Initial framework release |

---

## Contributing

This documentation is maintained as code. To propose changes:

1. Create a feature branch
2. Update relevant documents
3. Submit a pull request with clear rationale
4. Obtain review from at least one team member

### Style Guidelines

- Use Markdown for all documents
- Include version and last updated date
- Specify target audience
- Provide examples where helpful
- Link to related documents
- Keep documents focused (one topic per document)

---

## License

This framework is provided as a reference implementation for Innovation Ways projects. Feel free to adapt for your organization's needs.

---

**Framework Complete - Ready for Use**

---

**Document End**
