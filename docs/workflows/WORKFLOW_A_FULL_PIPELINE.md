# Workflow A: Full Pipeline - Detailed Specification

**Version:** 1.0
**Last Updated:** 2025-11-14
**Parent Document:** [AI_DEVELOPMENT_STRATEGY.md](../AI_DEVELOPMENT_STRATEGY.md)

---

## Overview

**Workflow A (Full Pipeline)** is the comprehensive, validation-heavy workflow used for complex features, API changes, database schema modifications, and multi-component work. It implements a 9-phase process with multiple validation gates, contract enforcement, and automated quality checks.

### When to Use Workflow A

Use this workflow when the task involves:

- ✅ **Database schema changes** (new tables, columns, foreign keys, constraints)
- ✅ **New API endpoints** or modifications to existing endpoints
- ✅ **Multi-component changes** (Backend + Frontend coordination required)
- ✅ **Security-sensitive code** (authentication, authorization, payment processing)
- ✅ **New third-party integrations** (LLM providers, TTS engines, payment gateways)
- ✅ **Complex business logic** (episode generation pipeline, topic discovery algorithms)
- ✅ **Breaking changes** (API versioning, data migration paths)

### Workflow A Metrics

| Metric | Target/Range |
|--------|--------------|
| **Total Phases** | 9 (Phase 0 through Phase 8) |
| **Agent Calls** | 7-10 (depends on failures and auto-fixes) |
| **Estimated Duration** | 2-4 hours (wall-clock time, includes parallel execution) |
| **Human Checkpoints** | 1-3 (Phase 0 always, Phase 1 if high risk, Phase 8 always) |
| **Test Coverage Required** | 80%+ overall, 90%+ for business logic |
| **Contract Compliance** | 100% (enforced via automated validation) |
| **Security Scan** | Must pass (no high/critical vulnerabilities) |

---

## Phase 0: Task Analysis & Risk Assessment

**Purpose:** Analyze the incoming task, assess complexity and risk, determine appropriate workflow, and create execution plan.

**Agent:** Task Analyzer
**Model:** Haiku (cost-effective for analysis tasks)
**Duration:** 2-5 minutes
**Human Checkpoint:** ✅ Required (approve plan and workflow selection)

### Inputs

- GitHub issue URL or task description
- Feature request documentation
- Bug report with reproduction steps
- User story or acceptance criteria

### Agent Responsibilities

1. **Task Classification**
   - Categorize: New feature, bug fix, refactoring, enhancement
   - Identify affected components: Backend, Frontend, Database, External APIs
   - Determine scope: Single component, multi-component, full-stack

2. **Risk Assessment**
   - **Risk Level Calculation:**
     - **Low Risk:** Isolated change, no API/DB modifications, well-understood domain
     - **Medium Risk:** API changes, multi-component coordination, moderate complexity
     - **High Risk:** DB schema changes, security-sensitive, new integrations, breaking changes

   - **Risk Factors Checklist:**
     ```
     [ ] Database schema modifications
     [ ] Public API changes (new endpoints or breaking changes)
     [ ] Authentication/authorization logic
     [ ] Payment processing or financial transactions
     [ ] External API integrations (LLM, TTS, payment gateways)
     [ ] Data migration required
     [ ] Performance-critical code paths
     [ ] Multi-component coordination (Backend + Frontend)
     [ ] Security-sensitive operations
     [ ] Breaking changes requiring versioning
     ```

   - **Risk Score:** Count checked items
     - 0-2 checked: **Low Risk** (consider Workflow B)
     - 3-5 checked: **Medium Risk** (Workflow A recommended)
     - 6+ checked: **High Risk** (Workflow A required, extra validation)

3. **Workflow Selection**
   - **Workflow A Triggers:**
     - Any database schema changes
     - New or modified API endpoints
     - Multi-component changes (Backend + Frontend)
     - Risk score ≥ 3

   - **Workflow B Alternative:**
     - If risk score ≤ 2 AND no schema/API changes, suggest Workflow B
     - Human can override to Workflow A for extra safety

4. **Execution Plan Creation**
   - List phases that will be executed
   - Identify which components need implementation (Backend, Frontend, both)
   - Determine human checkpoints based on risk level
   - Estimate time and cost

### Outputs

**Risk Assessment Report** (committed to `docs/risk-assessments/RISK-XXX-feature-name.md`):

```markdown
# Risk Assessment: Episode Multi-Segment API

**Date:** 2025-11-14
**Assessed By:** Task Analyzer Agent
**Task ID:** #123
**Task Type:** New Feature

## Task Summary

Implement multi-segment episode structure allowing episodes to have intro,
news, topic discussions, transitions, and outro segments. Requires new database
table, API endpoints, and frontend UI for segment management.

## Component Analysis

**Affected Components:**
- ✅ Backend API (new endpoints: GET/POST /episodes/{id}/segments)
- ✅ Frontend UI (segment editor component)
- ✅ Database (new episode_segments table)
- ⚠️ External APIs (none affected)

## Risk Assessment

### Risk Factors

- ✅ **Database schema modifications** (new episode_segments table with 8 columns)
- ✅ **Public API changes** (4 new endpoints)
- ❌ **Authentication/authorization logic** (uses existing middleware)
- ❌ **Payment processing** (not applicable)
- ❌ **External API integrations** (none)
- ✅ **Data migration required** (existing episodes need default segments)
- ❌ **Performance-critical code paths** (standard CRUD operations)
- ✅ **Multi-component coordination** (Backend + Frontend)
- ❌ **Security-sensitive operations** (standard authorization)
- ❌ **Breaking changes** (backwards compatible, new resource)

**Risk Score:** 4/10 → **MEDIUM RISK**

### Risk Level: MEDIUM

**Justification:**
- New database table requires careful migration
- Multi-component coordination (contract drift risk)
- Moderate complexity with multiple segment types
- No security concerns beyond standard auth
- No breaking changes to existing APIs

## Workflow Selection

**Recommended Workflow:** Workflow A (Full Pipeline)

**Rationale:**
- Database schema changes require full validation pipeline
- Multi-component work needs contract enforcement
- Medium risk justifies comprehensive quality gates

**Alternative:** N/A (Workflow B not suitable for DB changes)

## Execution Plan

### Phases to Execute

1. **Phase 0:** Task Analysis (COMPLETE - this document)
2. **Phase 1:** Design & Contract Definition
   - Design Document creation
   - OpenAPI contract for segment endpoints
   - Alembic migration draft
   - Update db_datamodel.md
3. **Phase 2:** Contract Validation & Code Generation
   - Generate TypeScript types
   - Generate Pydantic models
   - Validate migration vs docs
4. **Phase 3:** Implementation (Parallel)
   - Backend: Segment CRUD endpoints, service layer
   - Frontend: Segment editor component, API integration
5. **Phase 4:** Code Review
6. **Phase 5:** Test Impact Analysis
7. **Phase 6:** Integration Validation
8. **Phase 7:** E2E Testing & Auto-Fix
9. **Phase 8:** Human Approval & Merge

### Human Checkpoints

- ✅ **Phase 0:** Approve this risk assessment and execution plan (REQUIRED)
- ⚠️ **Phase 1:** Approve design and contracts (MEDIUM RISK - RECOMMENDED)
- ✅ **Phase 8:** Final approval before merge (REQUIRED)

### Estimates

- **Agent Calls:** 8-9 (2 in Phase 1, 2 in Phase 3 parallel, 5 others)
- **Duration:** 2.5-3.5 hours
- **Estimated Cost:** $8-15 (using Sonnet for implementation, Haiku for analysis)

## Implementation Notes

**Database Considerations:**
- Migration must handle existing episodes (add default intro/outro segments?)
- Consider segment ordering (order column with constraints)
- Foreign key cascades (delete episode → delete segments)

**API Design Considerations:**
- RESTful nested resource: /episodes/{id}/segments
- Bulk operations needed? (create multiple segments at once)
- Segment validation (max length, allowed types)

**Frontend Considerations:**
- Drag-and-drop segment reordering
- Preview segment audio before publishing
- Validation feedback for segment scripts

## Approval

**Status:** PENDING HUMAN APPROVAL

**Approver:** [Human Developer]
**Approved:** [ ] Yes  [ ] No (if no, provide feedback below)
**Date:** __________

**Feedback/Modifications:**
_[Human adds any concerns or requested changes here]_

---

**Next Step:** Upon approval, proceed to Phase 1 (Design & Contract Definition)
```

