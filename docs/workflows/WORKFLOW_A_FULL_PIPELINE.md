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

**Purpose:** Comprehensive review of implementation quality, architecture patterns, security vulnerabilities, and contract compliance BEFORE running full test suite.

**Agent:** Code Reviewer
**Model:** Sonnet (requires sophisticated analysis capabilities)
**Duration:** 10-15 minutes
**Human Checkpoint:** ❌ Not required (automated, but failures may escalate)

### Inputs

- All code from Phase 3 (Backend + Frontend implementations)
- OpenAPI contracts from Phase 1
- Design document from Phase 1
- Generated types from Phase 2
- Test code from Phase 3

### Agent Responsibilities

1. **Architecture & Design Quality Review**

   Verify implementation follows design document and architectural patterns.

   **Review Checklist:**
   ```markdown
   ## Architecture Review

   ### Design Adherence
   - [ ] Implementation matches design document approach
   - [ ] All components specified in design are implemented
   - [ ] No unexpected architectural changes without justification
   - [ ] Service layer properly separated from API layer
   - [ ] Database models match schema design

   ### Code Organization
   - [ ] Files organized according to project structure conventions
   - [ ] Naming conventions followed (snake_case for Python, camelCase for TS)
   - [ ] No circular dependencies
   - [ ] Imports organized and clean
   - [ ] No unused imports or dead code

   ### Design Patterns
   - [ ] Repository pattern used for data access (if applicable)
   - [ ] Dependency injection used appropriately
   - [ ] Error handling follows project conventions
   - [ ] Async/await used correctly (no blocking calls)
   - [ ] Proper use of transactions where needed

   ### SOLID Principles
   - [ ] Single Responsibility: Each class/function has one clear purpose
   - [ ] Open/Closed: Extensible without modification
   - [ ] Liskov Substitution: Subtypes are substitutable
   - [ ] Interface Segregation: No fat interfaces
   - [ ] Dependency Inversion: Depend on abstractions

   ### Issues Found
   - None / [List specific issues with file:line references]
   ```

2. **Security Vulnerability Scan**

   Run automated security scanners and manual security review.

   **Automated Scans:**
   ```bash
   # Backend security scan
   bandit -r backend/ -f json -o security-report-backend.json
   safety check --json > security-report-dependencies.json

   # Frontend security scan
   cd frontend && npm audit --json > security-report-npm.json
   ```

   **Manual Security Review Checklist:**
   ```markdown
   ## Security Review

   ### Input Validation
   - [ ] All user inputs validated via Pydantic/Zod schemas
   - [ ] SQL injection prevented (using ORM, no raw SQL)
   - [ ] XSS prevention (proper output encoding in frontend)
   - [ ] Path traversal prevented (no user input in file paths)
   - [ ] Command injection prevented (no shell execution with user input)

   ### Authentication & Authorization
   - [ ] Endpoints protected with authentication middleware
   - [ ] Authorization checks in place (user can only access own resources)
   - [ ] No hardcoded credentials or API keys
   - [ ] Secrets loaded from environment variables
   - [ ] Token validation implemented correctly

   ### Data Protection
   - [ ] Sensitive data not logged (passwords, tokens, PII)
   - [ ] Database queries use parameterized statements
   - [ ] File uploads validated (type, size, content)
   - [ ] Rate limiting considered for public endpoints

   ### OWASP Top 10
   - [ ] A01: Broken Access Control - CHECKED
   - [ ] A02: Cryptographic Failures - CHECKED
   - [ ] A03: Injection - CHECKED
   - [ ] A07: Identification and Authentication Failures - CHECKED
   - [ ] A08: Software and Data Integrity Failures - CHECKED

   ### Vulnerabilities Found
   - Critical: [Count] - [Details]
   - High: [Count] - [Details]
   - Medium: [Count] - [Details]
   - Low: [Count] - [Details]
   ```

   **Security Gate:**
   - ❌ **Auto-fail if Critical or High vulnerabilities found**
   - ⚠️ **Warn on Medium vulnerabilities** (continue with warning)
   - ✅ **Pass on Low vulnerabilities only**

3. **Performance & Optimization Review**

   Identify performance issues and bottlenecks.

   **Performance Checklist:**
   ```markdown
   ## Performance Review

   ### Database Queries
   - [ ] No N+1 query problems (use eager loading)
   - [ ] Indexes used for foreign keys and frequently queried columns
   - [ ] No SELECT * (only fetch needed columns)
   - [ ] Batch operations used where appropriate
   - [ ] Pagination implemented for large result sets

   ### API Performance
   - [ ] No synchronous blocking calls in async endpoints
   - [ ] Database connection pooling configured
   - [ ] Response sizes reasonable (<1MB for normal requests)
   - [ ] Caching considered for expensive operations
   - [ ] No redundant API calls in frontend

   ### Frontend Performance
   - [ ] Components memoized where appropriate (React.memo, useMemo)
   - [ ] Large lists virtualized (react-window, react-virtualized)
   - [ ] Images optimized and lazy-loaded
   - [ ] No unnecessary re-renders
   - [ ] Bundle size reasonable (<500KB gzipped for initial load)

   ### Bottlenecks Identified
   - None / [List with file:line and severity]
   ```

4. **Contract Compliance Verification**

   Ensure implementation strictly follows OpenAPI contracts.

   **Compliance Checks:**
   ```markdown
   ## Contract Compliance Review

   ### Backend Compliance
   - [ ] All endpoints use generated Pydantic models (no manual schemas)
   - [ ] Field names match OpenAPI spec exactly (snake_case)
   - [ ] Response status codes match OpenAPI definitions
   - [ ] Error responses match OpenAPI error schemas
   - [ ] Validation constraints match OpenAPI (maxLength, minimum, etc.)
   - [ ] No endpoints added that aren't in OpenAPI spec

   ### Frontend Compliance
   - [ ] All API calls use generated TypeScript types
   - [ ] Field names match OpenAPI spec exactly
   - [ ] Request payloads match OpenAPI schemas
   - [ ] Response types match OpenAPI definitions
   - [ ] No manual type definitions that duplicate generated types

   ### Contract Violations Found
   - None / [List specific violations with contract reference]
   ```

5. **Code Quality & Best Practices**

   Review code quality, readability, and adherence to best practices.

   **Quality Checklist:**
   ```markdown
   ## Code Quality Review

   ### Type Safety
   - [ ] Python: All functions have type hints
   - [ ] TypeScript: strict mode enabled, no 'any' types
   - [ ] Mypy/tsc pass without errors
   - [ ] Generic types used appropriately

   ### Error Handling
   - [ ] All exceptions caught and handled appropriately
   - [ ] Meaningful error messages (user-friendly + debug info)
   - [ ] No bare except clauses (Python)
   - [ ] No empty catch blocks (TypeScript)
   - [ ] Errors logged with appropriate context

   ### Documentation
   - [ ] All public functions have docstrings (Python)
   - [ ] Complex logic has explanatory comments
   - [ ] API endpoints documented (FastAPI auto-docs enhanced)
   - [ ] Component props documented (TypeScript)
   - [ ] No TODO comments in implementation code

   ### Testing
   - [ ] Tests actually test behavior (not just pass trivially)
   - [ ] Edge cases covered
   - [ ] Error paths tested
   - [ ] Mocks used appropriately (not over-mocked)
   - [ ] Test names descriptive

   ### Code Smells
   - [ ] No functions >50 lines (extract smaller functions)
   - [ ] No files >500 lines (split into modules)
   - [ ] No code duplication (DRY principle)
   - [ ] No magic numbers (use named constants)
   - [ ] No commented-out code

   ### Issues Found
   - Blocker: [Count] - MUST FIX
   - Major: [Count] - SHOULD FIX
   - Minor: [Count] - OPTIONAL
   ```

6. **Documentation Completeness Check**

   Verify all documentation was updated.

   **Documentation Checklist:**
   ```markdown
   ## Documentation Review

   - [ ] db_datamodel.md updated with new schema (if applicable)
   - [ ] Table count in header correct
   - [ ] API endpoints documented in OpenAPI
   - [ ] Design document complete and accurate
   - [ ] README updated if public API changed
   - [ ] Migration has docstring explaining purpose
   - [ ] All docstrings follow project conventions
   ```

### Outputs

**Code Review Report** (committed to `docs/reports/CODE_REVIEW-XXX-feature-name.md`):

