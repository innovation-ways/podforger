# Implementation Prompt: F029-Part1 - Direct Share Links (Database Schema & Backend Core)

**Feature ID**: F029-Part1
**Design Document**: `docs/design/F029-Part1-Share-Links-Database.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Direct Share Links for Episodes - Part 1: Database Schema & Backend Core
**Design Document**: `docs/design/F029-Part1-Share-Links-Database.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F029-Part1-Share-Links-Database.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/db_datamodel.md` (episodes table structure)
- [ ] `docs/api-design.md` (existing episode endpoints)

**Verify Understanding**:
- What is Part 1 trying to achieve?
  - Add share link fields to episodes table
  - Create ShareLinkService for token generation
  - Expose authenticated API endpoints for creating/revoking share links
- What modules are affected?
  - Backend (Database, Services, API)
- What are the acceptance criteria?
  - Users can generate unique share links for completed episodes
  - Share links can be revoked (disabled) and re-enabled
  - Episode ownership validated on all operations
  - 85%+ test coverage
- What are the critical verification points?
  - Database migration works (upgrade + downgrade)
  - API endpoints require authentication and authorization
  - Share tokens are unique and cryptographically random (UUID4)
  - docs/db_datamodel.md and docs/api-design.md updated

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
async def test_generate_share_link_for_completed_episode(test_db, sample_user, sample_episode):
    """Test share link generation for completed episode"""
    # Arrange
    service = ShareLinkService(test_db)
    sample_episode.status = "completed"
    test_db.add(sample_episode)
    await test_db.commit()

    # Act
    result = await service.generate_share_link(sample_episode.episode_id, sample_user)

    # Assert
    assert result.share_token is not None
    assert len(result.share_token) == 36  # UUID4 format
    assert result.share_enabled is True
    assert result.share_created_at is not None
    assert "podforger.com/share/" in result.share_url
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/services/test_share_link_service.py -v`
- Verify test fails with expected error (e.g., ImportError, AttributeError)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
import uuid
from datetime import datetime

async def generate_share_link(self, episode_id: int, user: User) -> ShareLinkResponse:
    episode = await self.db.get(Episode, episode_id)

    if not episode or episode.podcast.user_id != user.user_id:
        raise HTTPException(403, "Episode does not belong to user")

    if episode.status != "completed":
        raise HTTPException(400, "Only completed episodes can be shared")

    if not episode.share_token:
        episode.share_token = str(uuid.uuid4())
        episode.share_enabled = True
        episode.share_created_at = datetime.utcnow()
        await self.db.commit()

    return ShareLinkResponse(
        episode_id=episode.episode_id,
        share_token=episode.share_token,
        share_url=f"https://podforger.com/share/{episode.share_token}",
        share_enabled=episode.share_enabled,
        share_created_at=episode.share_created_at,
        share_view_count=episode.share_view_count
    )
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/services/test_share_link_service.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with validation, error handling, logging
import uuid
import structlog
from datetime import datetime, timezone
from typing import Optional

logger = structlog.get_logger(__name__)