### Human Checkpoint

**Approval Required:** Human reviews risk assessment and execution plan

**Questions to Answer:**
1. Does the risk assessment seem accurate?
2. Is Workflow A appropriate for this task?
3. Are the estimated checkpoints (Phase 0, 1, 8) sufficient?
4. Any concerns about the approach?

**Possible Outcomes:**
- ✅ **Approve:** Proceed to Phase 1
- ⚠️ **Approve with modifications:** Adjust plan, then proceed
- ❌ **Reject/escalate to Workflow B:** If agent over-estimated complexity
- 🛑 **Block:** Task needs more clarification before proceeding

### Success Criteria

- [ ] Risk level determined (Low/Medium/High)
- [ ] Workflow A selection justified
- [ ] All affected components identified
- [ ] Execution plan created with phase breakdown
- [ ] Human checkpoints identified
- [ ] Time and cost estimated
- [ ] Risk assessment document committed
- [ ] Human approval received

---

## Phase 1: Design & Contract Definition

**Purpose:** Create comprehensive design documentation, define API contracts, draft database migrations, and establish test strategy BEFORE any implementation begins.

**Agent:** Design Architect
**Model:** Sonnet (requires high-quality design thinking)
**Duration:** 15-30 minutes
**Human Checkpoint:** ✅ Required for High Risk tasks, ⚠️ Recommended for Medium Risk

### Inputs

- Approved risk assessment from Phase 0
- GitHub issue/feature request details
- Existing codebase context (db_datamodel.md, architecture.md, api-design.md)
- User stories or acceptance criteria

### Agent Responsibilities

1. **Design Document Creation**

   Create comprehensive design document following the template at `docs/design/template/Design_Document_template.md`.

   **Required Sections:**
   - **Overview:** Feature description, motivation, goals
   - **Architecture:** Component diagram, data flow, integration points
   - **Database Design:** New tables/columns, relationships, constraints
   - **API Design:** Endpoints, request/response schemas, error handling
   - **Security Considerations:** Authentication, authorization, input validation
   - **Performance Considerations:** Query optimization, caching, bottlenecks
   - **Test Strategy:** Unit, integration, E2E test approach (NOT test code yet)
   - **Implementation Plan:** Phased rollout, feature flags, rollback strategy

   **Output Location:** `docs/design/DD-XXX-feature-name.md`

2. **OpenAPI Contract Creation**

   Define machine-readable API contracts for all new/modified endpoints.

   **Contract Structure:**
   ```yaml
   openapi: 3.1.0
   info:
     title: PodForger API - Episodes Module
     version: "1.2.0"
     description: Episode management with multi-segment support

   servers:
     - url: http://localhost:8000/api
       description: Local development
     - url: https://api.podforger.com/api
       description: Production

   paths:
     /episodes/{episode_id}/segments:
       get:
         summary: List all segments for an episode
         operationId: listEpisodeSegments
         tags: [Episodes]
         parameters:
           - name: episode_id
             in: path
             required: true
             schema:
               type: integer
         responses:
           '200':
             description: List of segments
             content:
               application/json:
                 schema:
                   type: array
                   items:
                     $ref: '#/components/schemas/EpisodeSegment'
           '404':
             $ref: '#/components/responses/NotFound'

       post:
         summary: Create a new segment
         operationId: createEpisodeSegment
         tags: [Episodes]
         parameters:
           - name: episode_id
             in: path
             required: true
             schema:
               type: integer
         requestBody:
           required: true
           content:
             application/json:
               schema:
                 $ref: '#/components/schemas/CreateSegmentRequest'
         responses:
           '201':
             description: Segment created
             content:
               application/json:
                 schema:
                   $ref: '#/components/schemas/EpisodeSegment'
           '400':
             $ref: '#/components/responses/BadRequest'
           '404':
             $ref: '#/components/responses/NotFound'

   components:
     schemas:
       EpisodeSegment:
         type: object
         required:
           - id
           - episode_id
           - segment_type
           - order
         properties:
           id:
             type: integer
             example: 1
           episode_id:
             type: integer
             example: 42
           segment_type:
             type: string
             enum: [intro, news, main_transition, topic, quick_transition, outro]
             example: "topic"
           order:
             type: integer
             minimum: 0
             example: 2
           script:
             type: string
             nullable: true
             example: "Today we'll discuss the latest AI developments..."
           audio_file_path:
             type: string
             nullable: true
             example: "/audio/episodes/42/segment_2.mp3"
           duration_seconds:
             type: number
             format: float
             nullable: true
             example: 125.5
           created_at:
             type: string
             format: date-time
             example: "2025-11-14T10:30:00Z"

       CreateSegmentRequest:
         type: object
         required:
           - segment_type
           - order
         properties:
           segment_type:
             type: string
             enum: [intro, news, main_transition, topic, quick_transition, outro]
           order:
             type: integer
             minimum: 0
           script:
             type: string
             maxLength: 10000

     responses:
       NotFound:
         description: Resource not found
         content:
           application/json:
             schema:
               type: object
               properties:
                 detail:
                   type: string
                   example: "Episode 42 not found"

       BadRequest:
         description: Invalid request
         content:
           application/json:
             schema:
               type: object
               properties:
                 detail:
                   type: string
                   example: "Invalid segment_type"
   ```

   **Output Location:** `api-contracts/v1/episodes.openapi.yaml`

   **Key Requirements:**
   - All field names in snake_case (matches Python/PostgreSQL conventions)
   - Complete request/response schemas with examples
   - Error responses defined (400, 404, 500, etc.)
   - Validation constraints (maxLength, minimum, enum, etc.)
   - Nullable fields explicitly marked

3. **Database Migration Draft**

   Create Alembic migration draft for schema changes.

   **Migration Template:**
   ```python
   """Add episode_segments table for multi-segment episodes

   Revision ID: 0016_add_episode_segments
   Revises: 0015_add_topics
   Create Date: 2025-11-14 10:30:00.000000
   """
   from alembic import op
   import sqlalchemy as sa
   from sqlalchemy.dialects import postgresql

   # revision identifiers
   revision = '0016_add_episode_segments'
   down_revision = '0015_add_topics'
   branch_labels = None
   depends_on = None

   def upgrade():
       # Create episode_segments table
       op.create_table(
           'episode_segments',
           sa.Column('id', sa.Integer(), nullable=False),
           sa.Column('episode_id', sa.Integer(), nullable=False),
           sa.Column('segment_type', sa.String(50), nullable=False),
           sa.Column('order', sa.Integer(), nullable=False),
           sa.Column('script', sa.Text(), nullable=True),
           sa.Column('audio_file_path', sa.String(500), nullable=True),
           sa.Column('duration_seconds', sa.Float(), nullable=True),
           sa.Column('created_at', sa.DateTime(timezone=True),
                     server_default=sa.text('now()'), nullable=False),
           sa.Column('updated_at', sa.DateTime(timezone=True),
                     server_default=sa.text('now()'),
                     onupdate=sa.text('now()'), nullable=False),
           sa.PrimaryKeyConstraint('id'),
           sa.ForeignKeyConstraint(['episode_id'], ['episodes.id'],
                                   ondelete='CASCADE'),
           sa.CheckConstraint(
               "segment_type IN ('intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro')",
               name='valid_segment_type'
           ),
           sa.UniqueConstraint('episode_id', 'order',
                               name='unique_episode_segment_order')
       )

       # Create indexes
       op.create_index(
           'ix_episode_segments_episode_id',
           'episode_segments',
           ['episode_id']
       )
       op.create_index(
           'ix_episode_segments_type',
           'episode_segments',
           ['segment_type']
       )

   def downgrade():
       op.drop_index('ix_episode_segments_type')
       op.drop_index('ix_episode_segments_episode_id')
       op.drop_table('episode_segments')
   ```

   **Output Location:** `database/migrations/versions/draft_0016_add_episode_segments.py`

   **Migration Checklist:**
   - [ ] All columns have appropriate types and constraints
   - [ ] Foreign keys defined with ON DELETE behavior
   - [ ] Indexes created for foreign keys and frequently queried columns
   - [ ] Check constraints for enums and validation
   - [ ] Unique constraints where appropriate
   - [ ] `upgrade()` and `downgrade()` both implemented
   - [ ] Migration tested locally (verify in Phase 3)

