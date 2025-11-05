# PodForger Project Roadmap

**Purpose**: Master planning document tracking all features, milestones, and implementation progress

**Last Updated**: 2025-11-03
**Status**: Active Implementation Phase
**Current Phase**: Phase 2 - Frontend & Admin UI (In Progress)
**Recent Milestone**: Phase 1 Complete (40/40 tasks) + Frontend Foundation (Modules 1-3)

---

## Project Status Overview

**Overall Progress**:
- **Phase 0**: ✅ Complete (8/8 tasks - 100%)
- **Phase 1**: ✅ Complete (40/40 tasks - 100%)
  - All backend APIs implemented (DD-01 through DD-17)
  - All admin CRUD endpoints complete
- **Phase 2**: ⏳ In Progress (~15/30 tasks - 50%)
  - Frontend foundation complete (DD-F001 through DD-F006)
  - Authentication, Landing Page, Dashboard modules built
- **Total**: ~63/150+ tasks (42% complete)

### Phase Completion

| Phase                                     | Status          | Progress      | Duration  |
|-------------------------------------------|-----------------|---------------|-----------|
| Phase 0: Foundation & Documentation       | ✅ COMPLETE     | 8/8 (100%)    | 2-4 weeks |
| Phase 1: Core Backend Implementation      | ✅ COMPLETE     | 40/40 (100%)  | 6 weeks   |
| Phase 2: Frontend & Admin UI              | ⏳ IN PROGRESS  | ~15/30 (50%)  | 3-4 weeks |
| Phase 3: Distribution & Advanced Features | ⏸️ NOT STARTED  | 0/15 (0%)     | 2-3 weeks |
| Phase 4: Payments & Monetization          | ⏸️ NOT STARTED  | 0/12 (0%)     | 3-4 weeks |
| Phase 5: Polish & Launch                  | ⏸️ NOT STARTED  | 0/10 (0%)     | 2-3 weeks |

---

## All Tasks Status Table

### Phase 0: Foundation & Documentation ✅ COMPLETE (8/8)

| Task ID | Task Name                          | Complexity | Status        |
|---------|------------------------------------|------------|---------------|
| 0.1     | Project Roadmap                    | M          | ✅ COMPLETED |
| 0.2     | Database Schema Completion         | M          | ✅ COMPLETED |
| 0.3     | System Architecture Design         | L          | ✅ COMPLETED |
| 0.4     | Infrastructure & Deployment Design | L          | ✅ COMPLETED |
| 0.5     | Observability Strategy (DD-13)     | M          | ✅ COMPLETED |
| 0.6     | AI Developer Guidelines Update     | S          | ✅ COMPLETED |
| 0.7     | Contributor Guidelines             | S          | ✅ COMPLETED |
| 0.8     | API Design Specification           | L          | ✅ COMPLETED |

### Phase 1: Core Backend Implementation ✅ COMPLETE (40/40)

| Task ID | Task Name                           | Complexity | Status         |
|-----------------------------------------------|------------|----------------|
| **1.1 - Project Setup & Database**            |            |                 |
| 1.1.1   | FastAPI Project Initialization      | S          | ✅ COMPLETED   |
| 1.1.2   | Database Models Implementation      | L          | ✅ COMPLETED   |
| 1.1.3   | Alembic Migration Setup             | M          | ✅ COMPLETED   |
| 1.1.4   | Test Database Setup                 | M          | ✅ COMPLETED   |
| **1.2 - Authentication System**               |            |                 |
| 1.2.1   | FastAPI-Users Integration           | M          | ✅ COMPLETED   |
| 1.2.2   | Role-Based Access Control           | M          | ✅ COMPLETED   |
| 1.2.3   | Password Reset & Email Verification | M          | ✅ COMPLETED   |
| **1.3 - Task Queue System**                   |            |                 |
| 1.3.1   | Database Task Queue Implementation  | L          | ✅ COMPLETED   |
| 1.3.2   | Worker Process Implementation       | M          | ✅ COMPLETED   |
| 1.3.3   | Scheduled Tasks with APScheduler    | M          | ✅ COMPLETED   |
| **1.4 - RSS Retrieval Module**                |            |                |
| 1.4.1   | RSS Feed Fetching                   | M          | ✅ COMPLETED   |
| 1.4.2   | Article Content Extraction          | M          | ✅ COMPLETED   |
| 1.4.3   | RSS Fetch Job Tracking              | S          | ✅ COMPLETED   |
| **1.5 - Classification Module**               |            |                 |
| 1.5.1   | LLM Configuration Selector          | M          | ✅ COMPLETED   |
| 1.5.2   | Article Classification Service      | L          | ✅ COMPLETED   |
| 1.5.3   | Classification Job Management       | M          | ✅ COMPLETED   |
| 1.5.4   | Langfuse Integration                | M          | ✅ COMPLETED   |
| **1.6 - Episode Generation Core**             |            |                 |
| 1.6.1   | Episode State Machine               | M          | ✅ COMPLETED   |
| 1.6.2   | Article Selection for Episodes      | M          | ✅ COMPLETED   |
| 1.6.3   | Topic Selection & Generation        | L          | ✅ COMPLETED   |
| 1.6.4   | Script Generation Service           | L          | ✅ COMPLETED   |
| 1.6.5   | Caster Matching                     | M          | ✅ COMPLETED   |
| **1.7 - TTS Integration (DD-16)**             |            |                 |
| 1.7.1   | Audio API Client (Async Pattern)    | M          | ✅ COMPLETED   |
| 1.7.2   | Segment Audio Generation (Async)    | M          | ✅ COMPLETED   |
| 1.7.3   | TTS Service Infrastructure          | L          | ✅ COMPLETED   |
| 1.7.4   | Documentation & API Design          | M          | ✅ COMPLETED   |
| **1.8 - Admin API Endpoints**                 |            |                 |
| 1.8.1   | RSS Source CRUD                     | S          | ✅ COMPLETED   |
| 1.8.2   | Caster CRUD                         | S          | ✅ COMPLETED   |
| 1.8.3   | LLM Configuration CRUD              | M          | ✅ COMPLETED   |
| 1.8.4   | Podcast Management Endpoints        | M          | ✅ COMPLETED   |
| 1.8.5   | Episode Management Endpoints        | M          | ✅ COMPLETED   |

### Phase 2: Frontend & Admin UI ⏳ IN PROGRESS (~15/30 - 50%)

| Task ID | Task Name                              | Complexity | Status         |
|---------|----------------------------------------|------------|-----------------|
| **2.1 - Next.js Setup**                          |            |                 |
| 2.1.1   | Next.js Project Initialization         | S          | ✅ COMPLETED   |
| 2.1.2   | Tailwind CSS & Component Library Setup | S          | ✅ COMPLETED   |
| 2.1.3   | TanStack Query Setup                   | S          | ✅ COMPLETED   |
| 2.1.4   | Environment Configuration              | S          | ✅ COMPLETED   |
| **2.2 - Authentication UI**                      |            |                 |
| 2.2.1   | Login Page                             | M          | ✅ COMPLETED   |
| 2.2.2   | Registration Page                      | M          | ✅ COMPLETED   |
| 2.2.3   | Password Reset Flow                    | M          | ⏸️ NOT STARTED |
| 2.2.4   | JWT Token Management                   | M          | ✅ COMPLETED   |
| 2.2.5   | Protected Routes                       | S          | ✅ COMPLETED   |
| **2.3 - Admin Interface**                        |            |                 |
| 2.3.1   | Admin Dashboard Layout                 | M          | ✅ COMPLETED   |
| 2.3.2   | RSS Source Management UI               | M          | ✅ COMPLETED   |
| 2.3.3   | Caster Management UI                   | M          | ✅ COMPLETED   |
| 2.3.4   | LLM Configuration UI                   | M          | ⏸️ NOT STARTED |
| 2.3.5   | User Management UI                     | M          | ⏸️ NOT STARTED |
| **2.4 - User Dashboard**                         |            |                 |
| 2.4.1   | User Dashboard Layout                  | M          | ✅ COMPLETED   |
| 2.4.2   | Podcast List View                      | M          | ✅ COMPLETED   |
| 2.4.3   | Create Podcast Wizard                  | L          | ⏸️ NOT STARTED |
| 2.4.4   | Episode List View                      | M          | ✅ COMPLETED   |
| 2.4.5   | Episode Detail View                    | L          | ⏸️ NOT STARTED |
| 2.4.6   | Audio Player Component                 | M          | ⏸️ NOT STARTED |

### Phase 3: Distribution & Advanced Features ⏸️ NOT STARTED (0/15)