async def generate_share_link(
    self,
    episode_id: int,
    user: User
) -> ShareLinkResponse:
    """
    Generate a shareable link for an episode.

    If episode already has a share link, returns existing link.
    If share was previously disabled, re-enables it.

    Args:
        episode_id: ID of the episode to share
        user: Authenticated user (must own the episode)

    Returns:
        ShareLinkResponse with share_token and share_url

    Raises:
        HTTPException(404): Episode not found
        HTTPException(403): Episode does not belong to user
        HTTPException(400): Episode status is not 'completed'
    """
    # Fetch episode with eager loading of podcast
    episode = await self._get_episode_with_ownership_check(episode_id, user)

    # Validate episode status
    if episode.status != "completed":
        logger.warning(
            "Share link generation failed: episode not completed",
            episode_id=episode_id,
            status=episode.status
        )
        raise HTTPException(
            status_code=400,
            detail="Only completed episodes can be shared"
        )

    # Check if share link already exists
    if episode.share_token and episode.share_enabled:
        logger.info(
            "Returning existing share link",
            episode_id=episode_id,
            share_token=episode.share_token
        )
        return self._build_share_link_response(episode, message="Share link already exists")

    # Re-enable if share link exists but is disabled
    if episode.share_token and not episode.share_enabled:
        episode.share_enabled = True
        await self.db.commit()
        await self.db.refresh(episode)

        logger.info(
            "Re-enabled existing share link",
            episode_id=episode_id,
            share_token=episode.share_token
        )
        return self._build_share_link_response(episode, message="Share link re-enabled")

    # Generate new share token
    episode.share_token = str(uuid.uuid4())
    episode.share_enabled = True
    episode.share_created_at = datetime.now(timezone.utc)

    await self.db.commit()
    await self.db.refresh(episode)

    logger.info(
        "Generated new share link",
        episode_id=episode_id,
        share_token=episode.share_token
    )

    return self._build_share_link_response(episode, message="Share link created successfully")
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract helper functions, reduce duplication
- Add documentation and logging

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration in `backend/alembic/versions/`
  - File name: `2025_11_09_1400_f029_part1_add_episode_share_fields.py`
  - Complete `upgrade()` function (add 5 columns + 2 indexes)
  - Complete `downgrade()` function (drop indexes + columns)
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md`:
  - Add share link fields section under episodes table
  - Document new indexes (idx_episodes_share_token, idx_episodes_share_enabled_views)
  - Update business rules section
- [ ] Update test database:
  - Verify tests run against new schema (no changes to conftest.py needed)

**Migration Template**:
```python
"""F029-Part1: Add episode share link fields

Revision ID: f029_part1_share_links
Revises: <previous_revision>
Create Date: 2025-11-09 14:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = 'f029_part1_share_links'
down_revision = '<previous_revision>'  # Update this!
branch_labels = None
depends_on = None

def upgrade():
    # Add columns
    op.add_column('episodes', sa.Column('share_token', sa.VARCHAR(100), nullable=True, unique=True))
    op.add_column('episodes', sa.Column('share_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('episodes', sa.Column('share_created_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('episodes', sa.Column('share_view_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('episodes', sa.Column('share_last_accessed_at', sa.TIMESTAMP(timezone=True), nullable=True))

    # Create indexes
    op.create_index('idx_episodes_share_token', 'episodes', ['share_token'], unique=False, postgresql_where=sa.text('share_token IS NOT NULL'))
    op.create_index('idx_episodes_share_enabled_views', 'episodes', ['share_enabled', sa.text('share_view_count DESC')], unique=False, postgresql_where=sa.text('share_enabled = true'))

def downgrade():
    # Drop indexes
    op.drop_index('idx_episodes_share_enabled_views', table_name='episodes')
    op.drop_index('idx_episodes_share_token', table_name='episodes')

    # Drop columns
    op.drop_column('episodes', 'share_last_accessed_at')
    op.drop_column('episodes', 'share_view_count')
    op.drop_column('episodes', 'share_created_at')
    op.drop_column('episodes', 'share_enabled')
    op.drop_column('episodes', 'share_token')
```

**VERIFICATION**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic current

# Verify docs updated
git diff docs/db_datamodel.md
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Document endpoints in `docs/api-design.md` BEFORE coding
- [ ] Ensure Backend URL exactly matches frontend URL patterns
  - Backend: `/api/v1/episodes/{episode_id}/share`
  - Frontend (Part 3): `/api/v1/episodes/{episode_id}/share`
- [ ] Use consistent path parameters: `{episode_id}` (integer)
- [ ] Document request/response schemas
- [ ] Document authentication requirements (JWT required)
- [ ] Add examples of requests/responses

**Endpoints to Document**:
1. `POST /api/v1/episodes/{episode_id}/share` - Generate share link
2. `DELETE /api/v1/episodes/{episode_id}/share` - Revoke share link
3. `GET /api/v1/episodes/{episode_id}/share` - Get share link status

**VERIFICATION**:
```bash
# Verify endpoints exist in backend
rg "@router\.(post|delete|get).*episodes.*share" backend/app/api/

# Verify documentation updated
git diff docs/api-design.md
```

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE** - No seed data required (share links generated dynamically).

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Write 15+ unit tests for ShareLinkService
- [ ] Write 10+ integration tests for API endpoints
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions)
- [ ] Test edge cases (re-enabling disabled share, concurrent views)
- [ ] Test authentication/authorization (episode ownership)
- [ ] No skipped tests

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (SQLAlchemy ORM, no raw SQL)
- [ ] Validate episode_id is positive integer
- [ ] Verify episode belongs to authenticated user (authorization)
- [ ] Verify episode status='completed' before allowing share
- [ ] Use UUID4 for share tokens (cryptographically random)
- [ ] Add authentication checks (JWT token required)
- [ ] No hardcoded secrets or URLs (use config)
- [ ] Run security scan: `bandit -r backend/app/services/share_link_service.py backend/app/api/v1/episodes.py`

**Example Secure Code**:
```python
# GOOD: Parameterized query via ORM
episode = await self.db.get(Episode, episode_id)

# GOOD: Authorization check
if episode.podcast.user_id != user.user_id:
    raise HTTPException(403, "Episode does not belong to user")

# GOOD: UUID4 token generation (cryptographically random)
import uuid
share_token = str(uuid.uuid4())

# BAD: String interpolation (SQL injection risk)
query = f"SELECT * FROM episodes WHERE id = {episode_id}"  # DON'T DO THIS
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F029-Part1-share-links-database
```

#### Step 2: Create Database Migration (TDD for schema)
```bash
# Create migration file
cd backend
alembic revision -m "F029-Part1: Add episode share link fields"

# Edit migration file: backend/alembic/versions/2025_11_09_*_f029_part1_*.py
# Add upgrade() and downgrade() logic (see template above)

# Test migration
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic current

# Re-apply migration
alembic upgrade head
```

#### Step 3: Update Episode Model
```bash
# Edit backend/app/models/episode.py
# Add share link fields to Episode model:

from sqlalchemy import Column, String, Boolean, Integer, TIMESTAMP

class Episode(Base):
    # ... existing fields ...

    # Share link fields (F029-Part1)
    share_token = Column(String(100), unique=True, nullable=True)
    share_enabled = Column(Boolean, nullable=False, default=False)
    share_created_at = Column(TIMESTAMP(timezone=True), nullable=True)
    share_view_count = Column(Integer, nullable=False, default=0)
    share_last_accessed_at = Column(TIMESTAMP(timezone=True), nullable=True)
```

#### Step 4: Create Pydantic Schemas
```bash
# Create backend/app/schemas/episode_sharing.py

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ShareLinkResponse(BaseModel):
    """Response schema for share link operations"""
    episode_id: int
    share_token: Optional[str]
    share_url: Optional[str]
    share_enabled: bool
    share_created_at: Optional[datetime]
    share_view_count: int = 0
    share_last_accessed_at: Optional[datetime] = None
    message: Optional[str] = None

    class Config:
        from_attributes = True
```

#### Step 5: Write Tests (RED Phase)
```bash
# Create test file: backend/tests/unit/services/test_share_link_service.py
# Write 15+ test cases (see design doc Section 5.1)
# Run tests: pytest tests/unit/services/test_share_link_service.py -v
# Verify tests FAIL (service doesn't exist yet)
```

#### Step 6: Write ShareLinkService (GREEN Phase)
```bash
# Create backend/app/services/share_link_service.py
# Implement all methods (see design doc Section 8.1)
# Run tests: pytest tests/unit/services/test_share_link_service.py -v
# Verify tests PASS
```

#### Step 7: Write Integration Tests (RED Phase)
```bash
# Create test file: backend/tests/integration/api/test_episode_sharing_api.py
# Write 10+ test cases (see design doc Section 5.2)
# Run tests: pytest tests/integration/api/test_episode_sharing_api.py -v
# Verify tests FAIL (endpoints don't exist yet)
```

#### Step 8: Add API Endpoints (GREEN Phase)
```bash
# Edit backend/app/api/v1/episodes.py
# Add 3 new endpoints:
#   - POST /api/v1/episodes/{episode_id}/share
#   - DELETE /api/v1/episodes/{episode_id}/share
#   - GET /api/v1/episodes/{episode_id}/share
# Run tests: pytest tests/integration/api/test_episode_sharing_api.py -v
# Verify tests PASS
```

#### Step 9: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add logging (structlog)
- Extract helper functions
- Add documentation (docstrings)
- Run tests again: `pytest -v`
- Verify tests still PASS

#### Step 10: Verify Coverage
```bash
pytest --cov=app/services/share_link_service --cov=app/api/v1/episodes --cov-report=term-missing
# Must show ≥ 85% coverage
```

#### Step 11: Run Linting & Type Checking
```bash
ruff check backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
mypy backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
```

#### Step 12: Run Security Scan
```bash
bandit -r backend/app/services/share_link_service.py backend/app/api/v1/episodes.py
# Must show no HIGH or CRITICAL issues
```

#### Step 13: Update Documentation
- [ ] Update `docs/db_datamodel.md` (add share link fields section under episodes)
- [ ] Update `docs/api-design.md` (add 3 new endpoints with full documentation)

#### Step 14: Commit Code
```bash
git add .
git commit -m "Implement F029-Part1: Direct Share Links (Database & Backend Core)

- Add share link fields to episodes table (share_token, share_enabled, etc.)
- Create ShareLinkService for token generation and validation
- Add API endpoints: POST/DELETE/GET /api/v1/episodes/{id}/share
- Add 15+ unit tests with 90%+ coverage
- Add 10+ integration tests for API endpoints
- Create Alembic migration with upgrade/downgrade
- Update docs/db_datamodel.md and docs/api-design.md

Tests: 25+ tests, 90%+ coverage
Security: Bandit scan clean
Performance: <200ms API response time"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
import structlog
from typing import Optional

logger = structlog.get_logger(__name__)

async def generate_share_link(
    self,
    episode_id: int,
    user: User
) -> ShareLinkResponse:
    """
    Generate a shareable link for an episode.

    If episode already has a share link, returns existing link.
    If share was previously disabled, re-enables it.

    Args:
        episode_id: ID of the episode to share
        user: Authenticated user (must own the episode)

    Returns:
        ShareLinkResponse with share_token and share_url

    Raises:
        HTTPException(404): Episode not found
        HTTPException(403): Episode does not belong to user
        HTTPException(400): Episode status is not 'completed'
    """
    logger.info("Generating share link", episode_id=episode_id, user_id=user.user_id)

    # Implementation
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode URLs (use config: `settings.BASE_URL`)
- Use string interpolation for SQL queries
- Skip database migration for schema changes
- Create endpoints without documenting in `docs/api-design.md`
- Modify database without updating `docs/db_datamodel.md`

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F029-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Database changes made (migration details)
- API endpoints added (3 endpoints)
- Test coverage achieved (should be 85%+)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/services/share_link_service.py` (NEW)
   - `backend/app/schemas/episode_sharing.py` (NEW)
   - `backend/app/api/v1/episodes.py` (MODIFIED - add 3 endpoints)
   - `backend/app/models/episode.py` (MODIFIED - add 5 fields)
   - `backend/alembic/versions/2025_11_09_*_f029_part1_*.py` (NEW - migration)
   - `backend/tests/unit/services/test_share_link_service.py` (NEW - 15+ tests)
   - `backend/tests/integration/api/test_episode_sharing_api.py` (NEW - 10+ tests)

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (episodes table share link fields)
   - Updated `docs/api-design.md` (3 new endpoints)

3. **Implementation Report**:
   - File: `docs/reports/F029-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output (≥85% coverage)
   - Linting results: `ruff check` output (no errors)
   - Type check: `mypy` output (no errors)
   - Security scan: `bandit` output (no HIGH/CRITICAL)
   - Migration test results (upgrade + downgrade successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 25+ tests)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade + downgrade tested)
✅ **API endpoints documented** (docs/api-design.md updated)
✅ **DB schema documented** (docs/db_datamodel.md updated)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F029-Part1 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (25+ tests)
- ✅ Database migration + docs (alembic + db_datamodel.md)
- ✅ API documentation (docs/api-design.md)
- ✅ Security best practices (UUID4 tokens, ownership checks)
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