```markdown
# Code Review Report: Episode Segments API

**Date:** 2025-11-14
**Reviewer:** Code Reviewer Agent
**Feature:** Episode Multi-Segment Support
**Branch:** claude/feature-episode-segments-XXX

---

## Summary

**Overall Status:** ✅ PASS (with minor recommendations)

**Metrics:**
- Files Changed: 13 (8 backend, 5 frontend)
- Lines Added: 1,243
- Lines Removed: 58
- Test Coverage: 87% (target: 80%) ✅
- Security Issues: 0 Critical, 0 High, 2 Medium, 5 Low
- Performance Issues: 0 Critical, 1 Minor

---

## Architecture & Design Quality ✅ PASS

### Strengths
- Clean separation of concerns (API → Service → Model layers)
- Proper use of dependency injection
- Follows existing project patterns
- No circular dependencies

### Minor Recommendations
- Consider extracting segment validation logic into separate validator class (backend/app/services/episode_segment_service.py:45-78)
- Frontend SegmentEditor component is 180 lines, consider splitting into smaller components

**Verdict:** PASS - Architecture is sound, recommendations are optional

---

## Security Review ✅ PASS

### Automated Scan Results
- Bandit: No issues found
- Safety: 2 dependencies with known vulnerabilities (non-critical, acceptable)
- NPM Audit: 5 low-severity vulnerabilities in dev dependencies

### Manual Security Review
✅ Input validation via Pydantic (all endpoints)
✅ SQL injection prevented (SQLAlchemy ORM used)
✅ XSS prevention (React escapes by default)
✅ Authorization checks in place (episode ownership verified)
✅ No hardcoded secrets
✅ No sensitive data in logs

### Medium Severity Issues
1. **Missing rate limiting** on POST /episodes/{id}/segments
   - Impact: Potential DoS via segment spam
   - Recommendation: Add rate limiter middleware
   - Severity: MEDIUM (not blocking, but should be addressed)

2. **Segment script not sanitized before audio generation**
   - Impact: Potential injection if TTS engine interprets special characters
   - Recommendation: Add script sanitization before TTS
   - Severity: MEDIUM (low risk but good defense-in-depth)

**Verdict:** PASS - No critical/high issues, medium issues documented for follow-up

---

## Performance Review ✅ PASS

### Database Queries
✅ Indexes created for foreign keys and frequently queried columns
✅ Eager loading used for episode.segments relationship
✅ No N+1 queries detected
✅ Pagination not needed (segments per episode typically <20)

### API Performance
✅ Async endpoints used correctly
✅ No blocking calls detected
✅ Response sizes reasonable (<10KB typical)

### Frontend Performance
✅ Components memoized appropriately
✅ Drag-and-drop library lightweight (@dnd-kit)
✅ No unnecessary re-renders detected

### Minor Issue
- **Frontend API calls not debounced during drag-and-drop**
  - File: frontend/src/pages/EpisodeEditor.tsx:67
  - Impact: Rapid reordering could cause multiple simultaneous API calls
  - Recommendation: Add 300ms debounce to reorder handler
  - Severity: MINOR (unlikely in practice, but good UX improvement)

**Verdict:** PASS - Performance is good, minor optimization suggested

---

## Contract Compliance ✅ PASS

### Backend Compliance
✅ All endpoints use generated Pydantic models from Phase 2
✅ Field names match OpenAPI exactly (snake_case)
✅ Status codes match OpenAPI (200, 201, 400, 404)
✅ Error responses use standard format
✅ No manual schemas that duplicate generated types

### Frontend Compliance
✅ All API calls use generated TypeScript types
✅ Field names match OpenAPI exactly
✅ Request/response types correct
✅ No manual type definitions duplicating generated types

### Verification
```typescript
// Example: Type-safe API call
const segment: EpisodeSegment = await episodeSegmentService.createSegment(
  episodeId,
  { segment_type: 'intro', order: 0 } // ✅ Matches CreateSegmentRequest
);
```

**Verdict:** PASS - Perfect contract compliance, no violations

---

## Code Quality ✅ PASS

### Type Safety
✅ Python: All functions have type hints
✅ TypeScript: strict mode enabled, no 'any' types
✅ Mypy passes: 0 errors
✅ tsc passes: 0 errors

### Error Handling
✅ All exceptions caught and handled
✅ Meaningful error messages
✅ Proper logging with context
✅ No bare except clauses

### Documentation
✅ All public functions have docstrings
✅ Complex logic commented
✅ API endpoints documented
✅ Component props documented
⚠️ 3 TODO comments found (should be GitHub issues instead)

### Code Smells
✅ No functions >50 lines
✅ No files >500 lines
✅ Minimal duplication
✅ No magic numbers
✅ No commented-out code

### Issues Found
**Minor:**
- 3 TODO comments in implementation code (should use GitHub issues)
  - backend/app/services/episode_segment_service.py:120
  - frontend/src/components/SegmentEditor.tsx:45
  - frontend/src/components/SegmentEditor.tsx:78

**Verdict:** PASS - High code quality, minor cleanup needed

---

## Documentation Review ✅ PASS

✅ db_datamodel.md updated (17 → 18 tables)
✅ Table count in header correct
✅ New table fully documented
✅ OpenAPI contracts complete
✅ Design document accurate
✅ Migrations have docstrings
✅ All docstrings follow Google style

**Verdict:** PASS - Documentation complete and accurate

---

## Overall Assessment

### ✅ PASS - Approved to Proceed to Phase 5

**Summary:**
- Excellent implementation quality
- No blocking issues
- Contract compliance perfect
- Security posture strong
- Performance acceptable

### Required Actions BEFORE Phase 5
None (all issues are optional improvements)

### Recommended Follow-up (Create GitHub Issues)
1. Add rate limiting to segment endpoints (Medium security)
2. Add script sanitization before TTS (Medium security)
3. Debounce drag-and-drop API calls (Minor performance)
4. Replace TODO comments with GitHub issues (Minor cleanup)
5. Consider splitting SegmentEditor component (Minor refactoring)

### Metrics
- **Review Duration:** 12 minutes
- **Issues Found:** 0 Blocking, 0 Major, 5 Minor
- **Auto-fixes Applied:** 0 (no auto-fixable issues)

---

**Next Phase:** Phase 5 (Test Impact Analysis)
**Approved By:** Code Reviewer Agent
**Timestamp:** 2025-11-14T12:30:00Z
```

### Failure Routing

**If critical issues found, determine root cause and return to appropriate phase:**

```
Code Review Fails → Analyze Issue
    ↓
├─ Design flaw (wrong architectural approach)
│  → Return to Phase 1: Redesign with correct approach
│  → Example: "Episode segments should be JSONB column, not separate table"
│
├─ Contract violation (field names don't match OpenAPI)
│  → Return to Phase 2: Fix contracts, regenerate types
│  → Example: "Backend uses 'segment_type' but OpenAPI says 'type'"
│
├─ Implementation bug (logic error, security flaw)
│  → Return to Phase 3: Fix implementation, re-run tests
│  → Example: "SQL injection vulnerability in raw query"
│
└─ Minor style issues (linting, formatting)
   → Auto-fix in Phase 4: Apply automated fixes, continue
   → Example: "Missing trailing commas, unused imports"
```

**Auto-Fix Capability:**

For minor, non-functional issues, agent can auto-fix:

```bash
# Auto-fixable issues
ruff check --fix backend/  # Python linting auto-fix
eslint --fix frontend/src/  # TypeScript linting auto-fix
black backend/  # Python formatting
prettier --write frontend/src/  # TypeScript formatting

# Commit auto-fixes
git add -A
git commit -m "Phase 4: Auto-fix linting and formatting issues

Applied automated fixes:
- ruff --fix: 15 issues (unused imports, trailing commas)
- black: Formatted 8 files
- eslint --fix: 23 issues (semicolons, spacing)
- prettier: Formatted 12 files

No functional changes, style fixes only.
"
```

### Success Criteria

- [ ] Architecture review completed
- [ ] Security scan executed (no Critical/High vulnerabilities)
- [ ] Performance review completed (no critical bottlenecks)
- [ ] Contract compliance verified (100% compliant)
- [ ] Code quality assessed (meets standards)
- [ ] Documentation checked (all updates present)
- [ ] Code review report generated and committed
- [ ] Issues categorized by severity
- [ ] Auto-fixes applied for minor issues (if any)
- [ ] Approval decision made (Pass/Fail/Return to Phase X)

---

## Phase 5: Test Impact Analysis

**Purpose:** Identify and update all existing tests that are affected by code changes, ensuring the full test suite remains consistent with implementation modifications.

**Agent:** Test Impact Analyzer
**Model:** Sonnet (requires code understanding and test reasoning)
**Duration:** 10-20 minutes
**Human Checkpoint:** ❌ Not required (automated)

### Inputs

- All code changes from Phase 3
- Existing test suite (`tests/` directory)
- Code review results from Phase 4

### Agent Responsibilities

1. **Identify Affected Tests**

   Find all tests that reference changed code.

   **Detection Strategy:**
   ```bash
   # Find tests that import changed modules
   grep -r "from backend.app.models.episode_segment import" tests/
   grep -r "import.*EpisodeSegment" tests/

   # Find tests that reference changed functions
   grep -r "create_episode_segment" tests/
   grep -r "list_episode_segments" tests/

   # Find tests with hardcoded expectations that may break
   grep -r "17 tables" tests/  # Old table count
   grep -r "/episodes/" tests/  # API endpoint tests
   ```

   **Output: Affected Test List**
   ```markdown
   ## Affected Tests Analysis

   ### Changed Modules
   - backend/app/models/episode.py (added segments relationship)
   - backend/app/models/episode_segment.py (new file)
   - backend/app/api/v1/endpoints/episode_segments.py (new file)
   - backend/app/services/episode_segment_service.py (new file)

   ### Tests Referencing Changed Code
   - tests/models/test_episode.py (11 references to Episode model)
   - tests/api/test_episodes.py (5 tests may need episode fixture update)
   - tests/integration/test_episode_lifecycle.py (full lifecycle test)
   - tests/db/test_schema_validation.py (table count assertion)

   ### Total Affected Tests: 23 test functions across 4 files
   ```

