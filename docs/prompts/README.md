# Implementation Prompts for AI Developers

This directory contains detailed implementation prompts for AI developers who will be implementing the design documents for PodForger.

## Purpose

Each prompt provides:
- Complete context about the task
- Required reading list with specific documents
- Step-by-step implementation order
- TDD workflow examples
- Common pitfalls to avoid
- Success criteria and validation steps

## Prompt Templates

**Directory**: `template/`

### DD-XX-Implementation-Prompt-Template.md
Comprehensive template for creating implementation prompts with:
- Context and task overview
- Required reading list with order
- Phase-by-phase implementation breakdown
- TDD test-first workflow
- Component-specific implementation examples
- Success criteria checklist
- Common pitfalls section
- Time breakdown table

### DD-XX-Code-Review-Prompt-Template.md
Comprehensive template for creating code review prompts with:
- Role and context for reviewer
- Component-by-component review checklists
- Verification commands for each component
- Test coverage requirements
- Code quality standards
- Security and observability checks
- Functional testing scenarios
- Review timeline

**Usage**: Copy template, replace `DD-XX` with actual DD number, fill in all `[placeholders]` with specific details from design document.

## Available Prompts

### DD-01: Project Setup & Database Foundation
**File**: `DD-01-Implementation-Prompt.md`
**Estimated Time**: 24-32 hours
**Complexity**: Medium-Large

**What it covers**:
- Complete project structure setup
- 38 SQLAlchemy models for all database tables
- Alembic migration system
- Comprehensive test suite (80%+ coverage)
- Docker Compose development environment

**Prerequisites**: None (this is the foundation)

**Key Requirements**:
- Strict TDD: Write tests FIRST, then implementation
- 100% adherence to `docs/db_datamodel.md` schema
- All async database operations
- No partial implementations or TODO comments

### DD-02: Authentication & Authorization System
**File**: `DD-02-Implementation-Prompt.md`
**Estimated Time**: 28 hours
**Complexity**: Medium-High

**What it covers**:
- FastAPI-Users integration for user management
- JWT authentication (access + refresh tokens)
- RBAC with 4 roles (system_admin, podcast_owner, podcast_editor, viewer)
- Password security (bcrypt, complexity validation)
- Podcast ownership permissions

**Prerequisites**: DD-01 (database foundation)

**Key Requirements**:
- Strong security: bcrypt hashing, 12+ char passwords, JWT expiration
- TDD with security testing
- No sensitive data in logs

### DD-03: Task Queue & Scheduling System
**File**: `DD-03-Implementation-Prompt.md`
**Estimated Time**: 30 hours
**Complexity**: Medium-High

**What it covers**:
- PostgreSQL-backed task queue (ACID-compliant)
- Async task executor with concurrency control
- APScheduler integration for cron-style scheduling
- Retry logic with exponential backoff
- Task status tracking (pending, running, completed, failed)

**Prerequisites**: DD-01 (database foundation)

**Key Requirements**:
- Reliability: tasks must never be lost
- Concurrency control (max concurrent tasks)
- TDD with integration testing

### DD-04: RSS Feed Retrieval & Content Extraction
**File**: `DD-04-Implementation-Prompt.md`
**Estimated Time**: 30 hours
**Complexity**: Medium

**What it covers**:
- RSS/Atom feed parsing with feedparser
- Full content extraction using Playwright (JavaScript rendering)
- Article deduplication
- Fetch job tracking with metrics
- Scheduled periodic fetching

**Prerequisites**: DD-01 (database), DD-03 (task queue for scheduling)

**Key Requirements**:
- Full article extraction (1500+ words, not just summaries)
- Playwright for JS-rendered sites
- TDD with real feed testing

### DD-05: Article Classification System
**File**: `DD-05-Implementation-Prompt.md`
**Estimated Time**: 38 hours
**Complexity**: Large

**What it covers**:
- LLM-based article classification (relevance + confidence)
- Multi-provider support (Ollama, OpenAI, Anthropic)
- Prompt injection detection (security)
- Langfuse integration (LLM observability)
- Cost tracking (EUR per classification)
- Batch classification job management