| Task ID | Task Name                        | Complexity | Status          |
|---------|----------------------------------|------------|-----------------|
| **3.1 - Topic Research**                   |            |                 |
| 3.1.1   | Web Search Integration (Tavily)  | M          | ⏸️ NOT STARTED |
| 3.1.2   | Content Summarization            | M          | ⏸️ NOT STARTED |
| 3.1.3   | Topic Research Workflow          | M          | ⏸️ NOT STARTED |
| **3.2 - Email Notifications**              | |          |                 |
| 3.2.1   | SMTP Integration                 | S          | ⏸️ NOT STARTED |
| 3.2.2   | Email Templates                  | M          | ⏸️ NOT STARTED |
| 3.2.3   | Episode Completion Notifications | M          | ⏸️ NOT STARTED |
| **3.3 - Social Media Publishing**          | |          |                 |
| 3.3.1   | Twitter/X Integration            | M          | ⏸️ NOT STARTED |
| 3.3.2   | YouTube Integration              | L          | ⏸️ NOT STARTED |
| 3.3.3   | Spotify Integration              | L          | ⏸️ NOT STARTED |
| 3.3.4   | Publishing Preferences UI        | M          | ⏸️ NOT STARTED |

### Phase 4: Payments & Monetization ⏸️ NOT STARTED (0/12)

| Task ID | Task Name                        | Complexity | Status         |
|---------|----------------------------------|------------|----------------|
| **4.1 - Stripe Integration**               |            |                 |
| 4.1.1   | Stripe Setup & Configuration     | M          | ⏸️ NOT STARTED |
| 4.1.2   | Subscription Product Setup       | M          | ⏸️ NOT STARTED |
| 4.1.3   | Subscription Flow Implementation | L          | ⏸️ NOT STARTED |
| 4.1.4   | Billing Portal Integration       | M          | ⏸️ NOT STARTED |
| **4.2 - Usage Tracking & Quotas**          |            |                 |
| 4.2.1   | Usage Tracking Implementation    | M          | ⏸️ NOT STARTED |
| 4.2.2   | Quota Enforcement                | M          | ⏸️ NOT STARTED |
| 4.2.3   | A-la-carte Minute Purchases      | M          | ⏸️ NOT STARTED |
| **4.3 - Billing UI**                       |            |                 |
| 4.3.1   | Subscription Management Page     | M          | ⏸️ NOT STARTED |
| 4.3.2   | Usage Dashboard                  | M          | ⏸️ NOT STARTED |
| 4.3.3   | Purchase Flow UI                 | M          | ⏸️ NOT STARTED |

### Phase 5: Polish & Launch ⏸️ NOT STARTED (0/10)

| Task ID | Task Name | Complexity | Status |
|---------|-----------------------------|------------|--------|
| **5.1 - Testing & Quality**           |            |                |
| 5.1.1   | End-to-End Testing          | L          | ⏸️ NOT STARTED |
| 5.1.2   | Performance Testing         | M          | ⏸️ NOT STARTED |
| 5.1.3   | Security Audit              | M          | ⏸️ NOT STARTED |
| **5.2 - Documentation & Deployment**  |            |                 |
| 5.2.1   | User Documentation          | M          | ⏸️ NOT STARTED |
| 5.2.2   | API Documentation           | M          | ⏸️ NOT STARTED |
| 5.2.3   | Production Deployment Setup | L          | ⏸️ NOT STARTED |
| 5.2.4   | Database Migration & Backup | M          | ⏸️ NOT STARTED |
| **5.3 - Launch Preparation**          |            |                 |
| 5.3.1   | Beta User Onboarding        | M          | ⏸️ NOT STARTED |
| 5.3.2   | Marketing Website           | M          | ⏸️ NOT STARTED |
| 5.3.3   | Launch Checklist & Go-Live  | S          | ⏸️ NOT STARTED |

---

## Project Phases Overview

```
Phase 0: Foundation & Documentation (2-4 weeks) ✅ COMPLETE
Phase 1: Core Backend Implementation (4-6 weeks) ✅ COMPLETE
Phase 2: Frontend & Admin UI (3-4 weeks) ⏳ IN PROGRESS (50%)
Phase 3: Distribution & Advanced Features (2-3 weeks) ⏸️ NOT STARTED
Phase 4: Payments & Monetization (3-4 weeks) ⏸️ NOT STARTED
Phase 5: Polish & Launch (2-3 weeks) ⏸️ NOT STARTED
```

---

## Phase 0: Foundation & Documentation

**Goal**: Establish comprehensive design documentation and architectural decisions before writing production code

**Duration**: 2-4 weeks
**Status**: ✅ COMPLETE
**Completion**: 100% (8/8 tasks)

### Week 1: Core Documentation

#### 📋 Task 0.1: Project Roadmap
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Create comprehensive roadmap with feature phases, task breakdown, and tracking
- **Deliverables**:
  - `docs/project_roadmap.md` (this document)
- **Dependencies**: None
- **Acceptance Criteria**:
  - All phases defined with tasks
  - Complexity estimates assigned
  - Dependencies mapped

#### 📋 Task 0.2: Database Schema Completion
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Update database model documentation with missing tables for auth, task processing, and audit
- **Deliverables**:
  - Updated `docs/db_datamodel.md`
  - New tables: `users`, `user_roles`, `task_queue`, `audit_log`, `api_keys`, `user_podcasts`
- **Dependencies**: None
- **Acceptance Criteria**:
  - All authentication tables documented
  - Task queue schema defined
  - Audit logging schema complete
  - Foreign key relationships validated
  - Indexes planned for performance

### Week 2: Architecture & Infrastructure

#### 📋 Task 0.3: System Architecture Design
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Design complete system architecture with component diagrams, data flows, and integration points
- **Deliverables**:
  - `docs/architecture.md`
  - System component diagram (ASCII art or reference to external tool)
  - Data flow diagrams (RSS → Classification → Episode → Audio)
  - Integration architecture (home server ↔ cloud VPS)
- **Dependencies**: Task 0.2 (database schema)
- **Acceptance Criteria**:
  - Technology stack documented with rationale
  - All components and interactions defined
  - Security architecture included
  - Scalability considerations documented

#### 📋 Task 0.4: Infrastructure & Deployment Design
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Design Docker Compose setup, networking, and deployment strategy for dev/prod environments
- **Deliverables**:
  - `docs/infrastructure.md`
  - Development Docker Compose configuration
  - Production deployment strategy
  - Networking design (home server ↔ cloud)
- **Dependencies**: Task 0.3 (architecture design)
- **Acceptance Criteria**:
  - Dev environment fully specified
  - Production deployment documented
  - Backup/disaster recovery planned
  - Security measures defined (secrets, network isolation)

### Week 3: Observability & Standards

#### 📋 Task 0.5: Observability Strategy
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Design logging, monitoring, and LLM tracking approach with detailed implementation specifications
- **Deliverables**:
  - `docs/observability-guide.md` - Conceptual observability overview
  - `docs/design/DD-13-Observability-Logging-System.md` - Complete technical specification (3320 lines)
  - `docs/design/DD-13-Implementation-Checklist.md` - TDD-driven implementation tasks
  - Logging architecture (Structlog with JSON output, Docker log rotation)
  - Log viewing solution (Dozzle with Loki migration path)
  - LLM tracking strategy (Langfuse integration)
  - Cost monitoring approach (Prometheus metrics)
  - Audit trail design (Database audit_logs table)
  - Email alerting system
  - Performance profiling infrastructure
- **Dependencies**: Task 0.3 (architecture design)
- **Acceptance Criteria**:
  - ✅ Log format and levels defined (JSON for production, console for dev)
  - ✅ Correlation IDs specified (request_id, episode_id)
  - ✅ LLM prompt tracking specified (Langfuse Phase 4)
  - ✅ Error tracking approach documented (structlog + optional Sentry)
  - ✅ Performance metrics identified (Prometheus + custom tables)
  - ✅ Complete function signatures for all components
  - ✅ Test specifications with 80%+ coverage requirements
  - ✅ 4-phase implementation plan (4 weeks total)
  - ✅ Docker log rotation configured (10MB max-size, 3 files, compressed)
  - ✅ Dozzle setup for log viewing documented

#### 📋 Task 0.6: AI Developer Guidelines Update
- **Status**: ✅ COMPLETED
- **Complexity**: S
- **Description**: Update CLAUDE.md with TDD enforcement, quality gates, and documentation standards
- **Deliverables**:
  - Updated `CLAUDE.md`
  - TDD workflow for AI developers
  - Quality gate checklist
  - Documentation update requirements