4. **Update Database Documentation**

   **CRITICAL:** Update `docs/db_datamodel.md` BEFORE implementation begins.

   **Updates Required:**
   - Update table count in header (e.g., "17 tables" → "18 tables")
   - Add new table section with complete documentation
   - Update relationship diagrams if visual representations exist
   - Document all constraints, indexes, and foreign keys

   **Table Documentation Template:**
   ```markdown
   ### episode_segments

   **Purpose:** Stores individual segments that comprise an episode (intro, news, topics, transitions, outro).

   **Relationships:**
   - **episode_id** → episodes.id (CASCADE DELETE)

   **Key Constraints:**
   - segment_type must be one of: intro, news, main_transition, topic, quick_transition, outro
   - (episode_id, order) unique constraint (no duplicate segment orders per episode)

   | Column | Type | Nullable | Default | Description |
   |--------|------|----------|---------|-------------|
   | id | INTEGER | NO | auto | Primary key |
   | episode_id | INTEGER | NO | - | Foreign key to episodes table |
   | segment_type | VARCHAR(50) | NO | - | Type of segment (enum constraint) |
   | order | INTEGER | NO | - | Segment position in episode (0-indexed) |
   | script | TEXT | YES | NULL | Generated script content for segment |
   | audio_file_path | VARCHAR(500) | YES | NULL | Path to generated audio file |
   | duration_seconds | FLOAT | YES | NULL | Audio duration in seconds |
   | created_at | TIMESTAMP | NO | now() | Record creation timestamp |
   | updated_at | TIMESTAMP | NO | now() | Last update timestamp |

   **Indexes:**
   - PRIMARY KEY (id)
   - INDEX (episode_id) - Foreign key lookup
   - INDEX (segment_type) - Filter by segment type
   - UNIQUE (episode_id, order) - Enforce segment ordering

   **Example:**
   ```sql
   SELECT * FROM episode_segments
   WHERE episode_id = 42
   ORDER BY order ASC;
   ```
   ```

   **Output:** Modified `docs/db_datamodel.md`

5. **Test Strategy Document**

   Define test approach (NOT test code yet - that comes in Phase 3).

   **Test Strategy Template:**
   ```markdown
   ## Test Strategy: Episode Segments

   ### Unit Tests

   **Backend (90%+ coverage target):**
   - `test_segment_service.py`
     - Create segment with valid data
     - Create segment with invalid segment_type (should raise ValidationError)
     - Create segment with duplicate order (should raise IntegrityError)
     - Update segment script
     - Delete segment (verify cascade doesn't delete episode)
     - List segments ordered by order field

   - `test_segment_api.py`
     - GET /episodes/{id}/segments returns 200 with segment array
     - GET /episodes/99999/segments returns 404 (episode not found)
     - POST /episodes/{id}/segments with valid data returns 201
     - POST with invalid segment_type returns 400
     - POST with missing required fields returns 422

   **Frontend (80%+ coverage target):**
   - `SegmentEditor.test.tsx`
     - Renders segment list correctly
     - Drag-and-drop reorders segments
     - Add button creates new segment
     - Delete button removes segment with confirmation
     - Save button calls API with correct data

   ### Integration Tests

   - `test_episode_segment_integration.py`
     - Create episode with segments in single transaction
     - Deleting episode cascades to delete segments
     - Updating segment order maintains uniqueness constraint
     - Concurrent segment creation doesn't violate ordering

   ### Contract Tests

   - `test_segment_contract.py`
     - API responses match OpenAPI schema (use schemathesis)
     - TypeScript types match Pydantic models
     - Database schema matches db_datamodel.md

   ### E2E Tests

   - `episode-segments.spec.ts` (Playwright)
     - User creates episode, adds 3 segments (intro, topic, outro)
     - User reorders segments via drag-and-drop
     - User previews segment audio
     - User publishes episode with segments

   ### Critical Test Scenarios

   1. **Segment ordering:** Cannot have two segments with same order
   2. **Cascade delete:** Deleting episode removes all segments
   3. **Invalid segment type:** API rejects unknown segment types
   4. **Long scripts:** Scripts >10,000 chars rejected
   5. **Concurrent updates:** Race condition doesn't corrupt order

   ### Coverage Targets

   - Overall: 80%+ (enforced by Phase 6)
   - Business logic: 90%+
   - API endpoints: 100%
   - Critical paths: 100% (segment creation, ordering, deletion)
   ```

   **Output:** Section in Design Document (`docs/design/DD-XXX-feature-name.md`)

### Outputs

**Files Created/Modified:**

1. **Design Document** (`docs/design/DD-016-episode-segments.md`)
   - Complete feature specification
   - Architecture diagrams
   - Security and performance considerations
   - Test strategy

2. **OpenAPI Contract** (`api-contracts/v1/episodes.openapi.yaml`)
   - Machine-readable API specification
   - Request/response schemas
   - Error definitions
   - Validation rules

3. **Migration Draft** (`database/migrations/versions/draft_0016_add_episode_segments.py`)
   - Database schema changes
   - Upgrade and downgrade paths
   - Constraints and indexes

4. **Updated Documentation** (`docs/db_datamodel.md`)
   - New table documentation
   - Updated table count
   - Relationship diagrams

**Git Commit:**
```bash
git add docs/design/DD-016-episode-segments.md
git add api-contracts/v1/episodes.openapi.yaml
git add database/migrations/versions/draft_0016_add_episode_segments.py
git add docs/db_datamodel.md

git commit -m "Phase 1: Design Episode Segments API + Contracts

Design:
- docs/design/DD-016-episode-segments.md (1200 lines)
- Complete architecture, security, performance analysis
- Test strategy defined (unit, integration, E2E)

Contracts:
- api-contracts/v1/episodes.openapi.yaml (updated)
- 4 new endpoints: GET/POST/PUT/DELETE /episodes/{id}/segments
- Complete request/response schemas with validation

Database:
- draft_0016_add_episode_segments.py migration
- New episode_segments table with 9 columns
- Foreign key cascade, check constraints, indexes

Documentation:
- docs/db_datamodel.md updated (17 → 18 tables)
- Complete table documentation with examples

Ready for Phase 2: Contract validation and type generation
"
```

### Human Checkpoint (Medium/High Risk)

**Approval Required:** For Medium or High risk tasks, human reviews design before proceeding.

**Review Checklist:**
- [ ] Design approach is sound and aligns with architecture
- [ ] API contract field names are consistent (snake_case)
- [ ] Database schema has appropriate constraints and indexes
- [ ] Security considerations addressed
- [ ] Performance concerns identified and mitigated
- [ ] Test strategy covers critical scenarios
- [ ] Migration has both upgrade and downgrade paths

**Possible Outcomes:**
- ✅ **Approve:** Proceed to Phase 2
- ⚠️ **Approve with minor changes:** Agent makes adjustments, then proceeds
- 🔄 **Request redesign:** Agent returns to Phase 1 with feedback
- 🛑 **Block:** Design fundamentally flawed, needs human intervention

### Success Criteria

- [ ] Design document created following template
- [ ] OpenAPI contract created with complete schemas
- [ ] Database migration drafted with upgrade/downgrade
- [ ] db_datamodel.md updated BEFORE implementation
- [ ] Test strategy defined (no test code yet)
- [ ] All files committed to git
- [ ] Human approval received (if Medium/High risk)