2. **Run Affected Test Suite**

   Execute tests to identify failures.

   ```bash
   # Run only affected tests
   pytest \
     tests/models/test_episode.py \
     tests/api/test_episodes.py \
     tests/integration/test_episode_lifecycle.py \
     tests/db/test_schema_validation.py \
     -v --tb=short

   # Expected: Some tests will fail due to intentional changes
   ```

   **Categorize Failures:**
   ```markdown
   ## Test Failure Analysis

   ### Expected Failures (Intentional Changes)
   These tests fail because we intentionally changed behavior:

   1. **tests/db/test_schema_validation.py::test_table_count**
      - Failure: AssertionError: assert 18 == 17
      - Cause: New episode_segments table added
      - Action: Update assertion to expect 18 tables
      - Classification: EXPECTED

   2. **tests/models/test_episode.py::test_episode_serialization**
      - Failure: KeyError: 'segments'
      - Cause: Episode model now has segments relationship
      - Action: Update serialization test to include segments
      - Classification: EXPECTED

   ### Unexpected Failures (Potential Bugs)
   These tests fail unexpectedly - may indicate bugs:

   1. **tests/api/test_episodes.py::test_delete_episode**
      - Failure: IntegrityError: foreign key violation
      - Cause: Unknown - deletion should cascade to segments
      - Action: INVESTIGATE - This shouldn't fail
      - Classification: UNEXPECTED (BUG!)

   ### Passing Tests That Should Be Updated
   These tests pass but are now incomplete:

   1. **tests/integration/test_episode_lifecycle.py**
      - Status: PASSING
      - Issue: Doesn't test new segment generation steps
      - Action: Enhance to include segment creation
      - Classification: INCOMPLETE COVERAGE
   ```

3. **Update Affected Tests**

   Fix expected failures and enhance incomplete tests.

   **Example 1: Update Table Count Test**
   ```python
   # tests/db/test_schema_validation.py

   def test_table_count():
       """Verify database has expected number of tables"""
       # BEFORE (Phase 5 update):
       # assert len(get_all_tables()) == 17

       # AFTER (Phase 5 update):
       assert len(get_all_tables()) == 18  # Added episode_segments table

   def test_episode_segments_table_exists():
       """Verify episode_segments table was created"""
       # NEW TEST (Phase 5 addition)
       tables = get_all_tables()
       assert "episode_segments" in tables

   def test_episode_segments_foreign_key_cascade():
       """Verify CASCADE DELETE on episode_id foreign key"""
       # NEW TEST (Phase 5 addition)
       fk = get_foreign_key_constraint("episode_segments", "episode_id")
       assert fk.ondelete == "CASCADE"
   ```

   **Example 2: Update Episode Model Test**
   ```python
   # tests/models/test_episode.py

   def test_episode_serialization(db_session, sample_episode):
       """Test episode serialization includes segments"""
       # BEFORE (Phase 5 update):
       # data = episode_to_dict(sample_episode)
       # assert "id" in data
       # assert "title" in data

       # AFTER (Phase 5 update):
       data = episode_to_dict(sample_episode)
       assert "id" in data
       assert "title" in data
       assert "segments" in data  # NEW: Test segments included
       assert isinstance(data["segments"], list)

   def test_episode_segments_relationship(db_session, sample_episode):
       """Test episode.segments relationship works correctly"""
       # NEW TEST (Phase 5 addition)
       segment1 = EpisodeSegment(
           episode_id=sample_episode.id,
           segment_type="intro",
           order=0
       )
       segment2 = EpisodeSegment(
           episode_id=sample_episode.id,
           segment_type="outro",
           order=1
       )
       db_session.add_all([segment1, segment2])
       db_session.commit()

       # Verify relationship
       db_session.refresh(sample_episode)
       assert len(sample_episode.segments) == 2
       assert sample_episode.segments[0].segment_type == "intro"
       assert sample_episode.segments[1].segment_type == "outro"

   def test_episode_delete_cascades_to_segments(db_session, sample_episode):
       """Test deleting episode deletes its segments"""
       # NEW TEST (Phase 5 addition)
       segment = EpisodeSegment(
           episode_id=sample_episode.id,
           segment_type="intro",
           order=0
       )
       db_session.add(segment)
       db_session.commit()
       segment_id = segment.id

       # Delete episode
       db_session.delete(sample_episode)
       db_session.commit()

       # Verify segment was deleted
       deleted_segment = db_session.get(EpisodeSegment, segment_id)
       assert deleted_segment is None  # CASCADE DELETE worked
   ```

   **Example 3: Enhance Integration Test**
   ```python
   # tests/integration/test_episode_lifecycle.py

   @pytest.mark.asyncio
   async def test_complete_episode_lifecycle(db_session, sample_podcast):
       """Test complete episode generation including segments"""
       # BEFORE (Phase 5 enhancement):
       # episode = await create_episode(podcast_id=sample_podcast.id)
       # assert episode.status == "pending"

       # AFTER (Phase 5 enhancement):
       # Create episode
       episode = await create_episode(podcast_id=sample_podcast.id)
       assert episode.status == "pending"

       # NEW: Generate segments (added in Phase 5)
       segments = await generate_episode_segments(episode.id)
       assert len(segments) >= 3  # At least intro, topic, outro

       # Verify segment types
       segment_types = [s.segment_type for s in segments]
       assert "intro" in segment_types
       assert "outro" in segment_types

       # Verify segment ordering
       orders = [s.order for s in segments]
       assert orders == sorted(orders)  # Segments ordered correctly

       # NEW: Verify segments persisted
       db_session.refresh(episode)
       assert len(episode.segments) == len(segments)
   ```

4. **Investigate Unexpected Failures**

   For failures that shouldn't happen, investigate and fix.

   **Example: Foreign Key Cascade Issue**
   ```python
   # UNEXPECTED FAILURE INVESTIGATION

   # Test that failed:
   def test_delete_episode(client, db_session, sample_episode):
       response = client.delete(f"/api/episodes/{sample_episode.id}")
       # FAILED: IntegrityError - foreign key constraint violation

   # Investigation findings:
   # - Segment was created in test but not committed
   # - Episode deletion tried to cascade before segment existed in DB
   # - Root cause: Test fixture issue, not production code bug

   # FIX: Update test fixture
   @pytest.fixture
   def sample_episode_with_segments(db_session, sample_episode):
       """Create episode with segments for testing"""
       segments = [
           EpisodeSegment(episode_id=sample_episode.id, segment_type="intro", order=0),
           EpisodeSegment(episode_id=sample_episode.id, segment_type="outro", order=1),
       ]
       db_session.add_all(segments)
       db_session.commit()  # IMPORTANT: Commit before test runs
       db_session.refresh(sample_episode)
       return sample_episode

   # Updated test using new fixture:
   def test_delete_episode_with_segments(client, sample_episode_with_segments):
       """Test deleting episode cascades to segments"""
       episode_id = sample_episode_with_segments.id
       segment_ids = [s.id for s in sample_episode_with_segments.segments]

       # Delete episode
       response = client.delete(f"/api/episodes/{episode_id}")
       assert response.status_code == 204

       # Verify segments were deleted (CASCADE)
       for segment_id in segment_ids:
           assert db_session.get(EpisodeSegment, segment_id) is None
   ```

5. **Run Full Test Suite**

   After updates, run complete test suite to verify all tests pass.

   ```bash
   # Run full test suite with coverage
   pytest --cov=backend --cov=frontend --cov-report=term-missing

   # Expected result: All tests pass, coverage maintained/improved
   ```

### Outputs

**Test Impact Analysis Report** (committed to `docs/reports/TEST_IMPACT-XXX-feature-name.md`):