- **Dependencies**: None
- **Acceptance Criteria**:
  - TDD process clearly defined
  - 80%+ coverage requirement stated
  - Documentation triggers listed
  - Examples provided

#### 📋 Task 0.7: Contributor Guidelines
- **Status**: ✅ COMPLETED
- **Complexity**: S
- **Description**: Create developer onboarding and contribution guidelines
- **Deliverables**:
  - `CONTRIBUTING.md`
  - Development setup instructions
  - Testing workflow
  - PR submission guidelines
- **Dependencies**: Task 0.4 (infrastructure design)
- **Acceptance Criteria**:
  - Clear setup instructions
  - Code style guide defined
  - Git workflow documented

### Week 4: API Design & Planning Finalization

#### 📋 Task 0.8: API Design Specification
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Design REST API endpoints, schemas, and authentication flows
- **Deliverables**:
  - `docs/api-design.md`
  - Endpoint specifications
  - Request/response schemas
  - Authentication flows
- **Dependencies**: Task 0.2 (database schema), Task 0.3 (architecture)
- **Acceptance Criteria**:
  - All endpoints documented
  - Schema examples provided
  - Error responses defined
  - Versioning strategy established

---

## Phase 1: Core Backend Implementation

**Goal**: Build robust backend with authentication, RSS processing, classification, and episode generation

**Duration**: 4-6 weeks
**Status**: ✅ COMPLETE
**Completion**: 100% (40/40 tasks completed)
**Recent Milestone**: ✅ DD-16 Async TTS Job Architecture + All Admin CRUD Endpoints completed

### Milestone 1.1: Project Setup & Database (Week 1)

#### 📋 Task 1.1.1: FastAPI Project Initialization
- **Status**: ✅ COMPLETED
- **Complexity**: S
- **Description**: Initialize FastAPI project structure with best practices
- **Deliverables**:
  - `backend/` directory structure
  - `pyproject.toml` with dependencies
  - `backend/app/main.py` with FastAPI app
  - `backend/app/core/config.py` for settings
- **Dependencies**: Phase 0 completion
- **Tests Required**:
  - Application startup test
  - Health endpoint test
- **Acceptance Criteria**:
  - FastAPI app runs locally
  - `/health` endpoint returns 200
  - Dependencies installed correctly

#### 📋 Task 1.1.2: Database Models Implementation
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Implement all SQLAlchemy models based on db_datamodel.md
- **Deliverables**:
  - `backend/app/models/` with all model files
  - `backend/app/models/base.py` with Base class
  - Models for: users, podcasts, episodes, segments, rss_sources, articles, classifications, topics, casters, etc.
- **Dependencies**: Task 1.1.1
- **Tests Required**:
  - Model instantiation tests
  - Relationship tests
  - Constraint validation tests
- **Acceptance Criteria**:
  - All tables from schema implemented
  - Foreign keys defined correctly
  - Indexes created
  - Type hints complete

#### 📋 Task 1.1.3: Alembic Migration Setup
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Configure Alembic and create initial migration
- **Deliverables**:
  - `backend/alembic.ini`
  - `backend/alembic/` directory
  - Initial migration script
- **Dependencies**: Task 1.1.2
- **Tests Required**:
  - Migration applies cleanly
  - Migration reverses cleanly
  - All tables created with correct schema
- **Acceptance Criteria**:
  - `alembic upgrade head` creates all tables
  - `alembic downgrade base` drops all tables
  - Migration matches db_datamodel.md

#### 📋 Task 1.1.4: Test Database Setup
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Configure pytest with test database and fixtures
- **Deliverables**:
  - `backend/tests/conftest.py` with fixtures
  - `backend/pytest.ini` with configuration
  - `backend/tests/factories/` for test data factories
- **Dependencies**: Task 1.1.3
- **Tests Required**:
  - Test database creation/teardown
  - Fixture tests
- **Acceptance Criteria**:
  - Tests run in isolated database
  - Fixtures create valid test data
  - Coverage reporting works

### Milestone 1.2: Authentication System (Week 2)

#### 📋 Task 1.2.1: FastAPI-Users Integration
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Integrate FastAPI-Users for authentication
- **Deliverables**:
  - `backend/app/auth/` directory
  - User manager, authentication backend
  - JWT strategy configuration
- **Dependencies**: Task 1.1.4
- **Tests Required**:
  - User creation
  - Login flow
  - Token validation
- **Acceptance Criteria**:
  - Users can register
  - Users can login (JWT tokens)
  - Tokens validated correctly

#### 📋 Task 1.2.2: Role-Based Access Control
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Implement RBAC with admin/user roles
- **Deliverables**:
  - `backend/app/auth/permissions.py`
  - Role checking decorators
  - Permission middleware
- **Dependencies**: Task 1.2.1
- **Tests Required**:
  - Permission checks
  - Role assignment
  - Access denial tests
- **Acceptance Criteria**:
  - Admin-only endpoints protected
  - User-owned resource access enforced
  - Permission errors return 403

#### 📋 Task 1.2.3: Password Reset & Email Verification
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Implement password reset and email verification flows
- **Deliverables**:
  - Password reset endpoints
  - Email verification endpoints
  - Email template system
- **Dependencies**: Task 1.2.1
- **Tests Required**:
  - Reset token generation
  - Email sending (mocked)
  - Verification flow
- **Acceptance Criteria**:
  - Reset tokens expire correctly
  - Verification prevents login until complete
  - Emails sent with correct templates

### Milestone 1.3: Task Queue System (Week 2-3)

#### 📋 Task 1.3.1: Database Task Queue Implementation
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Implement PostgreSQL-based task queue
- **Deliverables**:
  - `backend/app/tasks/queue.py` with queue implementation
  - `backend/app/tasks/models.py` for task_queue table
  - Task enqueue/dequeue logic
- **Dependencies**: Task 1.1.4
- **Tests Required**:
  - Task creation
  - Task retrieval
  - Priority ordering
  - Status updates
- **Acceptance Criteria**:
  - Tasks enqueued with priority
  - Tasks retrieved in correct order
  - Failed tasks marked appropriately

#### 📋 Task 1.3.2: Worker Process Implementation
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Create worker process that executes tasks from queue
- **Deliverables**:
  - `backend/worker.py` main worker script
  - Task executor registry
  - Error handling and retry logic
- **Dependencies**: Task 1.3.1
- **Tests Required**:
  - Task execution
  - Retry on failure
  - Timeout handling
- **Acceptance Criteria**:
  - Worker polls queue continuously
  - Failed tasks retry with exponential backoff
  - Max retries respected

#### 📋 Task 1.3.3: Scheduled Tasks with APScheduler
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Add scheduled task support for periodic jobs
- **Deliverables**:
  - `backend/app/tasks/scheduler.py`
  - Cron-style scheduling
  - Integration with task queue
- **Dependencies**: Task 1.3.2
- **Tests Required**:
  - Schedule creation
  - Task triggering at correct time
  - Schedule updates
- **Acceptance Criteria**:
  - Tasks scheduled with cron expressions
  - Scheduled tasks enqueue correctly
  - Schedules persist across restarts

### Milestone 1.4: RSS Retrieval Module (Week 3)

#### 📋 Task 1.4.1: RSS Feed Fetching
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Implement RSS feed parsing and article extraction
- **Deliverables**:
  - `backend/app/rss/fetcher.py`
  - Integration with feedparser library
  - Duplicate detection logic
- **Dependencies**: Task 1.3.2
- **Tests Required**:
  - Feed parsing
  - Duplicate detection
  - Error handling (invalid feeds)
- **Acceptance Criteria**:
  - Feeds parsed correctly
  - Duplicates skipped
  - Articles stored in `rss_articles`

#### 📋 Task 1.4.2: Article Content Extraction
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Extract full article content from URLs using Trafilatura API
- **Deliverables**:
  - `backend/app/rss/extractor.py`
  - Integration with Trafilatura API (home server)
  - Rate limiting per domain
- **Dependencies**: Task 1.4.1
- **Tests Required**:
  - API integration
  - Rate limiting
  - Content storage
- **Acceptance Criteria**:
  - Full content extracted (1500+ words)
  - Rate limits enforced per domain
  - Content stored in `rss_articles.content`

#### 📋 Task 1.4.3: RSS Fetch Job Tracking
- **Status**: ✅ COMPLETED
- **Complexity**: S
- **Description**: Track RSS fetch operations in `rss_fetch_jobs` table
- **Deliverables**:
  - Job creation and status updates
  - Metrics tracking (new/duplicate/error counts)