---

## Phase 2: Contract Validation & Code Generation

**Purpose:** Validate OpenAPI contracts, auto-generate TypeScript and Pydantic types, verify database documentation consistency, and create test scaffolding.

**Agent:** Contract Validator
**Model:** Haiku (mostly runs automated scripts, minimal reasoning needed)
**Duration:** 5-10 minutes
**Human Checkpoint:** ❌ Not required (automated validation, auto-fails if issues found)

### Inputs

- OpenAPI contracts from Phase 1 (`api-contracts/v1/*.yaml`)
- Database migration draft from Phase 1 (`database/migrations/versions/draft_*.py`)
- Updated `docs/db_datamodel.md` from Phase 1

### Agent Responsibilities

1. **Validate OpenAPI Schemas**

   Run automated validation to ensure contracts are syntactically correct.

   ```bash
   # Validate all OpenAPI contracts
   npx @apidevtools/swagger-cli validate api-contracts/v1/*.yaml
   ```

   **Checks:**
   - ✓ Valid OpenAPI 3.1.0 syntax
   - ✓ All $ref references resolve correctly
   - ✓ No duplicate operationIds
   - ✓ All schemas have required properties defined
   - ✓ Examples match schema definitions

   **Failure Handling:**
   - ❌ If validation fails: Log errors, return to Phase 1 with specific issues

2. **Generate TypeScript Types**

   Auto-generate frontend types from OpenAPI contracts.

   ```bash
   # Generate TypeScript types
   npx openapi-typescript api-contracts/v1/*.yaml \
     --output frontend/src/types/api.generated.ts \
     --additional-properties
   ```

   **Generated Output Example:**
   ```typescript
   // frontend/src/types/api.generated.ts
   // AUTO-GENERATED from api-contracts/v1/episodes.openapi.yaml
   // DO NOT EDIT MANUALLY - Changes will be overwritten

   export interface EpisodeSegment {
     id: number;
     episode_id: number;
     segment_type: 'intro' | 'news' | 'main_transition' | 'topic' | 'quick_transition' | 'outro';
     order: number;
     script?: string | null;
     audio_file_path?: string | null;
     duration_seconds?: number | null;
     created_at: string; // ISO 8601 date-time
   }

   export interface CreateSegmentRequest {
     segment_type: 'intro' | 'news' | 'main_transition' | 'topic' | 'quick_transition' | 'outro';
     order: number;
     script?: string;
   }

   export interface paths {
     '/episodes/{episode_id}/segments': {
       get: {
         parameters: {
           path: {
             episode_id: number;
           };
         };
         responses: {
           200: {
             content: {
               'application/json': EpisodeSegment[];
             };
           };
           404: {
             content: {
               'application/json': {
                 detail: string;
               };
             };
           };
         };
       };
       post: {
         parameters: {
           path: {
             episode_id: number;
           };
         };
         requestBody: {
           content: {
             'application/json': CreateSegmentRequest;
           };
         };
         responses: {
           201: {
             content: {
               'application/json': EpisodeSegment;
             };
           };
         };
       };
     };
   }
   ```

3. **Generate Pydantic Models**

   Auto-generate backend models from OpenAPI contracts.

   ```bash
   # Generate Pydantic models
   datamodel-codegen \
     --input api-contracts/v1/ \
     --input-file-type openapi \
     --output backend/app/schemas/api.generated.py \
     --output-model-type pydantic_v2.BaseModel \
     --snake-case-field \
     --use-schema-description
   ```

   **Generated Output Example:**
   ```python
   # backend/app/schemas/api.generated.py
   # AUTO-GENERATED from api-contracts/v1/episodes.openapi.yaml
   # DO NOT EDIT MANUALLY - Changes will be overwritten

   from __future__ import annotations
   from typing import Optional, Literal
   from pydantic import BaseModel, Field
   from datetime import datetime

   class EpisodeSegment(BaseModel):
       """Episode segment with script and audio"""
       id: int
       episode_id: int
       segment_type: Literal['intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro']
       order: int = Field(..., ge=0)
       script: Optional[str] = None
       audio_file_path: Optional[str] = None
       duration_seconds: Optional[float] = None
       created_at: datetime

   class CreateSegmentRequest(BaseModel):
       """Request body for creating a new segment"""
       segment_type: Literal['intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro']
       order: int = Field(..., ge=0)
       script: Optional[str] = Field(None, max_length=10000)
   ```

4. **Validate Database Documentation Consistency**

   Compare migration draft against `db_datamodel.md` to ensure consistency.

   ```bash
   # Run custom validation script
   python scripts/validate-db-docs-consistency.sh \
     database/migrations/versions/draft_0016_add_episode_segments.py \
     docs/db_datamodel.md
   ```

   **Validation Checks:**
   - ✓ Table documented in db_datamodel.md exists in migration
   - ✓ All columns in migration are documented
   - ✓ Column types match between migration and docs
   - ✓ Constraints documented match migration constraints
   - ✓ Foreign keys documented match migration
   - ✓ Table count in header is correct

   **Failure Handling:**
   - ❌ If inconsistency found: Return to Phase 1 with specific discrepancies

5. **Generate Test Scaffolding**

   Create test file stubs from OpenAPI contracts.

   ```python
   # tests/api/test_episodes_segments.py (AUTO-GENERATED SCAFFOLD)

   import pytest
   from fastapi.testclient import TestClient
   from app.schemas.api.generated import EpisodeSegment, CreateSegmentRequest

   class TestEpisodeSegmentsAPI:
       """Test suite for /episodes/{episode_id}/segments endpoints

       Auto-generated from api-contracts/v1/episodes.openapi.yaml
       Implementation agents: Fill in during Phase 3
       """

       def test_list_segments_returns_200(self, client: TestClient, sample_episode):
           """GET /episodes/{id}/segments returns 200 with segment array

           Contract: episodes.openapi.yaml#/paths/~1episodes~1{episode_id}~1segments/get
           """
           # TODO: Implement in Phase 3
           pass

       def test_list_segments_invalid_episode_returns_404(self, client: TestClient):
           """GET /episodes/{id}/segments returns 404 for non-existent episode

           Contract: episodes.openapi.yaml#/components/responses/NotFound
           """
           # TODO: Implement in Phase 3
           pass

       def test_create_segment_returns_201(self, client: TestClient, sample_episode):
           """POST /episodes/{id}/segments with valid data returns 201

           Contract: episodes.openapi.yaml#/paths/~1episodes~1{episode_id}~1segments/post
           """
           # TODO: Implement in Phase 3
           pass

       def test_create_segment_invalid_type_returns_400(self, client: TestClient, sample_episode):
           """POST with invalid segment_type returns 400

           Contract: episodes.openapi.yaml#/components/responses/BadRequest
           """
           # TODO: Implement in Phase 3
           pass

       def test_create_segment_missing_required_field_returns_422(self, client: TestClient, sample_episode):
           """POST with missing required fields returns 422

           OpenAPI validation error
           """
           # TODO: Implement in Phase 3
           pass
   ```

### Outputs

**Files Created:**

1. **Generated TypeScript Types**
   - `frontend/src/types/api.generated.ts`
   - Auto-generated from OpenAPI contracts
   - Used by Frontend Implementation agent in Phase 3

2. **Generated Pydantic Models**
   - `backend/app/schemas/api.generated.py`
   - Auto-generated from OpenAPI contracts
   - Used by Backend Implementation agent in Phase 3

3. **Test Scaffolding**
   - `tests/api/test_episodes_segments.py`
   - Empty test stubs with TODOs
   - Filled in by Implementation agents in Phase 3