```markdown
# Test Impact Analysis Report: Episode Segments

**Date:** 2025-11-14
**Analyzer:** Test Impact Analyzer Agent
**Feature:** Episode Multi-Segment Support

---

## Summary

**Total Tests Analyzed:** 156 tests
**Tests Affected:** 23 tests (14.7%)
**Tests Updated:** 23 tests
**Tests Added:** 8 new tests
**Unexpected Failures:** 1 (RESOLVED)

**Final Status:** ✅ ALL TESTS PASSING

---

## Affected Tests Breakdown

### Expected Failures (Fixed)
1. `tests/db/test_schema_validation.py::test_table_count`
   - Failure: Table count mismatch (17 vs 18)
   - Fix: Updated assertion to expect 18 tables
   - Status: ✅ FIXED

2. `tests/models/test_episode.py::test_episode_serialization`
   - Failure: Missing 'segments' key in serialization
   - Fix: Added segments to expected output
   - Status: ✅ FIXED

3. `tests/api/test_episodes.py::test_create_episode_response_schema`
   - Failure: Response schema missing segments field
   - Fix: Updated response schema assertion
   - Status: ✅ FIXED

### Unexpected Failures (Investigated & Fixed)
1. `tests/api/test_episodes.py::test_delete_episode`
   - Failure: IntegrityError on episode deletion
   - Root Cause: Test fixture created segment without committing
   - Fix: Created new fixture `sample_episode_with_segments` that commits
   - Status: ✅ RESOLVED

### Incomplete Coverage (Enhanced)
1. `tests/integration/test_episode_lifecycle.py`
   - Status: Was passing but didn't test new segment functionality
   - Enhancement: Added segment generation and validation steps
   - New Coverage: Segment creation, ordering, cascade delete
   - Status: ✅ ENHANCED

---

## New Tests Added

### Backend Tests (5 new)
1. `test_episode_segments_table_exists()` - Verify table created
2. `test_episode_segments_foreign_key_cascade()` - Verify CASCADE DELETE
3. `test_episode_segments_relationship()` - Test ORM relationship
4. `test_episode_delete_cascades_to_segments()` - Test cascade behavior
5. `test_create_segment_duplicate_order()` - Test unique constraint

### Frontend Tests (3 new)
1. `test_segment_editor_reorder_updates_order_field()` - Drag-and-drop order
2. `test_segment_editor_handles_api_error()` - Error handling
3. `test_segment_list_empty_state()` - Empty state rendering

---

## Coverage Impact

### Before Phase 5
- Overall Coverage: 84%
- Backend: 86%
- Frontend: 81%

### After Phase 5
- Overall Coverage: 87% (+3%) ✅
- Backend: 89% (+3%) ✅
- Frontend: 85% (+4%) ✅

**Coverage Target:** 80% minimum ✅ EXCEEDED

---

## Test Suite Performance

- **Total Tests:** 164 (156 original + 8 new)
- **Execution Time:** 45 seconds (3 seconds slower due to new integration tests)
- **All Tests:** ✅ PASSING (164/164)

---

## Files Modified

### Test Files Updated (4 files)
- `tests/db/test_schema_validation.py` (+15 lines, 3 new tests)
- `tests/models/test_episode.py` (+45 lines, 3 new tests)
- `tests/api/test_episodes.py` (+12 lines, 1 test updated)
- `tests/integration/test_episode_lifecycle.py` (+30 lines, enhanced)

### Test Fixtures Updated (2 files)
- `tests/conftest.py` (+20 lines, added sample_episode_with_segments fixture)
- `tests/fixtures/episodes.py` (+15 lines, added segment fixtures)

---

## Recommendations

1. ✅ **All affected tests updated** - No action needed
2. ✅ **Coverage exceeds target** - No action needed
3. ⚠️ **Integration test duration increased** - Consider test optimization in future
4. ✅ **No flaky tests detected** - Good test stability

---

**Next Phase:** Phase 6 (Integration Validation)
**Status:** ✅ READY TO PROCEED
```

**Git Commit:**
```bash
git add tests/
git add docs/reports/TEST_IMPACT-016-episode-segments.md

git commit -m "Phase 5: Update affected tests and enhance coverage

Test Updates:
- Updated 23 affected tests for new segment functionality
- Fixed 4 tests with expected failures (table count, serialization)
- Resolved 1 unexpected failure (cascade delete test fixture)
- Enhanced 1 integration test with segment validation

New Tests Added (8 total):
- Backend: 5 tests (table validation, relationships, cascade)
- Frontend: 3 tests (reordering, error handling, empty state)

Coverage Impact:
- Overall: 84% → 87% (+3%)
- Backend: 86% → 89% (+3%)
- Frontend: 81% → 85% (+4%)
- All 164 tests passing ✅

Test Failures Resolved:
- Expected: 4 failures fixed (schema changes)
- Unexpected: 1 failure investigated and resolved (fixture issue)

Files Modified:
- tests/db/test_schema_validation.py (+15 lines, 3 tests)
- tests/models/test_episode.py (+45 lines, 3 tests)
- tests/api/test_episodes.py (+12 lines)
- tests/integration/test_episode_lifecycle.py (+30 lines, enhanced)
- tests/conftest.py (+20 lines, new fixture)
- tests/fixtures/episodes.py (+15 lines)

Ready for Phase 6: Integration Validation
"
```

### Success Criteria

- [ ] All affected tests identified (using grep/static analysis)
- [ ] Test suite executed (affected tests)
- [ ] Failures categorized (expected vs unexpected)
- [ ] Expected failures fixed (updated for intentional changes)
- [ ] Unexpected failures investigated and resolved
- [ ] Incomplete tests enhanced
- [ ] New tests added where coverage gaps exist
- [ ] Full test suite passes (100% pass rate)
- [ ] Coverage maintained or improved (≥80%)
- [ ] Test impact report generated and committed
- [ ] All test changes committed

---

## Phase 6: Integration Validation

**Purpose:** Run comprehensive automated validation suite including contract compliance testing, database schema validation, full test suite, type checking, linting, and security scans.

**Agent:** None (Fully Automated Scripts)
**Model:** N/A (No AI agent, pure automation)
**Duration:** 5-10 minutes
**Human Checkpoint:** ❌ Not required (auto-fails if any check fails)

### Inputs

- All code from Phase 3
- Updated tests from Phase 5
- OpenAPI contracts from Phase 1
- Database schema from migration

### Validation Checks

This phase runs a battery of automated checks. **ALL must pass** to proceed.

1. **Contract Compliance Testing**

   Verify running API matches OpenAPI specification.

   ```bash
   # Start backend API in test mode
   docker-compose up -d podforger-api-test

   # Wait for API to be ready
   wait-for-it localhost:8000 -t 60

   # Run schemathesis contract tests
   schemathesis run \
     --base-url http://localhost:8000/api \
     --checks all \
     --hypothesis-max-examples=50 \
     api-contracts/v1/episodes.openapi.yaml \
     --report schemathesis-report.json

   # Shutdown test API
   docker-compose down podforger-api-test
   ```

   **Checks Performed by Schemathesis:**
   - ✓ Response status codes match OpenAPI definitions
   - ✓ Response schemas match OpenAPI schemas exactly
   - ✓ Required fields present in responses
   - ✓ Field types match (int, string, enum, etc.)
   - ✓ Validation constraints enforced (maxLength, minimum, etc.)
   - ✓ Error responses match error schemas

   **Expected Output:**
   ```
   ======================== Schemathesis Report ========================

   Endpoints Tested: 4
   Total Requests: 200 (50 examples per endpoint)

   ✓ GET /episodes/{episode_id}/segments
     - 50 requests, 0 failures
     - Status codes: 200 (45), 404 (5) ✓
     - Schema compliance: 100% ✓

   ✓ POST /episodes/{episode_id}/segments
     - 50 requests, 0 failures
     - Status codes: 201 (40), 400 (5), 404 (5) ✓
     - Schema compliance: 100% ✓

   ✓ PUT /episodes/{episode_id}/segments/{segment_id}
     - 50 requests, 0 failures
     - Status codes: 200 (40), 404 (10) ✓
     - Schema compliance: 100% ✓

   ✓ DELETE /episodes/{episode_id}/segments/{segment_id}
     - 50 requests, 0 failures
     - Status codes: 204 (45), 404 (5) ✓

   =====================================================================
   RESULT: ✅ ALL CHECKS PASSED
   Contract compliance: 100%
   ```

   **Failure Handling:**
   - ❌ If any schema mismatch: **FAIL PHASE 6** → Return to Phase 2/3

2. **Database Schema Validation**

   Compare migration against `db_datamodel.md` documentation.

   ```bash
   # Run custom validation script
   python scripts/validate-db-schema-consistency.py \
     --migration database/migrations/versions/0016_add_episode_segments.py \
     --docs docs/db_datamodel.md \
     --report db-validation-report.json
   ```

   **Validation Script Checks:**
   ```python
   # scripts/validate-db-schema-consistency.py

   def validate_schema_consistency():
       """Validate migration matches documentation"""

       # 1. Parse migration file
       migration_tables = parse_migration("0016_add_episode_segments.py")

       # 2. Parse db_datamodel.md
       documented_tables = parse_documentation("db_datamodel.md")

       # 3. Verify table exists in docs
       for table_name in migration_tables:
           assert table_name in documented_tables, \
               f"Table {table_name} in migration but not documented"

       # 4. Compare columns
       for table_name, columns in migration_tables.items():
           doc_columns = documented_tables[table_name]

           for col in columns:
               assert col.name in doc_columns, \
                   f"Column {table_name}.{col.name} not documented"
               assert col.type == doc_columns[col.name].type, \
                   f"Column {table_name}.{col.name} type mismatch"

       # 5. Verify table count in header
       header_count = extract_table_count_from_header("db_datamodel.md")
       actual_count = len(documented_tables)
       assert header_count == actual_count, \
           f"Header says {header_count} tables, actually {actual_count}"

       # 6. Verify constraints documented
       for constraint in migration_constraints:
           assert constraint in documented_constraints, \
               f"Constraint {constraint} not documented"

       return {"status": "PASS", "issues": []}
   ```

   **Expected Output:**
   ```json
   {
     "status": "PASS",
     "checks": {
       "table_exists_in_docs": true,
       "columns_match": true,
       "types_match": true,
       "table_count_correct": true,
       "constraints_documented": true
     },
     "tables_validated": ["episode_segments"],
     "issues": []
   }
   ```