- **Dependencies**: Task 1.4.2
- **Tests Required**:
  - Job creation
  - Metrics accuracy
  - Error logging
- **Acceptance Criteria**:
  - Each fetch creates job record
  - Metrics accurate
  - Errors captured with details

### Milestone 1.5: Classification Module (Week 3-4)

#### 📋 Task 1.5.1: LLM Configuration Selector
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Select appropriate LLM config based on usage_context
- **Deliverables**:
  - `backend/app/llm/config_selector.py`
  - Priority-based selection
  - Fallback logic
- **Dependencies**: Task 1.1.4
- **Tests Required**:
  - Config selection by context
  - Priority ordering
  - Fallback to default
- **Acceptance Criteria**:
  - Correct config selected for each context
  - Priority respected
  - Default fallback works

#### 📋 Task 1.5.2: Article Classification Service
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Implement LLM-based article relevance classification
- **Deliverables**:
  - `backend/app/classification/classifier.py`
  - Prompt template for classification
  - Integration with Ollama/OpenAI/Anthropic
  - Result parsing and storage
- **Dependencies**: Task 1.5.1, Task 1.4.3
- **Tests Required**:
  - Classification execution
  - Result parsing
  - Error handling
- **Acceptance Criteria**:
  - Articles classified with confidence score
  - Results stored in `rss_article_classifications`
  - Reasoning captured

#### 📋 Task 1.5.3: Classification Job Management
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Batch classification job tracking and execution
- **Deliverables**:
  - `backend/app/classification/job_manager.py`
  - Batch processing logic
  - Job status tracking
- **Dependencies**: Task 1.5.2
- **Tests Required**:
  - Batch job creation
  - Progress tracking
  - Error handling
- **Acceptance Criteria**:
  - Jobs track progress (articles_processed, articles_failed)
  - Failed articles retried
  - Job completion updates status

#### 📋 Task 1.5.4: Langfuse Integration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Integrate Langfuse for LLM prompt/completion tracking
- **Deliverables**:
  - `backend/app/llm/observability.py`
  - Langfuse SDK integration
  - Automatic prompt logging
- **Dependencies**: Task 1.5.2
- **Tests Required**:
  - Trace creation
  - Cost tracking
  - Prompt logging
- **Acceptance Criteria**:
  - All LLM calls logged to Langfuse
  - Costs tracked accurately
  - Prompts viewable in UI

### Milestone 1.6: Episode Generation Core (Week 4-5)

#### 📋 Task 1.6.1: Episode State Machine
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Implement episode status workflow
- **Deliverables**:
  - `backend/app/episodes/state_machine.py`
  - Status transition logic
  - Validation of allowed transitions
- **Dependencies**: Task 1.1.4
- **Tests Required**:
  - Valid transitions
  - Invalid transition rejection
  - Status updates
- **Acceptance Criteria**:
  - All valid transitions allowed
  - Invalid transitions raise errors
  - Status updates persisted

#### 📋 Task 1.6.2: Article Selection for Episodes
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Select relevant articles for episode based on duration and relevance
- **Deliverables**:
  - `backend/app/episodes/article_selector.py`
  - Relevance + freshness scoring
  - Duration calculation
- **Dependencies**: Task 1.5.3, Task 1.6.1
- **Tests Required**:
  - Article selection
  - Duration calculation
  - Scoring logic
- **Acceptance Criteria**:
  - Articles selected by relevance + date
  - Fits target news segment duration
  - No duplicate articles

#### 📋 Task 1.6.3: Topic Selection & Generation
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: Select/generate topics for episode
- **Deliverables**:
  - `backend/app/topics/selector.py`
  - Manual topic priority logic
  - LLM topic generation
  - Similarity checking
- **Dependencies**: Task 1.5.1, Task 1.6.1
- **Tests Required**:
  - Manual topic selection
  - LLM topic generation
  - Similarity detection
- **Acceptance Criteria**:
  - Manual topics prioritized correctly (scheduled → unscheduled)
  - Generated topics avoid similarity with last X episodes
  - Topics stored with source reference

#### 📋 Task 1.6.4: Script Generation Service
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Generate podcast scripts for all segment types
- **Deliverables**:
  - `backend/app/scripts/generator.py`
  - Prompts for each segment type (intro, news, topic, transition, outro)
  - Caster assignment logic
  - Script storage
- **Dependencies**: Task 1.6.2, Task 1.6.3
- **Tests Required**:
  - Script generation for each segment type
  - Caster assignment
  - Script storage
- **Acceptance Criteria**:
  - All segment types generate correctly
  - Casters identified in script ("Speaker 0:", "Speaker 1:")
  - Scripts stored in `episode_segments`

#### 📋 Task 1.6.5: Caster Matching
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Match casters to topics based on expertise
- **Deliverables**:
  - `backend/app/casters/matcher.py`
  - Expertise matching algorithm
  - Guest selection logic
- **Dependencies**: Task 1.6.3
- **Tests Required**:
  - Expertise matching
  - Guest selection
  - Host assignment
- **Acceptance Criteria**:
  - Guests matched by expertise_areas
  - Up to 4 casters per topic
  - Host always included

### Milestone 1.7: TTS Integration (Week 5-6) - DD-16 ASYNC ARCHITECTURE

#### 📋 Task 1.7.1: Audio API Client (DD-16 Async Pattern)
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Client for TTS service with async job submission and polling
- **Deliverables**:
  - ✅ `backend/app/services/vibevoice_client.py` updated with async methods
  - ✅ `submit_tts_job()` - Non-blocking job submission
  - ✅ `poll_tts_job()` - Job status polling
  - ✅ `wait_for_tts_job_completion()` - Polling loop with progress callbacks
  - ✅ `retry_tts_job()` - Retry failed jobs
- **Dependencies**: DD-16 implementation
- **Implementation**: DD-16 Async TTS Job Architecture (~200 lines)
- **Acceptance Criteria**:
  - ✅ Jobs submitted in <1s (non-blocking)
  - ✅ Status polling without blocking
  - ✅ Error handling and retry logic
  - ✅ Progress callbacks supported

#### 📋 Task 1.7.2: Segment Audio Generation (DD-16 Async Pattern)
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Generate audio for segments using async job pattern
- **Deliverables**:
  - ✅ `backend/app/services/audio_generation_service.py::generate_segment_audio_async()`
  - ✅ Non-blocking job submission via TTS client
  - ✅ Polling loop for job completion
  - ✅ Audio file retrieval from shared storage
  - ✅ Automatic retry on failures
  - ✅ Legacy method marked as DEPRECATED
- **Dependencies**: Task 1.7.1, DD-16 implementation
- **Implementation**: DD-16 (~130 lines async method)
- **Acceptance Criteria**:
  - ✅ Segments submitted as async jobs
  - ✅ Backend polls without blocking
  - ✅ Audio files retrieved from shared storage
  - ✅ Retries handled automatically

#### 📋 Task 1.7.3: TTS Service Infrastructure (DD-16)
- **Status**: ✅ COMPLETED
- **Complexity**: L
- **Description**: TTS service with API and worker components
- **Deliverables**:
  - ✅ `tts_service/api/tts_jobs.py` - Job management API (431 lines)
  - ✅ `tts_service/worker/tts_job_processor.py` - Job processor (295 lines)
  - ✅ `tts_service/worker/tts_job_worker.py` - Worker entry point (158 lines)
  - ✅ `tts_service/docker-compose.yml` - Two-service configuration
  - ✅ Database migration: `016_add_tts_jobs_table.py`
  - ✅ ORM model: `backend/app/models/tts_job.py` (202 lines)
- **Dependencies**: DD-16 specification
- **Implementation**: DD-16 complete architecture
- **Acceptance Criteria**:
  - ✅ API accepts job submissions (POST /api/v1/tts/jobs)
  - ✅ Worker polls and processes jobs
  - ✅ Shared storage for audio files
  - ✅ Row-level locking prevents race conditions
  - ✅ Retry logic with configurable max retries

#### 📋 Task 1.7.4: Documentation & API Design (DD-16)
- **Status**: ✅ COMPLETED
- **Complexity**: M
- **Description**: Complete documentation of async TTS architecture
- **Deliverables**:
  - ✅ `docs/DD-16-IMPLEMENTATION-SUMMARY.md` - Implementation summary (450 lines)
  - ✅ `docs/api-design.md` - TTS Job Management section (240 lines)
  - ✅ `docs/db_datamodel.md` - tts_jobs table documentation
  - ✅ `docs/architecture.md` - Updated TTS service architecture
  - ✅ `docs/project_roadmap.md` - Task status updates