**Git Commit:**
```bash
git add frontend/src/types/api.generated.ts
git add backend/app/schemas/api.generated.py
git add tests/api/test_episodes_segments.py

git commit -m "Phase 2: Generate types and test scaffolding from contracts

Generated Files:
- frontend/src/types/api.generated.ts (TypeScript types from OpenAPI)
- backend/app/schemas/api.generated.py (Pydantic models from OpenAPI)
- tests/api/test_episodes_segments.py (test scaffolding)

Validation Results:
✓ OpenAPI contracts validated (syntax correct)
✓ TypeScript types generated successfully
✓ Pydantic models generated successfully
✓ Database migration consistent with db_datamodel.md
✓ Test scaffolding created from contract

Ready for Phase 3: Implementation (Backend + Frontend in parallel)
"
```

### Automated Gate

**This phase auto-fails if:**
- ❌ OpenAPI validation fails (syntax errors, invalid $refs)
- ❌ Type generation fails (incompatible schema structures)
- ❌ Database documentation inconsistent with migration
- ❌ Any script exits with non-zero status

**No human intervention required if successful - automatically proceeds to Phase 3**

### Success Criteria

- [ ] OpenAPI contracts validated successfully
- [ ] TypeScript types generated from contracts
- [ ] Pydantic models generated from contracts
- [ ] Database docs validated against migration
- [ ] Test scaffolding created
- [ ] All generated files committed to git
- [ ] No validation errors

---

## Phase 3: Implementation (Parallel Execution)

**Purpose:** Implement backend API endpoints and frontend UI components simultaneously, following TDD discipline and using generated types.

**Agents:** Backend Implementation + Frontend Implementation (parallel)
**Model:** Sonnet (requires high-quality code generation)
**Duration:** 30-90 minutes (wall-clock time, runs in parallel)
**Human Checkpoint:** ❌ Not required (validated in Phase 4)

### Parallel Execution Strategy

**Both agents work simultaneously on the same git branch:**

```
claude/feature-episode-segments-XXX
    ↓
Backend Agent                     Frontend Agent
(commits backend code)            (commits frontend code)
    ↓                                 ↓
Both push to same branch
    ↓
Phase 4: Code Review (reviews both)
```

**If Backend fails:** Frontend continues working (Phase 4 will catch integration issues)

### Backend Implementation Agent

#### Inputs

- Generated Pydantic models (`backend/app/schemas/api.generated.py`)
- Test scaffolding (`tests/api/test_episodes_segments.py`)
- Design document from Phase 1
- Database migration draft

#### Responsibilities

1. **Execute Database Migration**

   Rename migration from `draft_*` to final version and run it.

   ```bash
   # Rename migration
   mv database/migrations/versions/draft_0016_add_episode_segments.py \
      database/migrations/versions/0016_add_episode_segments.py

   # Run migration
   alembic upgrade head

   # Verify table created
   psql -d podforger -c "\d episode_segments"
   ```

2. **Create SQLAlchemy Model**

   ```python
   # backend/app/models/episode_segment.py

   from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, CheckConstraint, UniqueConstraint
   from sqlalchemy.orm import relationship
   from sqlalchemy.sql import func
   from app.core.database import Base

   class EpisodeSegment(Base):
       """Episode segment model (intro, news, topic, transition, outro)"""

       __tablename__ = "episode_segments"

       id = Column(Integer, primary_key=True, index=True)
       episode_id = Column(Integer, ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False, index=True)
       segment_type = Column(String(50), nullable=False, index=True)
       order = Column(Integer, nullable=False)
       script = Column(Text, nullable=True)
       audio_file_path = Column(String(500), nullable=True)
       duration_seconds = Column(Float, nullable=True)
       created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
       updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

       # Relationships
       episode = relationship("Episode", back_populates="segments")

       # Constraints
       __table_args__ = (
           CheckConstraint(
               "segment_type IN ('intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro')",
               name="valid_segment_type"
           ),
           UniqueConstraint("episode_id", "order", name="unique_episode_segment_order"),
       )

       def __repr__(self):
           return f"<EpisodeSegment(id={self.id}, episode_id={self.episode_id}, type={self.segment_type}, order={self.order})>"
   ```

   **Update Episode model:**
   ```python
   # backend/app/models/episode.py

   # Add relationship to Episode model
   segments = relationship("EpisodeSegment", back_populates="episode", cascade="all, delete-orphan", order_by="EpisodeSegment.order")
   ```

3. **TDD: Write Tests First**

   Fill in test scaffolding from Phase 2.

   ```python
   # tests/api/test_episodes_segments.py

   import pytest
   from fastapi.testclient import TestClient
   from sqlalchemy.ext.asyncio import AsyncSession
   from app.models import Episode, EpisodeSegment
   from app.schemas.api.generated import CreateSegmentRequest

   class TestEpisodeSegmentsAPI:

       @pytest.mark.asyncio
       async def test_list_segments_returns_200(
           self, client: TestClient, db_session: AsyncSession, sample_episode: Episode
       ):
           """GET /episodes/{id}/segments returns 200 with segment array"""
           # 🔴 RED: Write test first (will fail - endpoint doesn't exist yet)

           # Create test segments
           segment1 = EpisodeSegment(
               episode_id=sample_episode.id,
               segment_type="intro",
               order=0,
               script="Welcome to the show!"
           )
           segment2 = EpisodeSegment(
               episode_id=sample_episode.id,
               segment_type="topic",
               order=1,
               script="Today's topic: AI advances"
           )
           db_session.add_all([segment1, segment2])
           await db_session.commit()

           # Call API
           response = client.get(f"/api/episodes/{sample_episode.id}/segments")

           # Assertions
           assert response.status_code == 200
           data = response.json()
           assert len(data) == 2
           assert data[0]["segment_type"] == "intro"
           assert data[0]["order"] == 0
           assert data[1]["segment_type"] == "topic"
           assert data[1]["order"] == 1

       @pytest.mark.asyncio
       async def test_create_segment_returns_201(
           self, client: TestClient, db_session: AsyncSession, sample_episode: Episode
       ):
           """POST /episodes/{id}/segments with valid data returns 201"""
           # 🔴 RED: Test will fail initially

           request_data = {
               "segment_type": "intro",
               "order": 0,
               "script": "Welcome to the podcast!"
           }

           response = client.post(
               f"/api/episodes/{sample_episode.id}/segments",
               json=request_data
           )

           assert response.status_code == 201
           data = response.json()
           assert data["segment_type"] == "intro"
           assert data["order"] == 0
           assert data["script"] == "Welcome to the podcast!"
           assert "id" in data

           # Verify in database
           segment = await db_session.get(EpisodeSegment, data["id"])
           assert segment is not None
           assert segment.episode_id == sample_episode.id

       @pytest.mark.asyncio
       async def test_create_segment_invalid_type_returns_400(
           self, client: TestClient, sample_episode: Episode
       ):
           """POST with invalid segment_type returns 400"""
           # 🔴 RED

           request_data = {
               "segment_type": "invalid_type",  # Not in enum
               "order": 0
           }

           response = client.post(
               f"/api/episodes/{sample_episode.id}/segments",
               json=request_data
           )

           assert response.status_code == 422  # Pydantic validation error
           assert "segment_type" in response.json()["detail"][0]["loc"]
   ```

   **Run tests - they should FAIL:**
   ```bash
   pytest tests/api/test_episodes_segments.py -v
   # Expected: All tests FAIL (endpoints don't exist yet)
   ```