**Prerequisites**: DD-01 (database), DD-04 (RSS articles), DD-03 (task queue)

**Key Requirements**:
- Security: prompt injection validation
- Multi-provider LLM support
- Langfuse tracing for all LLM calls
- TDD with mocked and real LLM responses

### DD-06: Episode State & Article Selection
**File**: `DD-06-Implementation-Prompt.md`
**Estimated Time**: 28 hours
**Complexity**: Medium

**What it covers**:
- Episode state machine (11 states with transition validation)
- Article selection with composite scoring (relevance + freshness + diversity)
- Episode-article association tracking
- Automatic state transitions via task queue
- Duration-based article count calculation

**Prerequisites**: DD-01 (database), DD-05 (classified articles), DD-03 (task queue)

**Key Requirements**:
- State machine integrity: validate all transitions
- No invalid state transitions allowed
- Article deduplication across episodes
- TDD with state machine and scoring tests

### DD-13: Observability & Logging System
**File**: `DD-13-Implementation-Prompt.md`
**Code Review**: `DD-13-Code-Review-Prompt.md`
**Estimated Time**: 32 hours (4 phases × 1 week)
**Complexity**: Medium-High

**What it covers**:
- Structured logging (Structlog with JSON/Console renderers)
- Request tracing middleware (correlation IDs)
- Episode context manager (automatic episode_id correlation)
- Episode stage tracking (timing and status)
- Audit service (database audit trail)
- Langfuse integration (LLM observability)
- Log viewing with Dozzle (Docker logs web UI)
- Prometheus metrics (episode performance)
- Email alerting (critical failure notifications)
- Performance profiling infrastructure

**Prerequisites**: DD-01 (database for audit_logs), episode generation pipeline implemented

**Key Requirements**:
- TDD with 80%+ overall coverage
- Episode_id correlation in all generation logs
- Docker log rotation configured (10MB max, 3 files)
- Dozzle accessible at http://localhost:8080
- Langfuse accessible at http://localhost:3000
- No sensitive data in logs
- Email alerts non-blocking

## How to Use These Prompts

### For AI Developers Being Spun Up

1. **Read the prompt file completely** before starting any work
2. **Follow the "Required Reading" section** in order - these documents provide critical context
3. **Follow the implementation phases** exactly as specified
4. **Adhere to TDD requirements** - write tests first, make them pass second
5. **Check success criteria** before considering the task complete

### Example Usage

```bash
# Step 1: Read the implementation prompt
cat docs/prompts/DD-01-Implementation-Prompt.md

# Step 2: Read all required documentation in order
cat README.md
cat CLAUDE.md
cat docs/db_datamodel.md
cat docs/design/DD-01-Project-Setup-Database-Foundation.md

# Step 3: Follow the implementation phases
# Phase 1: Project Structure
# Phase 2: Database Configuration
# Phase 3: Write Tests FIRST (TDD)
# Phase 4: Implement Models
# ... etc
```

## Important Notes

### TDD is Mandatory
All implementations MUST follow Test-Driven Development:
1. Write tests FIRST
2. Run tests (they should FAIL)
3. Implement code to make tests PASS
4. Refactor if needed
5. Verify 80%+ test coverage

### Single Source of Truth
- **Database Schema**: `docs/db_datamodel.md`
- **Project Philosophy**: `CLAUDE.md`
- **Implementation Specs**: `docs/design/DD-*.md` files

### Quality Gates
All implementations must pass:
- Stage 1-2: Automated (linting, tests, coverage, security)
- Stage 3: AI code review
- Stage 4: Human approval (for medium/high risk)

## Creating New Implementation Prompts

When creating prompts for other design documents:

1. **Start with context** - What is being built and why
2. **List required reading** - Specific files and order
3. **Break down implementation** - Phase-by-phase with time estimates
4. **Provide TDD examples** - Show test-first workflow
5. **Include success criteria** - Clear checklist for completion
6. **Add common pitfalls** - What to avoid based on design complexity

## Feedback

If you encounter issues with these prompts or need clarification, refer to:
- The original design documents in `docs/design/`
- The project instructions in `CLAUDE.md`
- The database schema in `docs/db_datamodel.md`