- **Dependencies**: DD-16 implementation
- **Acceptance Criteria**:
  - ✅ All endpoints documented
  - ✅ Async workflow explained
  - ✅ Database schema documented
  - ✅ Deployment steps provided
  - ✅ Testing recommendations included

### Milestone 1.8: Admin API Endpoints (Week 6)

#### 📋 Task 1.8.1: RSS Source CRUD
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Create admin endpoints for RSS source management
- **Deliverables**:
  - `backend/app/api/admin/rss_sources.py`
  - CRUD endpoints
  - Admin permission checks
- **Dependencies**: Task 1.2.2
- **Tests Required**:
  - Create/read/update/delete
  - Permission checks
  - Validation
- **Acceptance Criteria**:
  - Admin can manage RSS sources
  - Non-admin denied access (403)
  - Validation prevents invalid data

#### 📋 Task 1.8.2: Caster CRUD
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Create admin endpoints for caster management
- **Deliverables**:
  - `backend/app/api/admin/casters.py`
  - CRUD endpoints
  - Voice file management
- **Dependencies**: Task 1.2.2
- **Tests Required**:
  - CRUD operations
  - Voice file upload
  - Permission checks
- **Acceptance Criteria**:
  - Admin can manage casters
  - Voice files stored correctly
  - Validation enforced

#### 📋 Task 1.8.3: LLM Configuration CRUD
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create admin endpoints for LLM configuration management
- **Deliverables**:
  - `backend/app/api/admin/llm_configs.py`
  - CRUD endpoints
  - Usage context validation
- **Dependencies**: Task 1.2.2
- **Tests Required**:
  - CRUD operations
  - Context validation
  - Priority enforcement
- **Acceptance Criteria**:
  - Admin can manage LLM configs
  - Only one default per context enforced
  - API keys stored securely

#### 📋 Task 1.8.4: Podcast Management Endpoints
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create user endpoints for podcast management
- **Deliverables**:
  - `backend/app/api/podcasts.py`
  - CRUD for user's podcasts
  - Ownership checks
- **Dependencies**: Task 1.2.2
- **Tests Required**:
  - CRUD operations
  - Ownership enforcement
  - Validation
- **Acceptance Criteria**:
  - Users can create/manage their podcasts
  - Users cannot access others' podcasts
  - Validation prevents invalid configs

#### 📋 Task 1.8.5: Episode Management Endpoints
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create endpoints for episode viewing and management
- **Deliverables**:
  - `backend/app/api/episodes.py`
  - List episodes
  - Episode detail (with segments, sources)
  - Trigger episode generation
- **Dependencies**: Task 1.8.4, Task 1.6.4
- **Tests Required**:
  - Episode listing
  - Detail retrieval
  - Generation triggering
- **Acceptance Criteria**:
  - Users can view their episodes
  - Episode details include all segments and sources
  - Generation can be triggered manually

---

## Phase 2: Frontend & Admin UI

**Goal**: Build user-facing web interface and admin panel

**Duration**: 3-4 weeks
**Status**: ⏳ IN PROGRESS
**Completion**: 50% (~15/30 tasks completed)
**Recent Milestones**:
- ✅ DD-F001: Next.js Setup & Authentication (Milestone 2.1-2.2)
- ✅ DD-F002: Landing Page & Layout System
- ✅ DD-F003: Admin Dashboard Foundation (Milestone 2.3 partial)
- ✅ DD-F004: RSS Source Management UI
- ✅ DD-F005: Caster Management UI
- ✅ DD-F006: User Dashboard & Episode List (Milestone 2.4 partial)

### Milestone 2.1: Next.js Setup (Week 1)

#### 📋 Task 2.1.1: Next.js Project Initialization
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Initialize Next.js 15 project with TypeScript
- **Deliverables**:
  - `frontend/` directory
  - Next.js 15 (App Router)
  - TypeScript configuration
  - ESLint + Prettier
- **Dependencies**: Phase 1 completion
- **Tests Required**:
  - Build verification
  - Basic routing
- **Acceptance Criteria**:
  - Dev server runs
  - Build completes successfully
  - TypeScript strict mode enabled

#### 📋 Task 2.1.2: Tailwind CSS & Component Library Setup
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Configure Tailwind CSS and shadcn/ui components
- **Deliverables**:
  - Tailwind configuration
  - shadcn/ui installed
  - Theme configuration
- **Dependencies**: Task 2.1.1
- **Tests Required**:
  - Component rendering
  - Theme switching
- **Acceptance Criteria**:
  - Tailwind classes work
  - shadcn components available
  - Light/dark theme support

#### 📋 Task 2.1.3: TanStack Query Setup
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Configure TanStack Query for API state management
- **Deliverables**:
  - Query client configuration
  - API client setup
  - Query hooks structure
- **Dependencies**: Task 2.1.1
- **Tests Required**:
  - Query execution
  - Cache invalidation
- **Acceptance Criteria**:
  - Queries work correctly
  - Caching functional
  - Mutations update cache

#### 📋 Task 2.1.4: Environment Configuration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Setup environment variables and configuration
- **Deliverables**:
  - `.env.local` template
  - Environment validation
  - Build-time vs runtime config
- **Dependencies**: Task 2.1.1
- **Tests Required**:
  - Config loading
  - Validation errors
- **Acceptance Criteria**:
  - API URL configurable
  - Secrets not committed
  - Validation on startup

### Milestone 2.2: Authentication UI (Week 1-2)

#### 📋 Task 2.2.1: Login Page
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create login page with form validation
- **Deliverables**:
  - `frontend/app/login/page.tsx`
  - Login form component
  - Error handling
- **Dependencies**: Task 2.1.3
- **Tests Required**:
  - Form submission
  - Error display
  - Success redirect
- **Acceptance Criteria**:
  - Users can login
  - Errors displayed clearly
  - Redirects to dashboard on success

#### 📋 Task 2.2.2: Registration Page
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create registration page
- **Deliverables**:
  - `frontend/app/register/page.tsx`
  - Registration form
  - Email verification flow
- **Dependencies**: Task 2.1.3
- **Tests Required**:
  - Registration flow
  - Validation
  - Email verification
- **Acceptance Criteria**:
  - Users can register
  - Email verification required
  - Password requirements enforced

#### 📋 Task 2.2.3: Password Reset Flow
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create password reset pages
- **Deliverables**:
  - Request reset page
  - Reset confirmation page
  - Email template
- **Dependencies**: Task 2.2.1
- **Tests Required**:
  - Reset request
  - Token validation
  - Password update
- **Acceptance Criteria**:
  - Users can request reset
  - Tokens expire correctly
  - Password updated successfully

#### 📋 Task 2.2.4: JWT Token Management
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Implement JWT storage and refresh logic
- **Deliverables**:
  - Token storage (httpOnly cookies)
  - Automatic refresh
  - Logout functionality
- **Dependencies**: Task 2.2.1
- **Tests Required**:
  - Token storage
  - Auto-refresh
  - Logout
- **Acceptance Criteria**:
  - Tokens stored securely
  - Refresh before expiry
  - Logout clears tokens

#### 📋 Task 2.2.5: Protected Routes
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Implement route protection middleware
- **Deliverables**:
  - Auth middleware
  - Protected route wrapper
  - Redirect logic
- **Dependencies**: Task 2.2.4
- **Tests Required**:
  - Protected route access
  - Redirect to login
  - Authorized access
- **Acceptance Criteria**:
  - Unauthenticated users redirected
  - Authenticated users access routes
  - Admin routes check role

### Milestone 2.3: Admin Interface (Week 2-3)

#### 📋 Task 2.3.1: Admin Dashboard Layout
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create admin dashboard layout with navigation
- **Deliverables**:
  - `frontend/app/admin/layout.tsx`
  - Sidebar navigation
  - Admin header
- **Dependencies**: Task 2.2.5
- **Tests Required**:
  - Layout rendering
  - Navigation
- **Acceptance Criteria**:
  - Admin sidebar with all sections
  - Responsive layout
  - Role check on access

#### 📋 Task 2.3.2: RSS Source Management UI
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create UI for managing RSS sources
- **Deliverables**:
  - List view with table
  - Create/edit form
  - Delete confirmation
- **Dependencies**: Task 2.3.1, Task 1.8.1 (API)
- **Tests Required**:
  - CRUD operations
  - Form validation
  - Error handling
- **Acceptance Criteria**:
  - Admin can view all sources
  - Forms validate correctly
  - Deletion requires confirmation

#### 📋 Task 2.3.3: Caster Management UI
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create UI for managing casters
- **Deliverables**:
  - Caster list with cards
  - Create/edit form with voice upload
  - Preview functionality