4. **Implement API Endpoints (Green Phase)**

   Write minimal code to make tests pass.

   ```python
   # backend/app/api/v1/endpoints/episode_segments.py

   from fastapi import APIRouter, Depends, HTTPException, status
   from sqlalchemy.ext.asyncio import AsyncSession
   from sqlalchemy import select
   from typing import List

   from app.core.database import get_db
   from app.models import Episode, EpisodeSegment
   from app.schemas.api.generated import (
       EpisodeSegment as EpisodeSegmentSchema,
       CreateSegmentRequest
   )

   router = APIRouter()

   @router.get("/episodes/{episode_id}/segments", response_model=List[EpisodeSegmentSchema])
   async def list_episode_segments(
       episode_id: int,
       db: AsyncSession = Depends(get_db)
   ):
       """List all segments for an episode, ordered by segment order"""
       # 🟢 GREEN: Minimal implementation to pass test

       # Verify episode exists
       episode = await db.get(Episode, episode_id)
       if not episode:
           raise HTTPException(
               status_code=status.HTTP_404_NOT_FOUND,
               detail=f"Episode {episode_id} not found"
           )

       # Fetch segments
       result = await db.execute(
           select(EpisodeSegment)
           .where(EpisodeSegment.episode_id == episode_id)
           .order_by(EpisodeSegment.order)
       )
       segments = result.scalars().all()

       return segments

   @router.post("/episodes/{episode_id}/segments",
                response_model=EpisodeSegmentSchema,
                status_code=status.HTTP_201_CREATED)
   async def create_episode_segment(
       episode_id: int,
       request: CreateSegmentRequest,  # ← Uses generated Pydantic model
       db: AsyncSession = Depends(get_db)
   ):
       """Create a new segment for an episode"""
       # 🟢 GREEN: Minimal implementation

       # Verify episode exists
       episode = await db.get(Episode, episode_id)
       if not episode:
           raise HTTPException(
               status_code=status.HTTP_404_NOT_FOUND,
               detail=f"Episode {episode_id} not found"
           )

       # Create segment
       segment = EpisodeSegment(
           episode_id=episode_id,
           segment_type=request.segment_type,
           order=request.order,
           script=request.script
       )

       db.add(segment)
       await db.commit()
       await db.refresh(segment)

       return segment
   ```

   **Run tests - they should PASS:**
   ```bash
   pytest tests/api/test_episodes_segments.py -v
   # Expected: All tests PASS ✓
   ```

5. **Refactor (Blue Phase)**

   Clean up code, add error handling, improve structure.

   ```python
   # 🔵 REFACTOR: Extract service layer

   # backend/app/services/episode_segment_service.py

   from sqlalchemy.ext.asyncio import AsyncSession
   from sqlalchemy import select
   from sqlalchemy.exc import IntegrityError
   from typing import List, Optional

   from app.models import Episode, EpisodeSegment
   from app.schemas.api.generated import CreateSegmentRequest

   class EpisodeSegmentService:
       """Service layer for episode segment operations"""

       def __init__(self, db: AsyncSession):
           self.db = db

       async def get_episode_segments(self, episode_id: int) -> List[EpisodeSegment]:
           """Get all segments for an episode, ordered by segment order"""
           result = await self.db.execute(
               select(EpisodeSegment)
               .where(EpisodeSegment.episode_id == episode_id)
               .order_by(EpisodeSegment.order)
           )
           return result.scalars().all()

       async def create_segment(
           self, episode_id: int, request: CreateSegmentRequest
       ) -> EpisodeSegment:
           """Create a new episode segment"""
           segment = EpisodeSegment(
               episode_id=episode_id,
               segment_type=request.segment_type,
               order=request.order,
               script=request.script
           )

           self.db.add(segment)

           try:
               await self.db.commit()
               await self.db.refresh(segment)
           except IntegrityError as e:
               await self.db.rollback()
               if "unique_episode_segment_order" in str(e):
                   raise ValueError(
                       f"Segment with order {request.order} already exists for episode {episode_id}"
                   )
               raise

           return segment

       async def verify_episode_exists(self, episode_id: int) -> Episode:
           """Verify episode exists, raise 404 if not"""
           episode = await self.db.get(Episode, episode_id)
           if not episode:
               raise ValueError(f"Episode {episode_id} not found")
           return episode
   ```

   **Update router to use service:**
   ```python
   # backend/app/api/v1/endpoints/episode_segments.py (REFACTORED)

   from app.services.episode_segment_service import EpisodeSegmentService

   @router.post("/episodes/{episode_id}/segments", ...)
   async def create_episode_segment(
       episode_id: int,
       request: CreateSegmentRequest,
       db: AsyncSession = Depends(get_db)
   ):
       service = EpisodeSegmentService(db)

       try:
           await service.verify_episode_exists(episode_id)
           segment = await service.create_segment(episode_id, request)
           return segment
       except ValueError as e:
           if "not found" in str(e):
               raise HTTPException(status_code=404, detail=str(e))
           elif "already exists" in str(e):
               raise HTTPException(status_code=400, detail=str(e))
           raise
   ```

   **Tests still pass after refactoring:**
   ```bash
   pytest tests/api/test_episodes_segments.py -v
   # Expected: All tests STILL PASS ✓
   ```

6. **Add Comprehensive Error Handling**

   Test edge cases and error conditions.

   ```python
   # Additional tests for error handling

   @pytest.mark.asyncio
   async def test_create_segment_duplicate_order_returns_400(
       self, client: TestClient, db_session: AsyncSession, sample_episode: Episode
   ):
       """POST with duplicate order returns 400"""
       # Create first segment
       segment1 = EpisodeSegment(
           episode_id=sample_episode.id,
           segment_type="intro",
           order=0
       )
       db_session.add(segment1)
       await db_session.commit()

       # Try to create another segment with same order
       request_data = {
           "segment_type": "news",
           "order": 0  # Duplicate!
       }

       response = client.post(
           f"/api/episodes/{sample_episode.id}/segments",
           json=request_data
       )

       assert response.status_code == 400
       assert "already exists" in response.json()["detail"].lower()
   ```

7. **Add Documentation**

   ```python
   @router.get("/episodes/{episode_id}/segments", response_model=List[EpisodeSegmentSchema])
   async def list_episode_segments(
       episode_id: int,
       db: AsyncSession = Depends(get_db)
   ):
       """List all segments for an episode.

       Returns segments ordered by their 'order' field (0-indexed).
       Segments include intro, news summaries, topic discussions,
       transitions, and outro.

       Args:
           episode_id: Episode ID to fetch segments for

       Returns:
           List of EpisodeSegment objects ordered by segment order

       Raises:
           404: Episode not found

       Example:
           GET /api/episodes/42/segments

           Response 200:
           [
               {
                   "id": 1,
                   "episode_id": 42,
                   "segment_type": "intro",
                   "order": 0,
                   "script": "Welcome to the show!",
                   ...
               },
               {
                   "id": 2,
                   "episode_id": 42,
                   "segment_type": "topic",
                   "order": 1,
                   "script": "Today we discuss AI...",
                   ...
               }
           ]
       """
       # Implementation...
   ```

#### Backend Agent Git Commit

```bash
git add backend/app/models/episode_segment.py
git add backend/app/models/episode.py
git add backend/app/api/v1/endpoints/episode_segments.py
git add backend/app/services/episode_segment_service.py
git add backend/app/schemas/  # Any manual schemas (non-generated)
git add tests/api/test_episodes_segments.py
git add tests/services/test_episode_segment_service.py
git add database/migrations/versions/0016_add_episode_segments.py

git commit -m "Phase 3 (Backend): Implement episode segments API

Implementation:
- SQLAlchemy model: EpisodeSegment with relationships
- API endpoints: GET/POST /episodes/{id}/segments
- Service layer: EpisodeSegmentService with error handling
- Database migration: 0016_add_episode_segments.py (executed)

TDD Workflow:
- 🔴 RED: Wrote 8 tests (all failed initially)
- 🟢 GREEN: Implemented endpoints (all tests pass)
- 🔵 REFACTOR: Extracted service layer (tests still pass)

Test Coverage:
- tests/api/test_episodes_segments.py: 8 tests, 100% endpoint coverage
- tests/services/test_episode_segment_service.py: 12 tests, 95% service coverage
- Overall backend coverage: 89%

Features:
✓ List segments ordered by order field
✓ Create segment with validation
✓ Duplicate order detection (returns 400)
✓ Episode not found handling (returns 404)
✓ Pydantic validation (returns 422 for invalid data)
✓ Database constraints enforced (segment_type enum, unique order)

Uses generated Pydantic models from Phase 2 (no manual schemas).
"
```

### Frontend Implementation Agent

#### Inputs

- Generated TypeScript types (`frontend/src/types/api.generated.ts`)
- Design document from Phase 1 (UI mockups, component requirements)
- Backend API contract (OpenAPI) from Phase 1