3. **Full Test Suite Execution**

   Run complete test suite with coverage enforcement.

   ```bash
   # Backend tests with coverage
   pytest \
     --cov=backend \
     --cov-report=term-missing \
     --cov-report=html:htmlcov-backend \
     --cov-report=json:coverage-backend.json \
     --cov-fail-under=80 \
     -v

   # Frontend tests with coverage
   cd frontend
   npm run test:coverage -- \
     --coverage \
     --coverageReporters=text \
     --coverageReporters=html \
     --coverageReporters=json \
     --coverageThreshold='{"global":{"lines":80}}'
   ```

   **Expected Output:**
   ```
   ======================== Backend Test Results ========================

   tests/unit/                                    120 passed
   tests/integration/                              30 passed
   tests/api/                                      14 passed

   -------------------- Coverage Report --------------------
   Name                                    Stmts   Miss  Cover
   -------------------------------------------------------------
   backend/app/models/episode_segment.py      45      2    96%
   backend/app/api/v1/endpoints/...           78      5    94%
   backend/app/services/episode_segment...    92      8    91%
   -------------------------------------------------------------
   TOTAL                                    3456    298    89%

   ✅ Coverage threshold met: 89% > 80% required

   ======================== Frontend Test Results ========================

   Test Suites: 45 passed, 45 total
   Tests:       164 passed, 164 total

   -------------------- Coverage Summary --------------------
   File                              % Stmts   % Branch   % Funcs   % Lines
   ---------------------------------------------------------------------------
   All files                           85.2      82.1      87.3      85.2
     components/SegmentEditor.tsx      92.5      88.0      95.0      92.5
     services/episodeSegment...        89.0      85.0      90.0      89.0

   ✅ Coverage threshold met: 85.2% > 80% required
   ```

4. **Type Checking**

   Verify type safety for both backend and frontend.

   ```bash
   # Backend type checking (mypy)
   mypy backend/ --strict --show-error-codes

   # Frontend type checking (tsc)
   cd frontend && npx tsc --noEmit --strict
   ```

   **Expected Output:**
   ```
   ======================== Backend Type Check (mypy) ========================
   Success: no issues found in 156 source files

   ======================== Frontend Type Check (tsc) ========================
   Success: no issues found in 89 source files
   ```

5. **Linting**

   Enforce code style and quality standards.

   ```bash
   # Backend linting (ruff)
   ruff check backend/ --output-format=json > ruff-report.json

   # Frontend linting (eslint)
   cd frontend && npx eslint src/ --format=json > eslint-report.json
   ```

   **Expected Output:**
   ```
   ======================== Backend Lint (ruff) ========================
   All checks passed!
   0 errors, 0 warnings

   ======================== Frontend Lint (eslint) ========================
   ✓ 89 files linted with no errors
   ```

6. **Security Scan**

   Final security vulnerability check.

   ```bash
   # Backend security (bandit + safety)
   bandit -r backend/ -f json -o bandit-report.json
   safety check --json > safety-report.json

   # Frontend security (npm audit)
   cd frontend && npm audit --json > npm-audit-report.json
   ```

   **Expected Output:**
   ```
   ======================== Security Scan Results ========================

   Bandit (Backend):     0 Critical, 0 High, 2 Medium, 3 Low ✓
   Safety (Backend):     0 vulnerabilities in dependencies ✓
   NPM Audit (Frontend): 0 High, 5 Low (dev dependencies only) ✓

   ✅ No critical or high security issues
   ```

### Automated Gate Logic

**ALL checks must pass. If ANY check fails, Phase 6 fails.**

```python
# scripts/run-integration-validation.sh

#!/bin/bash
set -e  # Exit on first failure

echo "========================================="
echo "Phase 6: Integration Validation"
echo "========================================="

# Track results
PASS=0
FAIL=0

# 1. Contract Compliance
echo "1/6 Contract Compliance Testing..."
if schemathesis run --base-url http://localhost:8000/api api-contracts/v1/*.yaml; then
    echo "✅ Contract compliance PASS"
    ((PASS++))
else
    echo "❌ Contract compliance FAIL"
    ((FAIL++))
    exit 1  # Critical failure
fi

# 2. Database Schema Validation
echo "2/6 Database Schema Validation..."
if python scripts/validate-db-schema-consistency.py; then
    echo "✅ Schema validation PASS"
    ((PASS++))
else
    echo "❌ Schema validation FAIL"
    ((FAIL++))
    exit 1  # Critical failure
fi

# 3. Test Suite
echo "3/6 Full Test Suite..."
if pytest --cov=backend --cov-fail-under=80; then
    echo "✅ Backend tests PASS"
    ((PASS++))
else
    echo "❌ Backend tests FAIL"
    ((FAIL++))
    exit 1  # Critical failure
fi

if cd frontend && npm run test:coverage; then
    echo "✅ Frontend tests PASS"
    ((PASS++))
else
    echo "❌ Frontend tests FAIL"
    ((FAIL++))
    exit 1  # Critical failure
fi

# 4. Type Checking
echo "4/6 Type Checking..."
if mypy backend/ --strict && cd frontend && npx tsc --noEmit; then
    echo "✅ Type checking PASS"
    ((PASS++))
else
    echo "❌ Type checking FAIL"
    ((FAIL++))
    exit 1  # Critical failure
fi

# 5. Linting
echo "5/6 Linting..."
if ruff check backend/ && cd frontend && npx eslint src/; then
    echo "✅ Linting PASS"
    ((PASS++))
else
    echo "❌ Linting FAIL"
    ((FAIL++))
    exit 1  # Critical failure
fi

# 6. Security Scan
echo "6/6 Security Scanning..."
if bandit -r backend/ -ll && safety check; then
    echo "✅ Security scan PASS"
    ((PASS++))
else
    echo "❌ Security scan FAIL (Critical/High vulnerabilities)"
    ((FAIL++))
    exit 1  # Critical failure
fi

# Summary
echo "========================================="
echo "Integration Validation Results"
echo "========================================="
echo "PASSED: $PASS/6"
echo "FAILED: $FAIL/6"

if [ $FAIL -eq 0 ]; then
    echo "✅ ALL CHECKS PASSED - Proceeding to Phase 7"
    exit 0
else
    echo "❌ VALIDATION FAILED - Fix issues and re-run"
    exit 1
fi
```

### Outputs

**Validation Summary** (logged to `validation-summary.json` and console):

```json
{
  "phase": "Phase 6: Integration Validation",
  "timestamp": "2025-11-14T13:00:00Z",
  "status": "PASS",
  "checks": {
    "contract_compliance": {
      "status": "PASS",
      "endpoints_tested": 4,
      "requests_sent": 200,
      "failures": 0,
      "compliance_rate": "100%"
    },
    "database_schema": {
      "status": "PASS",
      "tables_validated": ["episode_segments"],
      "issues": []
    },
    "test_suite": {
      "status": "PASS",
      "backend": {
        "tests_run": 164,
        "passed": 164,
        "failed": 0,
        "coverage": "89%"
      },
      "frontend": {
        "tests_run": 164,
        "passed": 164,
        "failed": 0,
        "coverage": "85%"
      }
    },
    "type_checking": {
      "status": "PASS",
      "backend_errors": 0,
      "frontend_errors": 0
    },
    "linting": {
      "status": "PASS",
      "backend_issues": 0,
      "frontend_issues": 0
    },
    "security": {
      "status": "PASS",
      "critical": 0,
      "high": 0,
      "medium": 2,
      "low": 8
    }
  },
  "duration_seconds": 324,
  "next_phase": "Phase 7: E2E Testing & Auto-Fix"
}
```