- **Dependencies**: Task 2.3.1, Task 1.8.2 (API)
- **Tests Required**:
  - CRUD operations
  - File upload
  - Preview
- **Acceptance Criteria**:
  - Admin can manage casters
  - Voice files upload correctly
  - Preview plays voice sample

#### 📋 Task 2.3.4: LLM Configuration UI
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create UI for managing LLM configurations
- **Deliverables**:
  - Config list view
  - Create/edit form
  - Test configuration button
- **Dependencies**: Task 2.3.1, Task 1.8.3 (API)
- **Tests Required**:
  - CRUD operations
  - Form validation
  - Test functionality
- **Acceptance Criteria**:
  - Admin can manage LLM configs
  - API keys masked in UI
  - Test button validates config

#### 📋 Task 2.3.5: User Management UI
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create UI for managing users
- **Deliverables**:
  - User list with filters
  - Role assignment
  - Status management (activate/deactivate)
- **Dependencies**: Task 2.3.1
- **Tests Required**:
  - User listing
  - Role changes
  - Status updates
- **Acceptance Criteria**:
  - Admin can view all users
  - Roles can be changed
  - Users can be activated/deactivated

### Milestone 2.4: User Dashboard (Week 3-4)

#### 📋 Task 2.4.1: User Dashboard Layout
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create user dashboard layout
- **Deliverables**:
  - `frontend/app/dashboard/layout.tsx`
  - Main navigation
  - User menu
- **Dependencies**: Task 2.2.5
- **Tests Required**:
  - Layout rendering
  - Navigation
- **Acceptance Criteria**:
  - Clean, modern layout
  - Responsive design
  - User menu with logout

#### 📋 Task 2.4.2: Podcast List View
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create podcast list with cards
- **Deliverables**:
  - Podcast grid/list
  - Create podcast button
  - Podcast cards with metadata
- **Dependencies**: Task 2.4.1, Task 1.8.4 (API)
- **Tests Required**:
  - Podcast listing
  - Card rendering
  - Create redirect
- **Acceptance Criteria**:
  - User sees their podcasts
  - Cards show key info
  - Empty state for no podcasts

#### 📋 Task 2.4.3: Create Podcast Wizard
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Multi-step podcast creation wizard
- **Deliverables**:
  - Step 1: Basic info (name, description)
  - Step 2: Configuration (duration, segments)
  - Step 3: RSS sources selection
  - Step 4: Caster selection (host, eligible guests)
  - Step 5: Review and create
- **Dependencies**: Task 2.4.2
- **Tests Required**:
  - Each step validation
  - Navigation between steps
  - Final submission
- **Acceptance Criteria**:
  - Wizard guides user through setup
  - Each step validates before proceeding
  - Podcast created successfully

#### 📋 Task 2.4.4: Episode List View
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create episode list for a podcast
- **Deliverables**:
  - `frontend/app/dashboard/podcasts/[id]/episodes/page.tsx`
  - Episode table/cards
  - Status indicators
  - Generate episode button
- **Dependencies**: Task 2.4.2, Task 1.8.5 (API)
- **Tests Required**:
  - Episode listing
  - Status display
  - Generation trigger
- **Acceptance Criteria**:
  - Episodes listed chronologically
  - Status shows progress
  - Manual generation works

#### 📋 Task 2.4.5: Episode Detail View
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Detailed episode view with segments, sources, and playback
- **Deliverables**:
  - Episode header with metadata
  - Audio player component
  - Segment list with individual playback
  - Sources section with links
  - Full script view
- **Dependencies**: Task 2.4.4
- **Tests Required**:
  - Detail rendering
  - Audio playback
  - Segment playback
- **Acceptance Criteria**:
  - Episode details displayed fully
  - Audio player works
  - Segments playable individually
  - Sources listed with descriptions

#### 📋 Task 2.4.6: Audio Player Component
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Custom audio player with controls
- **Deliverables**:
  - Play/pause controls
  - Progress bar with seeking
  - Volume control
  - Playback speed
- **Dependencies**: None
- **Tests Required**:
  - Playback controls
  - Seeking
  - Speed adjustment
- **Acceptance Criteria**:
  - Player controls work smoothly
  - Progress updates correctly
  - Mobile-friendly

---

## Phase 3: Distribution & Advanced Features

**Goal**: Implement topic research, notifications, and publishing integrations

**Duration**: 2-3 weeks
**Status**: ⏸️ NOT STARTED
**Completion**: 0%

### Milestone 3.1: Topic Research (Week 1)

#### 📋 Task 3.1.1: Web Search Integration (Tavily)
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Integrate web search API for topic research
- **Deliverables**:
  - `backend/app/search/client.py`
  - Tavily API integration
  - Search result parsing
- **Dependencies**: None
- **Tests Required**:
  - Search execution
  - Result parsing
  - Error handling
- **Acceptance Criteria**:
  - Searches return relevant results
  - Results parsed correctly
  - Costs tracked

#### 📋 Task 3.1.2: Content Summarization
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Summarize search results using LLM
- **Deliverables**:
  - `backend/app/search/summarizer.py`
  - Summarization prompts
  - Source tracking
- **Dependencies**: Task 3.1.1
- **Tests Required**:
  - Summarization
  - Source attribution
  - Cost tracking
- **Acceptance Criteria**:
  - Summaries concise and accurate
  - URLs tracked
  - 1-sentence descriptions generated

#### 📋 Task 3.1.3: Topic Research Workflow
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Complete topic research workflow (search → summarize → script)
- **Deliverables**:
  - Integration with episode generation
  - Source storage
- **Dependencies**: Task 3.1.2, Task 1.6.4
- **Tests Required**:
  - End-to-end workflow
  - Source tracking
- **Acceptance Criteria**:
  - Topics researched automatically
  - Sources stored for display
  - Scripts use researched content

### Milestone 3.2: Email Notifications (Week 1-2)

#### 📋 Task 3.2.1: SMTP Integration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Configure SMTP for email sending
- **Deliverables**:
  - `backend/app/notifications/email.py`
  - SMTP configuration
  - Email queue
- **Dependencies**: None
- **Tests Required**:
  - Email sending (mocked)
  - Configuration validation
- **Acceptance Criteria**:
  - Emails sent via SMTP
  - Queue prevents blocking
  - Errors logged

#### 📋 Task 3.2.2: Email Templates
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create email templates for notifications
- **Deliverables**:
  - Episode completion template
  - Welcome email template
  - Password reset template
- **Dependencies**: Task 3.2.1
- **Tests Required**:
  - Template rendering
  - Variable substitution
- **Acceptance Criteria**:
  - Templates render correctly
  - Variables substituted
  - HTML + plain text versions

#### 📋 Task 3.2.3: Episode Completion Notifications
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Send email when episode completes
- **Deliverables**:
  - Integration with episode generation
  - User preference for notifications
  - Unsubscribe functionality
- **Dependencies**: Task 3.2.2, Task 1.6.4
- **Tests Required**:
  - Notification sending
  - Preference check
  - Unsubscribe
- **Acceptance Criteria**:
  - Emails sent on completion
  - Users can disable notifications
  - Unsubscribe link works

### Milestone 3.3: Social Media Publishing (Week 2-3)

#### 📋 Task 3.3.1: Twitter/X Integration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Post episode announcements to Twitter/X
- **Deliverables**:
  - `backend/app/publishing/twitter.py`
  - OAuth integration
  - Tweet composition
- **Dependencies**: None
- **Tests Required**:
  - OAuth flow
  - Tweet posting
  - Error handling
- **Acceptance Criteria**:
  - Users can connect Twitter account
  - Episodes posted automatically
  - Errors don't block episode

#### 📋 Task 3.3.2: YouTube Integration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Upload episodes to YouTube
- **Deliverables**:
  - `backend/app/publishing/youtube.py`
  - OAuth integration
  - Video upload with audio + thumbnail
- **Dependencies**: None
- **Tests Required**:
  - OAuth flow
  - Upload
  - Metadata setting
- **Acceptance Criteria**:
  - Episodes uploaded as videos
  - Metadata set correctly
  - Thumbnails generated

#### 📋 Task 3.3.3: Spotify Integration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Publish episodes to Spotify
- **Deliverables**:
  - `backend/app/publishing/spotify.py`
  - API integration
  - RSS feed generation for Spotify
- **Dependencies**: None
- **Tests Required**:
  - API integration
  - Episode publishing
  - RSS feed
- **Acceptance Criteria**:
  - Episodes published to Spotify
  - RSS feed complies with Spotify requirements
  - Errors handled