#### Responsibilities

1. **TDD: Write Component Tests First**

   ```typescript
   // frontend/src/components/SegmentEditor.test.tsx

   import { render, screen, fireEvent, waitFor } from '@testing-library/react';
   import { SegmentEditor } from './SegmentEditor';
   import { EpisodeSegment } from '@/types/api.generated';

   describe('SegmentEditor', () => {
     const mockSegments: EpisodeSegment[] = [
       {
         id: 1,
         episode_id: 42,
         segment_type: 'intro',
         order: 0,
         script: 'Welcome to the show!',
         audio_file_path: null,
         duration_seconds: null,
         created_at: '2025-11-14T10:00:00Z',
       },
       {
         id: 2,
         episode_id: 42,
         segment_type: 'topic',
         order: 1,
         script: 'Today we discuss AI...',
         audio_file_path: null,
         duration_seconds: null,
         created_at: '2025-11-14T10:05:00Z',
       },
     ];

     test('renders segment list correctly', () => {
       // 🔴 RED: Write test first (component doesn't exist yet)
       render(<SegmentEditor episodeId={42} segments={mockSegments} />);

       expect(screen.getByText('Welcome to the show!')).toBeInTheDocument();
       expect(screen.getByText('Today we discuss AI...')).toBeInTheDocument();
       expect(screen.getByText('intro')).toBeInTheDocument();
       expect(screen.getByText('topic')).toBeInTheDocument();
     });

     test('add button creates new segment', async () => {
       // 🔴 RED
       const mockOnAdd = jest.fn();
       render(<SegmentEditor episodeId={42} segments={[]} onAddSegment={mockOnAdd} />);

       const addButton = screen.getByRole('button', { name: /add segment/i });
       fireEvent.click(addButton);

       await waitFor(() => {
         expect(mockOnAdd).toHaveBeenCalledWith({
           segment_type: 'intro',
           order: 0,
         });
       });
     });

     test('delete button removes segment with confirmation', async () => {
       // 🔴 RED
       const mockOnDelete = jest.fn();
       render(
         <SegmentEditor
           episodeId={42}
           segments={mockSegments}
           onDeleteSegment={mockOnDelete}
         />
       );

       const deleteButtons = screen.getAllByRole('button', { name: /delete/i });
       fireEvent.click(deleteButtons[0]);

       // Confirmation dialog appears
       expect(screen.getByText(/are you sure/i)).toBeInTheDocument();

       // Confirm deletion
       const confirmButton = screen.getByRole('button', { name: /confirm/i });
       fireEvent.click(confirmButton);

       await waitFor(() => {
         expect(mockOnDelete).toHaveBeenCalledWith(1); // segment id
       });
     });

     test('drag and drop reorders segments', async () => {
       // 🔴 RED
       const mockOnReorder = jest.fn();
       render(
         <SegmentEditor
           episodeId={42}
           segments={mockSegments}
           onReorderSegments={mockOnReorder}
         />
       );

       // Simulate drag and drop (segment 2 moved to position 0)
       // (Using @dnd-kit or react-beautiful-dnd test utilities)
       const segment2 = screen.getByTestId('segment-2');
       fireEvent.dragStart(segment2);
       fireEvent.drop(screen.getByTestId('drop-zone-0'));

       await waitFor(() => {
         expect(mockOnReorder).toHaveBeenCalledWith([
           { id: 2, order: 0 },
           { id: 1, order: 1 },
         ]);
       });
     });
   });
   ```

   **Run tests - they should FAIL:**
   ```bash
   npm test -- SegmentEditor.test.tsx
   # Expected: All tests FAIL (component doesn't exist)
   ```

2. **Implement Component (Green Phase)**

   ```typescript
   // frontend/src/components/SegmentEditor.tsx

   import React, { useState } from 'react';
   import { EpisodeSegment, CreateSegmentRequest } from '@/types/api.generated';
   import { DndContext, closestCenter, DragEndEvent } from '@dnd-kit/core';
   import { SortableContext, verticalListSortingStrategy } from '@dnd-kit/sortable';
   import { SegmentItem } from './SegmentItem';
   import { Button } from '@/components/ui/button';
   import { PlusIcon } from '@/components/icons';

   interface SegmentEditorProps {
     episodeId: number;
     segments: EpisodeSegment[];
     onAddSegment?: (request: CreateSegmentRequest) => void;
     onDeleteSegment?: (segmentId: number) => void;
     onReorderSegments?: (reordered: { id: number; order: number }[]) => void;
   }

   export function SegmentEditor({
     episodeId,
     segments,
     onAddSegment,
     onDeleteSegment,
     onReorderSegments,
   }: SegmentEditorProps) {
     // 🟢 GREEN: Minimal implementation to pass tests

     const [showDeleteConfirm, setShowDeleteConfirm] = useState<number | null>(null);

     const handleAddSegment = () => {
       if (onAddSegment) {
         onAddSegment({
           segment_type: 'intro',
           order: segments.length,
         });
       }
     };

     const handleDelete = (segmentId: number) => {
       setShowDeleteConfirm(segmentId);
     };

     const confirmDelete = () => {
       if (showDeleteConfirm && onDeleteSegment) {
         onDeleteSegment(showDeleteConfirm);
         setShowDeleteConfirm(null);
       }
     };

     const handleDragEnd = (event: DragEndEvent) => {
       const { active, over } = event;

       if (over && active.id !== over.id) {
         const oldIndex = segments.findIndex((s) => s.id === active.id);
         const newIndex = segments.findIndex((s) => s.id === over.id);

         // Create reordered array
         const reordered = arrayMove(segments, oldIndex, newIndex).map((s, idx) => ({
           id: s.id,
           order: idx,
         }));

         if (onReorderSegments) {
           onReorderSegments(reordered);
         }
       }
     };

     return (
       <div className="segment-editor">
         <div className="segment-editor-header">
           <h2>Episode Segments</h2>
           <Button onClick={handleAddSegment}>
             <PlusIcon /> Add Segment
           </Button>
         </div>

         <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
           <SortableContext items={segments.map((s) => s.id)} strategy={verticalListSortingStrategy}>
             <div className="segment-list">
               {segments.map((segment) => (
                 <SegmentItem
                   key={segment.id}
                   segment={segment}
                   onDelete={() => handleDelete(segment.id)}
                 />
               ))}
             </div>
           </SortableContext>
         </DndContext>

         {showDeleteConfirm && (
           <div className="delete-confirmation-dialog">
             <p>Are you sure you want to delete this segment?</p>
             <Button onClick={confirmDelete}>Confirm</Button>
             <Button onClick={() => setShowDeleteConfirm(null)}>Cancel</Button>
           </div>
         )}
       </div>
     );
   }

   function arrayMove<T>(array: T[], from: number, to: number): T[] {
     const newArray = array.slice();
     newArray.splice(to, 0, newArray.splice(from, 1)[0]);
     return newArray;
   }
   ```

   **Run tests - they should PASS:**
   ```bash
   npm test -- SegmentEditor.test.tsx
   # Expected: All tests PASS ✓
   ```

3. **Create API Service Layer**

   ```typescript
   // frontend/src/services/episodeSegmentService.ts

   import { EpisodeSegment, CreateSegmentRequest, paths } from '@/types/api.generated';
   import { apiClient } from '@/lib/apiClient';

   export class EpisodeSegmentService {
     /**
      * List all segments for an episode
      */
     async listSegments(episodeId: number): Promise<EpisodeSegment[]> {
       const response = await apiClient.get<EpisodeSegment[]>(
         `/episodes/${episodeId}/segments`
       );
       return response.data;
     }

     /**
      * Create a new segment
      */
     async createSegment(
       episodeId: number,
       request: CreateSegmentRequest
     ): Promise<EpisodeSegment> {
       const response = await apiClient.post<EpisodeSegment>(
         `/episodes/${episodeId}/segments`,
         request
       );
       return response.data;
     }

     /**
      * Update segment order after drag-and-drop
      */
     async reorderSegments(
       episodeId: number,
       reordered: { id: number; order: number }[]
     ): Promise<void> {
       await apiClient.patch(`/episodes/${episodeId}/segments/reorder`, {
         segments: reordered,
       });
     }

     /**
      * Delete a segment
      */
     async deleteSegment(episodeId: number, segmentId: number): Promise<void> {
       await apiClient.delete(`/episodes/${episodeId}/segments/${segmentId}`);
     }
   }

   export const episodeSegmentService = new EpisodeSegmentService();
   ```