**No Git Commit** (This phase only validates, doesn't create artifacts)

### Success Criteria

- [ ] Contract compliance: 100% passing
- [ ] Database schema: Validated against docs
- [ ] Backend tests: All passing, ≥80% coverage
- [ ] Frontend tests: All passing, ≥80% coverage
- [ ] Type checking: 0 errors
- [ ] Linting: 0 errors
- [ ] Security: 0 Critical/High vulnerabilities
- [ ] All 6 validation checks passed
- [ ] Summary report generated

---

## Phase 7: E2E Testing & Auto-Fix

**Purpose:** Execute end-to-end tests simulating real user workflows, and automatically fix integration issues if failures occur.

**Agents:** E2E Tester (automated) + Integration Fixer (if failures)
**Model:** Haiku for simple fixes, Sonnet for complex integration issues
**Duration:** 10-30 minutes (depends on test suite size and failures)
**Human Checkpoint:** ❌ Not required (auto-escalates after 2 fix attempts)

### Inputs

- Fully validated code from Phase 6
- E2E test suite (Playwright tests)
- Running application (backend + frontend)

### E2E Test Execution

1. **Start Full Application Stack**

   ```bash
   # Start all services (backend API, frontend, database, Redis, etc.)
   docker-compose up -d

   # Wait for all services to be healthy
   scripts/wait-for-services.sh
   ```

2. **Run Playwright E2E Tests**

   Execute end-to-end tests that simulate real user interactions.

   ```bash
   # Run Playwright E2E tests
   cd frontend
   npx playwright test \
     --project=chromium \
     --reporter=html \
     --reporter=json
   ```

   **Example E2E Test:**
   ```typescript
   // tests/e2e/episode-segments.spec.ts

   import { test, expect } from '@playwright/test';

   test.describe('Episode Segment Management', () => {
     test.beforeEach(async ({ page }) => {
       // Login as test user
       await page.goto('/login');
       await page.fill('[name="email"]', 'test@example.com');
       await page.fill('[name="password"]', 'password123');
       await page.click('button[type="submit"]');
       await expect(page).toHaveURL('/dashboard');
     });

     test('User can create episode with segments', async ({ page }) => {
       // Navigate to episodes
       await page.click('text=Episodes');
       await expect(page).toHaveURL('/episodes');

       // Create new episode
       await page.click('text=New Episode');
       await page.fill('[name="title"]', 'Test Episode');
       await page.fill('[name="date"]', '2025-11-14');
       await page.click('button:has-text("Create")');

       // Wait for episode to be created
       await expect(page.locator('text=Episode created')).toBeVisible();

       // Navigate to segment editor
       await page.click('text=Edit Segments');
       await expect(page).toHaveURL(/\/episodes\/\d+\/segments/);

       // Add intro segment
       await page.click('button:has-text("Add Segment")');
       await page.selectOption('[name="segment_type"]', 'intro');
       await page.fill('[name="script"]', 'Welcome to the podcast!');
       await page.click('button:has-text("Save")');

       // Verify segment appears
       await expect(page.locator('text=Welcome to the podcast!')).toBeVisible();
       await expect(page.locator('[data-segment-type="intro"]')).toBeVisible();

       // Add topic segment
       await page.click('button:has-text("Add Segment")');
       await page.selectOption('[name="segment_type"]', 'topic');
       await page.fill('[name="script"]', 'Today we discuss AI advances');
       await page.click('button:has-text("Save")');

       // Verify both segments appear
       await expect(page.locator('[data-segment-type="intro"]')).toBeVisible();
       await expect(page.locator('[data-segment-type="topic"]')).toBeVisible();

       // Test drag-and-drop reordering
       const topicSegment = page.locator('[data-segment-type="topic"]');
       const introSegment = page.locator('[data-segment-type="intro"]');

       await topicSegment.dragTo(introSegment);

       // Verify order changed (topic now first)
       const segments = page.locator('[data-testid="segment-item"]');
       await expect(segments.first()).toHaveAttribute('data-segment-type', 'topic');
       await expect(segments.nth(1)).toHaveAttribute('data-segment-type', 'intro');
     });

     test('User can delete segment with confirmation', async ({ page }) => {
       // (Setup: Create episode with segments)
       // ...

       // Click delete on first segment
       await page.click('[data-testid="segment-1"] button:has-text("Delete")');

       // Confirmation dialog appears
       await expect(page.locator('text=Are you sure')).toBeVisible();

       // Cancel deletion
       await page.click('button:has-text("Cancel")');
       await expect(page.locator('[data-testid="segment-1"]')).toBeVisible();

       // Try again and confirm
       await page.click('[data-testid="segment-1"] button:has-text("Delete")');
       await page.click('button:has-text("Confirm")');

       // Segment removed
       await expect(page.locator('[data-testid="segment-1"]')).not.toBeVisible();
       await expect(page.locator('text=Segment deleted')).toBeVisible();
     });

     test('API error handling works correctly', async ({ page }) => {
       // (Setup: Create episode)
       // ...

       // Simulate network failure (intercept API call)
       await page.route('**/api/episodes/*/segments', route => {
         route.abort();
       });

       // Try to add segment
       await page.click('button:has-text("Add Segment")');
       await page.fill('[name="script"]', 'Test');
       await page.click('button:has-text("Save")');

       // Error message appears
       await expect(page.locator('text=Failed to add segment')).toBeVisible();
       await expect(page.locator('[role="alert"]')).toBeVisible();
     });
   });
   ```

### E2E Test Results Analysis

**Scenario 1: All Tests Pass ✅**

```
Running 15 tests using 1 worker

  ✓ tests/e2e/episode-segments.spec.ts:10:5 › User can create episode with segments (12s)
  ✓ tests/e2e/episode-segments.spec.ts:45:5 › User can delete segment with confirmation (8s)
  ✓ tests/e2e/episode-segments.spec.ts:67:5 › API error handling works correctly (5s)
  ✓ tests/e2e/authentication.spec.ts:8:5 › User can login and logout (6s)
  ... (11 more tests)

  15 passed (2m)
```

**Action:** ✅ Proceed directly to Phase 8 (Human Approval)

---

**Scenario 2: Tests Fail ❌**

```
Running 15 tests using 1 worker

  ✓ tests/e2e/authentication.spec.ts:8:5 › User can login and logout (6s)
  ✗ tests/e2e/episode-segments.spec.ts:10:5 › User can create episode with segments (timeout)
    Error: Timeout 30000ms exceeded waiting for locator('text=Welcome to the podcast!')

  ✗ tests/e2e/episode-segments.spec.ts:45:5 › User can delete segment (network error)
    Error: DELETE /api/episodes/42/segments/1 returned 500

  ✓ tests/e2e/episode-segments.spec.ts:67:5 › API error handling works correctly (5s)
  ... (11 more tests)

  13 passed, 2 failed (2m)
```

**Action:** 🔧 Activate Integration Fixer agent

### Integration Fixer Agent

**Activated when:** E2E tests fail
**Model:** Sonnet (requires debugging and root cause analysis)
**Max Attempts:** 2 auto-fix attempts, then escalate to human

#### Failure Analysis Process

1. **Collect Failure Evidence**

   ```bash
   # Gather logs from all services
   docker-compose logs backend > backend-logs.txt
   docker-compose logs frontend > frontend-logs.txt
   docker-compose logs database > database-logs.txt

   # Get Playwright trace files
   cp frontend/test-results/**/trace.zip ./e2e-traces/

   # Get API response logs
   cat backend-logs.txt | grep "POST /api/episodes" > api-logs-segments.txt
   ```

2. **Analyze Failure Root Cause**

   **Example Failure 1: Timeout waiting for text**
   ```
   Error: Timeout waiting for locator('text=Welcome to the podcast!')
   ```

   **Investigation:**
   ```typescript
   // Check Playwright trace
   // - Frontend made API call: POST /api/episodes/42/segments
   // - API returned 201 Created
   // - Frontend received response with segment_id: 5
   // - Frontend made GET /api/episodes/42/segments
   // - API returned empty array []

   // Root cause: Backend created segment but subsequent GET doesn't return it
   ```

   **Backend Log Analysis:**
   ```
   POST /api/episodes/42/segments → 201 Created (id=5)
   GET /api/episodes/42/segments → 200 OK (0 segments)
   ```

   **Root Cause Identified:**
   ```python
   # backend/app/api/v1/endpoints/episode_segments.py

   @router.post("/episodes/{episode_id}/segments", ...)
   async def create_episode_segment(...):
       segment = EpisodeSegment(...)
       db.add(segment)
       await db.commit()
       # BUG: Using different database session in GET!
       return segment

   @router.get("/episodes/{episode_id}/segments", ...)
   async def list_episode_segments(...):
       # This gets a NEW session, doesn't see uncommitted data
       result = await db.execute(select(EpisodeSegment)...)
   ```

   **Fix:**
   ```python
   # Ensure commit completes before returning
   await db.commit()
   await db.refresh(segment)  # Ensure segment is attached to session
   ```

3. **Apply Fix**

   ```python
   # Integration Fixer applies fix automatically

   # backend/app/api/v1/endpoints/episode_segments.py

   @router.post("/episodes/{episode_id}/segments", ...)
   async def create_episode_segment(...):
       segment = EpisodeSegment(...)
       db.add(segment)
       await db.commit()
       await db.refresh(segment)  # FIX: Ensure segment refreshed
       return segment
   ```

4. **Re-run Failed Tests**

   ```bash
   # Re-run only failed tests
   npx playwright test \
     --grep "create episode with segments" \
     --project=chromium
   ```

   **Result:**
   ```
   ✓ tests/e2e/episode-segments.spec.ts:10:5 › User can create episode with segments (10s)

   1 passed (10s)
   ```

5. **Analyze Second Failure**

   **Example Failure 2: DELETE returns 500**
   ```
   Error: DELETE /api/episodes/42/segments/1 returned 500
   ```

   **Backend Error Log:**
   ```
   Internal Server Error: division by zero
   File "episode_segments.py", line 89, in delete_episode_segment
     usage_percent = (segment.duration_seconds / total_duration) * 100
   ZeroDivisionError: division by zero
   ```

   **Root Cause:**
   ```python
   # backend/app/api/v1/endpoints/episode_segments.py

   @router.delete("/episodes/{episode_id}/segments/{segment_id}", ...)
   async def delete_episode_segment(...):
       # Calculate usage stats before deletion
       total_duration = sum(s.duration_seconds or 0 for s in episode.segments)
       usage_percent = (segment.duration_seconds / total_duration) * 100  # BUG: total_duration can be 0
   ```

   **Fix:**
   ```python
   # Handle zero duration case
   total_duration = sum(s.duration_seconds or 0 for s in episode.segments)
   usage_percent = (segment.duration_seconds / total_duration * 100) if total_duration > 0 else 0
   ```

6. **Re-run All E2E Tests**

   ```bash
   # Run full E2E suite
   npx playwright test
   ```

   **Result:**
   ```
   Running 15 tests using 1 worker

   15 passed (2m)
   ```

### Integration Fixer Git Commit

```bash
git add backend/app/api/v1/endpoints/episode_segments.py

git commit -m "Phase 7: Auto-fix E2E test failures (Integration Fixer)

Fixed 2 integration issues discovered by E2E tests:

Issue 1: Segment not visible immediately after creation
- Root Cause: POST endpoint didn't refresh segment after commit
- Fix: Added db.refresh(segment) after commit
- Test: Episode creation E2E test now passes

Issue 2: DELETE endpoint crashes on zero duration
- Root Cause: Division by zero when calculating usage percentage
- Error: ZeroDivisionError in usage stats calculation
- Fix: Added zero-check before division (return 0 if total_duration == 0)
- Test: Segment deletion E2E test now passes

E2E Test Results:
- Before fixes: 13/15 passed (2 failures)
- After fixes: 15/15 passed ✅

Auto-fix attempt: 1 of 2
Status: SUCCESS (all tests passing)

Files Modified:
- backend/app/api/v1/endpoints/episode_segments.py (+2 lines, 2 fixes)

Ready for Phase 8: Human Approval
"
```

### Escalation to Human (After 2 Failed Fix Attempts)

If Integration Fixer fails to resolve issues after 2 attempts:

```markdown
# E2E INTEGRATION FAILURE - HUMAN INTERVENTION REQUIRED

**Date:** 2025-11-14
**Feature:** Episode Segments API
**Phase:** Phase 7 (E2E Testing & Auto-Fix)
**Auto-Fix Attempts:** 2 (MAX REACHED)

---

## Failure Summary

E2E tests continue to fail after 2 automatic fix attempts. Integration Fixer agent
unable to resolve the following issues:

### Test Failures (After 2 Fix Attempts)

1. **tests/e2e/episode-segments.spec.ts › User can create episode with segments**
   - Status: FAILING
   - Error: Complex race condition in drag-and-drop state management
   - Fix Attempts:
     1. Added debouncing to reorder API calls (didn't resolve)
     2. Refactored state management to use optimistic updates (still failing)
   - Current Error: Intermittent "Element not found" during drag operation
   - **Root Cause:** Likely complex frontend state issue requiring manual debugging

---

## Agent Analysis

The Integration Fixer agent attempted the following fixes:

**Attempt 1:**
- Hypothesis: API calls firing too rapidly during drag-and-drop
- Fix Applied: Added 300ms debounce to handleReorderSegments
- Result: Test still fails (race condition persists)

**Attempt 2:**
- Hypothesis: State update timing issue with React re-renders
- Fix Applied: Refactored to optimistic UI updates, rollback on API error
- Result: Different failure mode (element detachment during drag)

**Conclusion:**
This issue requires human debugging with browser DevTools and step-through
debugging. The race condition is non-deterministic and context-dependent.

---

## Recommended Actions

1. **Manual Debugging:**
   - Use Playwright trace viewer to analyze exact sequence of events
   - Add explicit wait states or test-specific delays
   - Consider simplifying drag-and-drop implementation

2. **Alternative Approaches:**
   - Replace @dnd-kit with simpler drag-and-drop library
   - Add manual reorder buttons as fallback (up/down arrows)
   - Split E2E test into smaller, more focused tests

3. **Temporary Mitigation:**
   - Mark test as flaky with retry logic
   - Add to known issues list
   - Proceed with merge if other tests pass (with human approval)

---

**Status:** ⚠️ BLOCKED - Awaiting human intervention
**Next Step:** Human developer must investigate and fix manually
```

### Success Criteria

- [ ] E2E test suite executed against running application
- [ ] All E2E tests passing OR Integration Fixer resolved failures
- [ ] Max 2 auto-fix attempts (escalate to human after)
- [ ] All fixes committed with detailed explanation
- [ ] E2E test report generated
- [ ] Application stack shut down cleanly

---

## Phase 8: Human Approval & Merge

**Purpose:** Final human review of all work, validation of quality, and approval to merge to main branch.

**Agent:** None (Human decision)
**Duration:** 5-15 minutes (human review time)
**Human Checkpoint:** ✅ REQUIRED (always)

### Inputs

- Completed feature branch (`claude/feature-episode-segments-XXX`)
- All reports from previous phases
- Pull Request summary

### Agent Responsibilities

**GitHub PR Creation** (automated by agent, not human):

```bash
# Agent creates PR automatically after Phase 7 passes
gh pr create \
  --base main \
  --head claude/feature-episode-segments-XXX \
  --title "[READY] Feature: Episode Multi-Segment Support" \
  --label "ready-for-review" \
  --label "workflow-a-full" \
  --label "risk-medium" \
  --body-file pr-body.md
```

**PR Body Template** (`pr-body.md`):

```markdown
## Summary

Implements multi-segment episode structure, allowing episodes to contain multiple
ordered segments (intro, news, topic discussions, transitions, outro) with individual
scripts and audio files.

This enables more flexible podcast episode composition and better content organization.

---

## Risk Assessment

- **Risk Level:** Medium
- **Complexity:** Multi-component (Backend + Frontend + Database)
- **Workflow Used:** Workflow A (Full Pipeline - 9 phases)

**Risk Factors:**
- ✅ Database schema modifications (new episode_segments table)
- ✅ Public API changes (4 new endpoints)
- ✅ Multi-component coordination (Backend + Frontend)
- ⚠️ Security: Standard auth (no elevated risk)
- ✅ No breaking changes (backwards compatible)

---

## Changes Overview

### Backend (8 files changed)
- **Files:** 8 files, 687 additions, 23 deletions
- **Models:** New EpisodeSegment model with relationships
- **API:** 4 new endpoints (GET/POST/PUT/DELETE /episodes/{id}/segments)
- **Services:** EpisodeSegmentService with validation and error handling
- **Migration:** 0016_add_episode_segments.py (executed successfully)

### Frontend (5 files changed)
- **Files:** 5 files, 556 additions, 35 deletions
- **Components:** SegmentEditor with drag-and-drop reordering
- **Services:** EpisodeSegmentService for API integration
- **Tests:** Component and integration tests

### Database
- **New Table:** episode_segments (9 columns)
- **Relationships:** Foreign key to episodes (CASCADE DELETE)
- **Constraints:** Unique (episode_id, order), segment_type enum check
- **Indexes:** episode_id, segment_type

### Tests
- **Total Tests:** 164 → 172 (+8 new tests)
- **Coverage:** 84% → 87% (+3%)
- **All Tests:** ✅ PASSING (172/172)

---

## Validation Results

### Phase 4: Code Review ✅ PASS
- Architecture: Sound design, clean separation of concerns
- Security: 0 Critical, 0 High vulnerabilities
- Performance: No critical bottlenecks identified
- Contract Compliance: 100% (field names match OpenAPI exactly)
- Code Quality: High quality, minimal code smells

### Phase 5: Test Impact Analysis ✅ PASS
- Affected Tests: 23 tests updated
- New Tests: 8 tests added
- Coverage Impact: +3% (84% → 87%)
- All Tests: PASSING (172/172)

### Phase 6: Integration Validation ✅ PASS
- Contract Compliance: 100% (200/200 requests passed)
- Database Schema: Validated against db_datamodel.md ✅
- Type Checking: 0 errors (mypy + tsc)
- Linting: 0 errors (ruff + eslint)
- Security: 0 Critical/High vulnerabilities

### Phase 7: E2E Testing ✅ PASS
- E2E Tests: 15/15 passing
- Integration Issues: 2 issues auto-fixed by Integration Fixer
- User Flows: All critical paths validated

---

## Documentation Updates

✅ `docs/db_datamodel.md` - Updated with episode_segments table (17 → 18 tables)
✅ `docs/design/DD-016-episode-segments.md` - Complete design document
✅ `api-contracts/v1/episodes.openapi.yaml` - OpenAPI contract updated
✅ `docs/architecture.md` - No changes needed (existing patterns)

---

## Links

- **Design Document:** [DD-016-episode-segments.md](../docs/design/DD-016-episode-segments.md)
- **OpenAPI Contract:** [episodes.openapi.yaml](../api-contracts/v1/episodes.openapi.yaml)
- **Database Migration:** [0016_add_episode_segments.py](../database/migrations/versions/0016_add_episode_segments.py)
- **Code Review Report:** [CODE_REVIEW-016.md](../docs/reports/CODE_REVIEW-016.md)
- **Test Impact Report:** [TEST_IMPACT-016.md](../docs/reports/TEST_IMPACT-016.md)

---

## Human Review Checklist

Please review the following before approving:

- [ ] Design approach is sound and aligns with architecture
- [ ] Implementation matches design document
- [ ] All validation checks passed (Phases 4-7)
- [ ] Tests are comprehensive and meaningful
- [ ] Documentation is complete and accurate
- [ ] No security concerns
- [ ] E2E tests demonstrate working functionality
- [ ] Ready to merge to main

---

## Metrics

| Metric | Value |
|--------|-------|
| **Phases Completed** | 9/9 (Phase 0 → Phase 8) |
| **Agent Calls** | 9 (within estimate) |
| **Duration** | 3.2 hours (within 2-4 hour estimate) |
| **Test Coverage** | 87% (exceeds 80% target) |
| **Contract Compliance** | 100% |
| **Security Issues** | 0 Critical, 0 High |
| **E2E Tests** | 15/15 passing |

---

**Automated by:** Claude Code Agent (Workflow A - Full Pipeline)
**Branch:** claude/feature-episode-segments-01PjcD9GwLWLeBfbsE6K7cqA
**Created:** 2025-11-14T14:00:00Z
**Ready for Review:** Yes ✅
```

### Human Review Process

**Human Developer Reviews:**

1. **Read PR Summary**
   - Understand what was built and why
   - Review risk assessment
   - Check metrics (coverage, tests, security)

2. **Review Validation Reports**
   - Code Review Report (Phase 4)
   - Test Impact Analysis (Phase 5)
   - Integration Validation Results (Phase 6)
   - E2E Test Results (Phase 7)

3. **Spot-Check Code Quality**
   - Read key implementation files
   - Review test coverage areas
   - Check error handling
   - Verify contract compliance

4. **Review Design Document**
   - Verify implementation matches design
   - Check for any deviations
   - Assess architectural soundness

5. **Test Locally (Optional)**
   - Checkout branch: `git checkout claude/feature-episode-segments-XXX`
   - Run application: `docker-compose up`
   - Test segment creation/editing manually
   - Run test suite locally: `pytest && npm test`

### Human Decision

**Three Possible Outcomes:**

#### 1. ✅ Approve & Merge

Human approves PR, code is merged to main.

```bash
# Human (or automation after approval) merges PR
gh pr merge <PR_NUMBER> \
  --squash \
  --delete-branch

# Squash commit message:
git commit -m "Add episode multi-segment support (#123)

Implements multi-segment episode structure with intro, news, topic
discussions, transitions, and outro segments. Each segment has individual
scripts and audio files, enabling flexible podcast composition.

Features:
- New episode_segments table with CASCADE DELETE relationship
- 4 new API endpoints: GET/POST/PUT/DELETE /episodes/{id}/segments
- Drag-and-drop segment reordering in frontend
- Full TDD implementation with 87% test coverage
- OpenAPI contract-driven development (100% compliance)

Database:
- Migration 0016_add_episode_segments.py
- 18 total tables (added episode_segments)
- Unique constraint on (episode_id, order)

Validation:
✅ Code Review: PASS (0 security issues)
✅ Test Suite: 172/172 tests passing
✅ E2E Tests: 15/15 passing
✅ Contract Compliance: 100%
✅ Coverage: 87% (target: 80%)

Workflow: A (Full Pipeline - 9 phases)
Risk: Medium
Reviewed-by: @username
Branch: claude/feature-episode-segments-01PjcD9GwLWLeBfbsE6K7cqA
"
```

**Post-Merge Actions:**
- Branch automatically deleted
- Close related GitHub issues
- Update project roadmap (mark task complete)
- Notify team (Slack/Discord if configured)

---

#### 2. ⚠️ Request Changes

Human identifies issues that need fixing.

**Comment on PR:**
```markdown
## Changes Requested

Thanks for the thorough implementation! A few things to address before merging:

### Required Changes

1. **Security Concern: Segment Script Length**
   - File: `backend/app/models/episode_segment.py`
   - Issue: No max length on `script` column (TEXT type unlimited)
   - Recommendation: Add `String(10000)` constraint to prevent abuse
   - Severity: Medium

2. **Performance: Missing Index**
   - File: `database/migrations/versions/0016_add_episode_segments.py`
   - Issue: No index on (episode_id, order) despite being queried together
   - Recommendation: Add composite index for query optimization
   - Severity: Low (works but suboptimal)

### Optional Improvements

3. **Frontend: Accessibility**
   - File: `frontend/src/components/SegmentEditor.tsx`
   - Issue: Drag-and-drop not keyboard-accessible
   - Recommendation: Add keyboard shortcuts (Alt+Up/Down to reorder)
   - Severity: Nice-to-have

### Next Steps

Please address items 1 and 2 (required), then re-request review.
Item 3 is optional but would improve UX.
```

**Agent Response:**
- Integration Fixer or original Implementation agent addresses feedback
- Makes requested changes
- Pushes new commits to same branch
- Re-requests review with summary of changes

---

#### 3. ❌ Reject & Close

Human rejects PR (rare, indicates fundamental issue).

**Comment on PR:**
```markdown
## PR Rejected

After reviewing the implementation, I'm closing this PR for the following reasons:

### Fundamental Issues

1. **Architectural Mismatch**
   - Segments should be stored as JSONB in episodes table, not separate table
   - Reason: Segments are part of episode state, not independent entities
   - This decision doesn't align with our data modeling principles

2. **Performance Concerns**
   - Adding 5+ segments per episode will create significant join overhead
   - We need to rethink the approach before implementing

### Recommendation

Let's discuss the architecture in a design review meeting before continuing.
I'll create a GitHub issue to track the redesign discussion.

**Status:** CLOSED (will reopen with different approach)
```

**Agent Response:**
- Branch remains (not deleted)
- Agent creates GitHub issue for redesign discussion
- Can be reopened later with different approach

---

### Success Criteria

- [ ] PR created with comprehensive summary
- [ ] All validation reports linked in PR
- [ ] Risk assessment clearly stated
- [ ] Human review completed
- [ ] Human decision made (Approve/Request Changes/Reject)
- [ ] If approved: Branch merged and deleted
- [ ] If changes requested: Agent addresses feedback
- [ ] If rejected: Issue created for follow-up

---

## Workflow A Summary

**Complete 9-Phase Pipeline:**

```
Phase 0: Task Analysis & Risk Assessment (2-5 min)
    ↓
Phase 1: Design & Contract Definition (15-30 min)
    ↓
Phase 2: Contract Validation & Code Generation (5-10 min)
    ↓
Phase 3: Implementation (Parallel: Backend + Frontend) (30-90 min)
    ↓
Phase 4: Code Review (10-15 min)
    ↓
Phase 5: Test Impact Analysis (10-20 min)
    ↓
Phase 6: Integration Validation (5-10 min)
    ↓
Phase 7: E2E Testing & Auto-Fix (10-30 min)
    ↓
Phase 8: Human Approval & Merge (5-15 min)
```

**Total Duration:** 2-4 hours (wall-clock time)
**Agent Calls:** 7-10
**Estimated Cost:** $5-$20 (using Sonnet for implementation, Haiku for analysis)

**Success Rate:** ~85% (based on initial estimates)
**Common Failures:** Integration issues (Phase 7), contract mismatches (Phase 6)

---

## Appendix: Quick Reference

### Phase Decision Tree

```
Code Review Fails (Phase 4)
├─ Design flaw → Return to Phase 1
├─ Contract violation → Return to Phase 2
├─ Implementation bug → Return to Phase 3
└─ Minor style → Auto-fix in Phase 4

Integration Validation Fails (Phase 6)
├─ Contract mismatch → Return to Phase 2
├─ Test failures → Return to Phase 3/5
├─ Type errors → Return to Phase 3
└─ Security issues → Return to Phase 3

E2E Tests Fail (Phase 7)
├─ Auto-fix (Attempt 1) → Re-run tests
├─ Auto-fix (Attempt 2) → Re-run tests
└─ Still failing → Escalate to human
```

### Success Metrics by Phase

| Phase | Primary Metric | Success Threshold |
|-------|---------------|-------------------|
| 0 | Risk assessment accuracy | Human approval |
| 1 | Design completeness | All sections filled, human approval |
| 2 | Type generation success | 100% (auto-fail if errors) |
| 3 | Test coverage | ≥80% |
| 4 | Security vulnerabilities | 0 Critical/High |
| 5 | Test pass rate | 100% |
| 6 | Contract compliance | 100% |
| 7 | E2E test pass rate | 100% (or auto-fixed) |
| 8 | Human approval | Explicit approval |

---

**Document Version:** 1.0 (COMPLETE)
**Last Updated:** 2025-11-14
**Status:** Ready for Use