#### 📋 Task 3.3.4: Publishing Preferences UI
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: UI for managing publishing settings
- **Deliverables**:
  - `frontend/app/dashboard/podcasts/[id]/publishing/page.tsx`
  - OAuth connection flows
  - Preference toggles
- **Dependencies**: Tasks 3.3.1-3.3.3
- **Tests Required**:
  - OAuth connections
  - Preference updates
- **Acceptance Criteria**:
  - Users can connect accounts
  - Preferences saved correctly
  - Test publishing works

---

## Phase 4: Payments & Monetization

**Goal**: Implement Stripe subscriptions and usage tracking

**Duration**: 3-4 weeks
**Status**: ⏸️ NOT STARTED
**Completion**: 0%

### Milestone 4.1: Stripe Integration (Week 1-2)

#### 📋 Task 4.1.1: Stripe Setup & Configuration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Setup Stripe account and integration
- **Deliverables**:
  - `backend/app/payments/stripe_client.py`
  - Stripe SDK integration
  - Webhook endpoint
- **Dependencies**: None
- **Tests Required**:
  - Client initialization
  - Webhook verification
- **Acceptance Criteria**:
  - Stripe connected
  - Webhooks verified
  - Test mode works

#### 📋 Task 4.1.2: Subscription Product Setup
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create subscription tiers in Stripe
- **Deliverables**:
  - Subscription products
  - Pricing tiers (Basic, Pro, Enterprise)
  - Minute quotas per tier
- **Dependencies**: Task 4.1.1
- **Tests Required**:
  - Product creation
  - Pricing validation
- **Acceptance Criteria**:
  - 3+ tiers created
  - Minute quotas defined
  - Prices set correctly

#### 📋 Task 4.1.3: Subscription Flow Implementation
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Implement subscription purchase flow
- **Deliverables**:
  - `backend/app/payments/subscriptions.py`
  - Checkout session creation
  - Webhook handling (subscription created/cancelled/updated)
  - User subscription tracking
- **Dependencies**: Task 4.1.2
- **Tests Required**:
  - Checkout creation
  - Webhook processing
  - Status updates
- **Acceptance Criteria**:
  - Users can subscribe
  - Webhooks update database
  - Status tracked in `user_subscriptions` table

#### 📋 Task 4.1.4: Billing Portal Integration
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Integrate Stripe Customer Portal
- **Deliverables**:
  - Portal session creation
  - Redirect handling
  - Invoice access
- **Dependencies**: Task 4.1.3
- **Tests Required**:
  - Portal creation
  - Redirect flow
- **Acceptance Criteria**:
  - Users can access portal
  - Subscriptions manageable
  - Invoices viewable

### Milestone 4.2: Usage Tracking & Quotas (Week 2-3)

#### 📋 Task 4.2.1: Usage Tracking Implementation
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Track podcast generation minutes
- **Deliverables**:
  - `backend/app/usage/tracker.py`
  - Minute calculation from episodes
  - Usage recording in database
- **Dependencies**: Task 1.7.3 (audio generation)
- **Tests Required**:
  - Minute calculation
  - Usage recording
  - Aggregation queries
- **Acceptance Criteria**:
  - Minutes tracked per episode
  - Usage aggregated per user
  - Historical data retained

#### 📋 Task 4.2.2: Quota Enforcement
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Enforce minute quotas based on subscription
- **Deliverables**:
  - `backend/app/usage/quota_checker.py`
  - Quota check before episode generation
  - Grace period handling
- **Dependencies**: Task 4.2.1, Task 4.1.3
- **Tests Required**:
  - Quota checks
  - Enforcement
  - Grace period
- **Acceptance Criteria**:
  - Generation blocked when quota exceeded
  - Grace period allowed for renewals
  - Clear error messages

#### 📋 Task 4.2.3: A-la-carte Minute Purchases
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Allow users to buy additional minutes
- **Deliverables**:
  - Stripe one-time payment products
  - Purchase flow
  - Minute credit addition
- **Dependencies**: Task 4.1.1
- **Tests Required**:
  - Purchase flow
  - Credit addition
  - Quota updates
- **Acceptance Criteria**:
  - Users can buy minute packs
  - Credits added immediately
  - Quota updated correctly

### Milestone 4.3: Billing UI (Week 3-4)

#### 📋 Task 4.3.1: Subscription Management Page
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: UI for viewing and managing subscription
- **Deliverables**:
  - `frontend/app/dashboard/billing/page.tsx`
  - Current plan display
  - Upgrade/downgrade buttons
  - Portal redirect
- **Dependencies**: Task 4.1.4
- **Tests Required**:
  - Plan display
  - Portal redirect
- **Acceptance Criteria**:
  - Current plan shown
  - Upgrade options clear
  - Portal accessible

#### 📋 Task 4.3.2: Usage Dashboard
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Display usage and quota information
- **Deliverables**:
  - Usage chart (monthly breakdown)
  - Quota progress bar
  - History table
- **Dependencies**: Task 4.2.1
- **Tests Required**:
  - Data fetching
  - Chart rendering
  - History display
- **Acceptance Criteria**:
  - Usage visualized clearly
  - Quota remaining shown
  - History accessible

#### 📋 Task 4.3.3: Purchase Flow UI
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: UI for purchasing subscriptions and minute packs
- **Deliverables**:
  - Pricing page
  - Checkout integration
  - Success/cancel pages
- **Dependencies**: Task 4.1.3, Task 4.2.3
- **Tests Required**:
  - Pricing display
  - Checkout flow
  - Redirect handling
- **Acceptance Criteria**:
  - Pricing shown clearly
  - Checkout seamless
  - Success confirmation displayed

---

## Phase 5: Polish & Launch

**Goal**: Final testing, documentation, and launch preparation

**Duration**: 2-3 weeks
**Status**: ⏸️ NOT STARTED
**Completion**: 0%

### Milestone 5.1: Testing & Quality (Week 1)

#### 📋 Task 5.1.1: End-to-End Testing
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Comprehensive e2e tests for critical flows
- **Deliverables**:
  - Registration → podcast creation → episode generation flow
  - Payment → subscription → quota enforcement flow
  - Admin → configuration → system validation flow
- **Dependencies**: All previous phases
- **Tests Required**:
  - Happy path tests
  - Error path tests
  - Edge cases
- **Acceptance Criteria**:
  - All critical flows tested
  - 80%+ e2e coverage
  - No critical bugs

#### 📋 Task 5.1.2: Performance Testing
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Load testing and performance optimization
- **Deliverables**:
  - Load test scripts
  - Performance benchmarks
  - Optimization recommendations
- **Dependencies**: All previous phases
- **Tests Required**:
  - API endpoint load tests
  - Database query optimization
  - TTS throughput tests
- **Acceptance Criteria**:
  - API responds <500ms p95
  - Database queries optimized
  - TTS handles concurrent requests

#### 📋 Task 5.1.3: Security Audit
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Security review and vulnerability assessment
- **Deliverables**:
  - Security checklist review
  - Vulnerability scan results
  - Remediation plan
- **Dependencies**: All previous phases
- **Tests Required**:
  - Penetration testing
  - SQL injection tests
  - XSS prevention
  - CSRF protection
- **Acceptance Criteria**:
  - No critical vulnerabilities
  - Auth properly secured
  - Input validation complete

### Milestone 5.2: Documentation & Deployment (Week 2)

#### 📋 Task 5.2.1: User Documentation
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create end-user documentation
- **Deliverables**:
  - User guide
  - FAQ
  - Video tutorials (optional)
- **Dependencies**: Phase 2 completion
- **Tests Required**:
  - Documentation accuracy
  - Link validation
- **Acceptance Criteria**:
  - All features documented
  - Screenshots included
  - FAQs comprehensive

#### 📋 Task 5.2.2: API Documentation
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Complete API documentation with examples
- **Deliverables**:
  - OpenAPI/Swagger docs
  - Postman collection
  - Integration guide
- **Dependencies**: Phase 1 completion
- **Tests Required**:
  - Schema validation
  - Example accuracy
- **Acceptance Criteria**:
  - All endpoints documented
  - Examples work correctly
  - Authentication explained

#### 📋 Task 5.2.3: Production Deployment Setup
- **Status**: ⏸️ NOT STARTED
- **Complexity**: L
- **Description**: Setup production infrastructure
- **Deliverables**:
  - Production Docker Compose
  - CI/CD pipeline
  - Monitoring setup
- **Dependencies**: All previous phases
- **Tests Required**:
  - Deployment verification
  - Rollback testing
  - Monitoring validation