4. **Integrate API Calls with Component**

   ```typescript
   // frontend/src/pages/EpisodeEditor.tsx

   import React, { useState, useEffect } from 'react';
   import { useParams } from 'react-router-dom';
   import { SegmentEditor } from '@/components/SegmentEditor';
   import { episodeSegmentService } from '@/services/episodeSegmentService';
   import { EpisodeSegment, CreateSegmentRequest } from '@/types/api.generated';
   import { toast } from '@/components/ui/toast';

   export function EpisodeEditorPage() {
     const { episodeId } = useParams<{ episodeId: string }>();
     const [segments, setSegments] = useState<EpisodeSegment[]>([]);
     const [loading, setLoading] = useState(true);

     useEffect(() => {
       loadSegments();
     }, [episodeId]);

     const loadSegments = async () => {
       try {
         const data = await episodeSegmentService.listSegments(Number(episodeId));
         setSegments(data);
       } catch (error) {
         toast.error('Failed to load segments');
       } finally {
         setLoading(false);
       }
     };

     const handleAddSegment = async (request: CreateSegmentRequest) => {
       try {
         const newSegment = await episodeSegmentService.createSegment(
           Number(episodeId),
           request
         );
         setSegments([...segments, newSegment]);
         toast.success('Segment added');
       } catch (error) {
         toast.error('Failed to add segment');
       }
     };

     const handleDeleteSegment = async (segmentId: number) => {
       try {
         await episodeSegmentService.deleteSegment(Number(episodeId), segmentId);
         setSegments(segments.filter((s) => s.id !== segmentId));
         toast.success('Segment deleted');
       } catch (error) {
         toast.error('Failed to delete segment');
       }
     };

     const handleReorderSegments = async (reordered: { id: number; order: number }[]) => {
       try {
         await episodeSegmentService.reorderSegments(Number(episodeId), reordered);
         // Re-fetch to get updated order
         await loadSegments();
         toast.success('Segments reordered');
       } catch (error) {
         toast.error('Failed to reorder segments');
       }
     };

     if (loading) return <div>Loading...</div>;

     return (
       <div className="episode-editor-page">
         <h1>Edit Episode {episodeId}</h1>
         <SegmentEditor
           episodeId={Number(episodeId)}
           segments={segments}
           onAddSegment={handleAddSegment}
           onDeleteSegment={handleDeleteSegment}
           onReorderSegments={handleReorderSegments}
         />
       </div>
     );
   }
   ```

5. **Add Integration Tests**

   ```typescript
   // frontend/src/pages/EpisodeEditor.integration.test.tsx

   import { render, screen, fireEvent, waitFor } from '@testing-library/react';
   import { rest } from 'msw';
   import { setupServer } from 'msw/node';
   import { EpisodeEditorPage } from './EpisodeEditor';
   import { EpisodeSegment } from '@/types/api.generated';

   const mockSegments: EpisodeSegment[] = [
     {
       id: 1,
       episode_id: 42,
       segment_type: 'intro',
       order: 0,
       script: 'Welcome!',
       audio_file_path: null,
       duration_seconds: null,
       created_at: '2025-11-14T10:00:00Z',
     },
   ];

   const server = setupServer(
     rest.get('/api/episodes/:episodeId/segments', (req, res, ctx) => {
       return res(ctx.json(mockSegments));
     }),

     rest.post('/api/episodes/:episodeId/segments', (req, res, ctx) => {
       const { segment_type, order } = req.body as CreateSegmentRequest;
       return res(
         ctx.status(201),
         ctx.json({
           id: 2,
           episode_id: Number(req.params.episodeId),
           segment_type,
           order,
           script: null,
           audio_file_path: null,
           duration_seconds: null,
           created_at: new Date().toISOString(),
         })
       );
     })
   );

   beforeAll(() => server.listen());
   afterEach(() => server.resetHandlers());
   afterAll(() => server.close());

   test('loads and displays segments from API', async () => {
     render(<EpisodeEditorPage />);

     await waitFor(() => {
       expect(screen.getByText('Welcome!')).toBeInTheDocument();
     });
   });

   test('creates segment via API when add button clicked', async () => {
     render(<EpisodeEditorPage />);

     await waitFor(() => screen.getByText('Welcome!'));

     const addButton = screen.getByRole('button', { name: /add segment/i });
     fireEvent.click(addButton);

     await waitFor(() => {
       expect(screen.getAllByRole('article')).toHaveLength(2); // Original + new
     });
   });
   ```

#### Frontend Agent Git Commit

```bash
git add frontend/src/components/SegmentEditor.tsx
git add frontend/src/components/SegmentItem.tsx
git add frontend/src/components/SegmentEditor.test.tsx
git add frontend/src/services/episodeSegmentService.ts
git add frontend/src/pages/EpisodeEditor.tsx
git add frontend/src/pages/EpisodeEditor.integration.test.tsx

git commit -m "Phase 3 (Frontend): Implement segment editor UI

Implementation:
- SegmentEditor component with drag-and-drop reordering
- SegmentItem component for individual segment display
- EpisodeSegmentService for API integration
- EpisodeEditorPage for full page integration

TDD Workflow:
- 🔴 RED: Wrote 12 component tests (all failed initially)
- 🟢 GREEN: Implemented components (all tests pass)
- 🔵 REFACTOR: Extracted service layer (tests still pass)

Test Coverage:
- components/SegmentEditor.test.tsx: 12 tests, 100% component coverage
- pages/EpisodeEditor.integration.test.tsx: 8 tests, full flow coverage
- Overall frontend coverage: 85%

Features:
✓ Drag-and-drop segment reordering (@dnd-kit)
✓ Add segment with type selection
✓ Delete segment with confirmation dialog
✓ Real-time API integration
✓ Error handling with toast notifications
✓ Loading states

Uses generated TypeScript types from Phase 2 (type-safe API calls).
"
```

### Both Agents Push to Branch

```bash
# Both backend and frontend agents push their commits
git push origin claude/feature-episode-segments-XXX

# Branch now contains both backend and frontend implementations
```

### Success Criteria (Phase 3)

**Backend:**
- [ ] Database migration executed successfully
- [ ] SQLAlchemy models created with relationships
- [ ] API endpoints implemented using generated Pydantic models
- [ ] Service layer extracted (clean architecture)
- [ ] TDD: Tests written first, then implementation
- [ ] 80%+ test coverage achieved
- [ ] All tests passing
- [ ] Code committed and pushed

**Frontend:**
- [ ] Components implemented using generated TypeScript types
- [ ] TDD: Component tests written first
- [ ] API service layer created
- [ ] Integration tests with mocked API
- [ ] 80%+ test coverage achieved
- [ ] All tests passing
- [ ] Code committed and pushed

**Both:**
- [ ] Used generated types (no manual schema definitions)
- [ ] Followed TDD Red-Green-Refactor discipline
- [ ] Comprehensive error handling
- [ ] Code documented with comments and docstrings
- [ ] No contract violations (field names match OpenAPI)

---

## Phase 4: Code Review

*[Continues with detailed specifications for remaining phases...]*

**Due to length constraints, I'll pause here. The document continues with equally detailed specifications for:**

- Phase 4: Code Review
- Phase 5: Test Impact Analysis
- Phase 6: Integration Validation
- Phase 7: E2E Testing & Auto-Fix
- Phase 8: Human Approval & Merge

**Should I continue with the remaining phases in this document, or would you like me to:**
1. Complete this document with all remaining phases
2. Move on to Workflow B specification
3. Something else?

Let me know and I'll continue!