- **Acceptance Criteria**:
  - Production environment operational
  - CI/CD pipeline functional
  - Monitoring alerts working

#### 📋 Task 5.2.4: Database Migration & Backup
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Production database setup and backup strategy
- **Deliverables**:
  - Production database migration
  - Backup automation
  - Restore procedures
- **Dependencies**: Task 5.2.3
- **Tests Required**:
  - Migration execution
  - Backup verification
  - Restore testing
- **Acceptance Criteria**:
  - Database migrated successfully
  - Backups automated
  - Restore tested

### Milestone 5.3: Launch Preparation (Week 3)

#### 📋 Task 5.3.1: Beta User Onboarding
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Onboard beta users and collect feedback
- **Deliverables**:
  - Beta signup form
  - Onboarding email sequence
  - Feedback collection system
- **Dependencies**: Task 5.2.3
- **Tests Required**:
  - Signup flow
  - Email delivery
  - Feedback submission
- **Acceptance Criteria**:
  - 10+ beta users onboarded
  - Feedback collected
  - Critical issues resolved

#### 📋 Task 5.3.2: Marketing Website
- **Status**: ⏸️ NOT STARTED
- **Complexity**: M
- **Description**: Create landing page and marketing site
- **Deliverables**:
  - Landing page
  - Pricing page
  - Features page
  - About page
- **Dependencies**: None
- **Tests Required**:
  - Page rendering
  - Form submissions
  - Mobile responsiveness
- **Acceptance Criteria**:
  - Professional landing page
  - Clear value proposition
  - Signup CTA prominent

#### 📋 Task 5.3.3: Launch Checklist & Go-Live
- **Status**: ⏸️ NOT STARTED
- **Complexity**: S
- **Description**: Final launch checklist and go-live
- **Deliverables**:
  - Pre-launch checklist
  - Monitoring verification
  - Support setup
- **Dependencies**: All previous tasks
- **Tests Required**:
  - Production smoke tests
  - Payment flow verification
  - Email delivery check
- **Acceptance Criteria**:
  - All checklist items complete
  - Production verified
  - Support ready

---

## Feature Priority Matrix

### P0 - Critical (Must Have for Launch)
- ✅ Database schema
- ⏸️ Authentication & authorization
- ⏸️ RSS retrieval & classification
- ⏸️ Episode generation core
- ⏸️ TTS integration
- ⏸️ Basic web UI (podcast/episode management)
- ⏸️ Admin interface (RSS/caster/LLM config)

### P1 - High Priority (Launch +1 month)
- ⏸️ Topic research (web search)
- ⏸️ Email notifications
- ⏸️ Manual topics
- ⏸️ Payments & subscriptions
- ⏸️ Usage quotas

### P2 - Medium Priority (Launch +2-3 months)
- ⏸️ Social media publishing (Twitter/YouTube/Spotify)
- ⏸️ Advanced analytics
- ⏸️ Multi-language support
- ⏸️ Mobile app

### P3 - Nice to Have (Future)
- ⏸️ Podcast RSS feed generation
- ⏸️ Automated social media promotion
- ⏸️ Collaborative podcast editing
- ⏸️ Voice customization beyond cloning
- ⏸️ Live podcast generation

---

## Risk Assessment

### High Risk Items
| Risk | Impact | Mitigation |
|------|--------|------------|
| TTS service downtime | Episode generation blocked | Implement queue retry, cloud TTS fallback |
| LLM API costs exceed budget | Unsustainable costs | Monitor costs via Langfuse, implement quota limits |
| Database performance degradation | Slow API responses | Index optimization, query profiling, caching |
| Audio quality issues | Poor user experience | Quality testing framework, user feedback loops |

### Medium Risk Items
| Risk | Impact | Mitigation |
|------|--------|------------|
| RSS source blocking/rate limiting | Missing articles | Respect robots.txt, implement backoff strategies |
| Payment processing failures | Lost revenue | Stripe webhook handling, retry logic |
| Scaling beyond single server | Infrastructure complexity | Design for horizontal scaling from start |

### Low Risk Items
| Risk | Impact | Mitigation |
|------|--------|------------|
| Social media API changes | Publishing breaks | Abstract API integrations, version pinning |
| Frontend build issues | Development delays | Strict dependency versioning |

---

## Success Metrics

### Phase 0 (Documentation)
- [ ] All 8 documentation tasks completed
- [ ] Database schema validated by external review
- [ ] Architecture diagrams clear and comprehensive

### Phase 1 (Backend)
- [ ] 80%+ test coverage across all modules
- [ ] All API endpoints functional
- [ ] Episode generation end-to-end working
- [ ] TTS integration stable

### Phase 2 (Frontend)
- [ ] Admin can configure entire system via UI
- [ ] Users can create podcasts and view episodes
- [ ] Audio playback works across devices
- [ ] Responsive design validated

### Phase 3 (Distribution)
- [ ] Email notifications functional
- [ ] At least 1 social platform integration working
- [ ] Topic research generates quality content

### Phase 4 (Payments)
- [ ] Stripe integration complete
- [ ] Subscriptions purchasable
- [ ] Usage tracking accurate
- [ ] Quota enforcement working

### Phase 5 (Launch)
- [ ] 10+ beta users onboarded
- [ ] Zero critical bugs in production
- [ ] Documentation complete
- [ ] Marketing website live

---

## Decision Log

### 2025-10-25: Tech Stack Decisions
- **Framework**: FastAPI chosen for backend
  - Rationale: Modern, async, excellent docs, auto-generated OpenAPI
- **Frontend**: Next.js 15 (App Router) + React 19
  - Rationale: Modern, server components, excellent developer experience
- **Task Processing**: Database-based queue
  - Rationale: No additional infrastructure, simple to debug, PostgreSQL already required
- **Admin UI**: SQLAdmin
  - Rationale: Auto-generated, minimal configuration, FastAPI integration
- **Auth**: FastAPI-Users
  - Rationale: Complete solution, well-maintained, supports multiple backends
- **LLM Observability**: Langfuse (self-hosted)
  - Rationale: Open source, self-hosted, comprehensive prompt tracking

### 2025-10-25: Infrastructure Decisions
- **Deployment**: Hybrid (home server + cloud VPS)
  - Rationale: Cost optimization, leverage existing hardware
- **TTS**: Home server (RTX 5090)
  - Rationale: Hardware already available, quality proven in POC
- **LLM**: Home server Ollama + cloud APIs
  - Rationale: Cost savings for development, flexibility for production

### 2025-10-25: Development Approach
- **TDD Mandatory**: 80%+ coverage required
  - Rationale: AI-driven development needs quality gates
- **Documentation First**: Complete docs before code
  - Rationale: Clearer planning, better AI agent guidance
- **Monolith First**: Single application, not microservices
  - Rationale: Easier to manage solo, can extract services later if needed

### 2025-10-30: DD-16 Async TTS Job Architecture
- **Async Job Pattern**: Non-blocking TTS generation
  - Rationale: 30-90s blocking HTTP connections are inefficient
  - Implementation: Database-backed job queue with polling
  - Benefits: Resource efficiency, error recovery, scalability foundation
- **Two-Service Architecture**: TTS API + TTS Job Worker
  - Rationale: Separation of concerns, independent scaling
  - Database: `tts_jobs` table for job management
  - Storage: Shared `/output` volume between containers
- **Migration Path**: Gradual transition from synchronous to async
  - Rationale: Preserve legacy methods during transition
  - Timeline: Legacy methods deprecated, removal after validation

---

## Notes & Considerations

### Development Constraints
- Solo developer with limited time (nights/weekends)
- Heavy reliance on AI for implementation
- TDD critical for maintaining quality with AI coding
- Documentation must stay current with changes

### Cost Optimization
- Maximize use of home server (zero marginal cost)
- Monitor LLM API costs closely (Langfuse tracking)
- Start with free tiers where possible
- Scale cloud resources only as user count demands

### Future Considerations
- Multi-language TTS (when available)
- Podcast RSS feed for podcast apps
- Mobile apps (React Native)
- Collaborative podcasts (multiple users)
- White-label options for enterprises

---

**Status Legend**:
- ✅ **COMPLETED**: Task finished and validated
- ⏳ **IN PROGRESS**: Currently being worked on
- ⏸️ **NOT STARTED**: Planned but not yet begun
- ⚠️ **BLOCKED**: Cannot proceed due to dependency
- ❌ **CANCELLED**: Decided not to implement

**Complexity Legend**:
- **S (Small)**: 1-3 days
- **M (Medium)**: 4-7 days
- **L (Large)**: 1-2 weeks
