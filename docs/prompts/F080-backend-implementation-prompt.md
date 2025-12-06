# Backend Implementation Prompt: F080 - User Feedback & Communication System

**Feature ID**: F080
**Design Document**: `docs/design/DD-F080-Feedback-System.md`
**Target Agent**: Backend Implementation Agent
**Created**: 2025-12-06
**Workflow**: Workflow B - Phase 2 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- **Contract-First**: OpenAPI contract defined in Design Document Section 4.2
- **TDD Mandatory**: RED-GREEN-REFACTOR cycle required
- **Coverage Target**: 85%+ required

**Reference Documents**:
- Design Document: `docs/design/DD-F080-Feedback-System.md`
- OpenAPI Contract: Design Document Section 4.2
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

---

## Mission

You are an **AI Backend Implementation Agent** tasked with implementing the User Feedback & Communication System for PodForger.

**Goal**: Create a feedback submission system with:
- Database model for `feedback_submissions`
- Rate limiting (5/hour per IP or user_id)
- Public API for submissions
- Admin API for management
- Full test coverage (85%+)

---

## Required Reading (Read These FIRST)

Before writing any code, read these documents completely:

1. **Design Document**: `docs/design/DD-F080-Feedback-System.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Database Schema**: `docs/db_datamodel.md`
4. **Existing Code Reference**:
   - `backend/app/models/user_notification.py` - Pattern for new model
   - `backend/app/services/user_notification_service.py` - Service pattern
   - `backend/app/api/v1/notifications.py` - API route pattern
   - `backend/app/schemas/notification.py` - Schema pattern

---

## Implementation Tasks

### Task 1: Create Alembic Migration

**File**: `backend/alembic/versions/2025_12_06_1000_f080_feedback_submissions.py`

**Requirements**:
- Create `feedback_submissions` table per Design Document Section 3.1
- Include all indexes for performance
- Include status CHECK constraint
- Both upgrade() and downgrade() functions

```python
"""F080: Add feedback_submissions table

Revision ID: f080_feedback
Create Date: 2025-12-06
"""
from alembic import op
import sqlalchemy as sa

revision = 'f080_feedback'
down_revision = '...'  # Get from current head
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'feedback_submissions',
        sa.Column('feedback_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True),
        sa.Column('feedback_type', sa.String(50), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('subject', sa.String(500), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('product_interest', sa.String(100), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='new'),
        sa.Column('admin_notes', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=False),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('source_page', sa.String(500), nullable=True),
        sa.Column('created_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_date', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # Indexes
    op.create_index('idx_feedback_user_id', 'feedback_submissions', ['user_id'], postgresql_where=sa.text('user_id IS NOT NULL'))
    op.create_index('idx_feedback_status', 'feedback_submissions', ['status'])
    op.create_index('idx_feedback_type', 'feedback_submissions', ['feedback_type'])
    op.create_index('idx_feedback_email', 'feedback_submissions', ['email'])
    op.create_index('idx_feedback_created', 'feedback_submissions', ['created_date'], postgresql_ops={'created_date': 'DESC'})
    op.create_index('idx_feedback_rate_limit', 'feedback_submissions', ['ip_address', 'created_date'])

    # Status constraint
    op.create_check_constraint(
        'ck_feedback_status',
        'feedback_submissions',
        "status IN ('new', 'in_review', 'responded', 'resolved', 'archived', 'spam')"
    )

def downgrade() -> None:
    op.drop_table('feedback_submissions')
```

---

### Task 2: Create Model (TDD)

**File**: `backend/app/models/feedback_submission.py`
**Test File**: `backend/tests/unit/models/test_feedback_submission.py`

**Requirements** (from Design Document Section 5.1):
- Follow pattern from `user_notification.py`
- Type constants as class attributes
- VALID_STATUSES list
- `to_dict()` method

**TDD Workflow**:
1. **RED**: Write tests first
2. **GREEN**: Implement model
3. **REFACTOR**: Clean up

**Required Tests**:
```python
def test_feedback_submission_create():
    """Test creating a FeedbackSubmission instance"""

def test_feedback_submission_type_constants():
    """Test type constants are defined"""

def test_feedback_submission_status_constants():
    """Test status constants and VALID_STATUSES list"""

def test_feedback_submission_to_dict():
    """Test to_dict() returns correct structure"""

def test_feedback_submission_repr():
    """Test __repr__ returns readable string"""
```

---

### Task 3: Create Schemas (TDD)

**File**: `backend/app/schemas/feedback.py`
**Test File**: `backend/tests/unit/schemas/test_feedback_schema.py`

**Requirements**:
- CamelCase serialization using `serialization_alias`
- `FeedbackCreate`, `FeedbackUpdate`, `FeedbackRead`, `FeedbackDetailResponse`
- `FeedbackListResponse`, `AdminFeedbackListResponse`

```python
from pydantic import BaseModel, ConfigDict, Field, EmailStr
from typing import Optional
from datetime import datetime

class FeedbackCreate(BaseModel):
    """Request schema for creating feedback"""
    model_config = ConfigDict(populate_by_name=True)

    feedback_type: str = Field(..., alias="feedbackType")
    email: Optional[EmailStr] = None  # Required for anonymous, ignored for authenticated
    subject: Optional[str] = Field(None, max_length=500)
    message: str = Field(..., min_length=1, max_length=10000)
    product_interest: Optional[str] = Field(None, alias="productInterest", max_length=100)
    source_page: Optional[str] = Field(None, alias="sourcePage", max_length=500)

class FeedbackUpdate(BaseModel):
    """Request schema for updating feedback (admin)"""
    model_config = ConfigDict(populate_by_name=True)

    status: Optional[str] = None
    admin_notes: Optional[str] = Field(None, alias="adminNotes")

class FeedbackRead(BaseModel):
    """Response schema for user-facing feedback"""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    feedback_id: int = Field(..., serialization_alias="feedbackId")
    feedback_type: str = Field(..., serialization_alias="feedbackType")
    email: str
    subject: Optional[str] = None
    message: str
    product_interest: Optional[str] = Field(None, serialization_alias="productInterest")
    status: str
    created_date: datetime = Field(..., serialization_alias="createdDate")

class FeedbackDetailResponse(FeedbackRead):
    """Response schema for admin detail view"""
    admin_notes: Optional[str] = Field(None, serialization_alias="adminNotes")
    user_id: Optional[int] = Field(None, serialization_alias="userId")
    ip_address: str = Field(..., serialization_alias="ipAddress")
    user_agent: Optional[str] = Field(None, serialization_alias="userAgent")
    source_page: Optional[str] = Field(None, serialization_alias="sourcePage")
    updated_date: datetime = Field(..., serialization_alias="updatedDate")

class FeedbackSubmitResponse(BaseModel):
    """Response after submitting feedback"""
    feedback_id: int = Field(..., serialization_alias="feedbackId")
    message: str

class FeedbackListResponse(BaseModel):
    """Paginated list response"""
    submissions: list[FeedbackRead]
    total: int
    offset: int
    limit: int

class AdminFeedbackListResponse(BaseModel):
    """Admin paginated list with stats"""
    submissions: list[FeedbackDetailResponse]
    total: int
    offset: int
    limit: int
    stats: dict  # {byType: {...}, byStatus: {...}}
```

**Required Tests**:
```python
def test_feedback_create_valid():
    """Test FeedbackCreate with valid data"""

def test_feedback_create_without_email():
    """Test FeedbackCreate allows missing email (for authenticated users)"""

def test_feedback_create_message_length():
    """Test message min/max length validation"""

def test_feedback_update_partial():
    """Test FeedbackUpdate allows partial updates"""

def test_feedback_read_camel_case():
    """Test FeedbackRead outputs camelCase"""

def test_feedback_detail_response_includes_admin_fields():
    """Test FeedbackDetailResponse includes admin-only fields"""

def test_feedback_list_response_structure():
    """Test FeedbackListResponse has pagination fields"""
```

---

### Task 4: Create Rate Limiter (TDD)

**File**: `backend/app/services/feedback_rate_limiter.py`
**Test File**: `backend/tests/unit/services/test_feedback_rate_limiter.py`

**Requirements**:
- 5 submissions per hour per user_id (authenticated) or IP (anonymous)
- Query `feedback_submissions` table directly
- Return `True` if rate limited, `False` if allowed

```python
from datetime import datetime, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission


class FeedbackRateLimiter:
    """Rate limiter for feedback submissions."""

    MAX_SUBMISSIONS_PER_HOUR = 5

    async def is_rate_limited(
        self,
        session: AsyncSession,
        user_id: int | None,
        ip_address: str
    ) -> bool:
        """
        Check if user/IP is rate limited.

        Args:
            session: Database session
            user_id: User ID if authenticated, None if anonymous
            ip_address: Client IP address

        Returns:
            True if rate limited, False if allowed
        """
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)

        if user_id:
            # Check by user_id for authenticated users
            count = await session.scalar(
                select(func.count(FeedbackSubmission.feedback_id))
                .where(
                    FeedbackSubmission.user_id == user_id,
                    FeedbackSubmission.created_date >= one_hour_ago
                )
            )
        else:
            # Check by IP for anonymous users
            count = await session.scalar(
                select(func.count(FeedbackSubmission.feedback_id))
                .where(
                    FeedbackSubmission.ip_address == ip_address,
                    FeedbackSubmission.created_date >= one_hour_ago
                )
            )

        return (count or 0) >= self.MAX_SUBMISSIONS_PER_HOUR
```

**Required Tests**:
```python
def test_rate_limiter_allows_first_submission():
    """Test first submission is allowed"""

def test_rate_limiter_allows_up_to_five():
    """Test 5 submissions are allowed"""

def test_rate_limiter_blocks_sixth():
    """Test 6th submission is blocked"""

def test_rate_limiter_uses_user_id_for_authenticated():
    """Test authenticated users are limited by user_id"""

def test_rate_limiter_uses_ip_for_anonymous():
    """Test anonymous users are limited by IP"""

def test_rate_limiter_resets_after_hour():
    """Test rate limit resets after 1 hour"""
```

---

### Task 5: Create Feedback Service (TDD)

**File**: `backend/app/services/feedback_service.py`
**Test File**: `backend/tests/unit/services/test_feedback_service.py`

**Key Methods**:
- `create_submission(data, user_id, ip_address, user_agent)` - Create new
- `get_submission(feedback_id)` - Get by ID
- `get_user_submissions(user_id, limit, offset)` - User's own
- `get_all_submissions(filters, limit, offset)` - Admin list
- `update_submission(feedback_id, status, admin_notes)` - Admin update
- `get_stats()` - Count by type and status

**Required Tests**:
```python
def test_create_submission_anonymous():
    """Test creating submission for anonymous user"""

def test_create_submission_authenticated():
    """Test creating submission for authenticated user"""

def test_get_submission_by_id():
    """Test getting submission by ID"""

def test_get_user_submissions():
    """Test getting user's own submissions"""

def test_get_all_submissions_with_filters():
    """Test admin list with filters"""

def test_update_submission_status():
    """Test updating submission status"""

def test_update_submission_admin_notes():
    """Test updating admin notes"""

def test_get_stats():
    """Test getting stats by type and status"""
```

---

### Task 6: Create API Routes (TDD)

**Public Routes File**: `backend/app/api/v1/feedback.py`
**Admin Routes File**: `backend/app/api/admin_feedback.py`
**Test Files**: `backend/tests/integration/api/test_feedback_api.py`, `test_admin_feedback_api.py`

**Public Endpoints**:
```python
router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])

@router.post("/", response_model=FeedbackSubmitResponse, status_code=201)
async def submit_feedback(
    data: FeedbackCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
):
    """Submit feedback (public, rate limited)"""
    # Get IP from request
    # Check rate limit
    # For authenticated: use user's email
    # Create submission
    # Return response

@router.get("/my", response_model=FeedbackListResponse)
async def list_my_feedback(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List user's own feedback submissions (authenticated)"""
```

**Admin Endpoints**:
```python
router = APIRouter(prefix="/api/v1/admin/feedback", tags=["Admin - Feedback"])

@router.get("/", response_model=AdminFeedbackListResponse)
async def list_all_feedback(
    feedback_type: str | None = None,
    status: str | None = None,
    email: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """List all feedback with filters (admin only)"""

@router.get("/{feedback_id}", response_model=FeedbackDetailResponse)
async def get_feedback_detail(
    feedback_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Get feedback detail (admin only)"""

@router.patch("/{feedback_id}", response_model=FeedbackDetailResponse)
async def update_feedback(
    feedback_id: int,
    data: FeedbackUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user),
):
    """Update feedback status/notes (admin only)"""
```

**Required Integration Tests**:
```python
# test_feedback_api.py
async def test_submit_feedback_anonymous():
    """Test anonymous feedback submission"""

async def test_submit_feedback_authenticated():
    """Test authenticated feedback submission with auto-filled email"""

async def test_submit_feedback_rate_limited():
    """Test 429 response when rate limited"""

async def test_submit_feedback_validation_error():
    """Test 400 response for invalid data"""

async def test_list_my_feedback_requires_auth():
    """Test 401 for unauthenticated /my request"""

async def test_list_my_feedback():
    """Test listing user's own feedback"""

# test_admin_feedback_api.py
async def test_admin_list_feedback():
    """Test admin list endpoint"""

async def test_admin_list_feedback_with_filters():
    """Test admin list with type/status filters"""

async def test_admin_get_detail():
    """Test admin detail endpoint"""

async def test_admin_update_status():
    """Test admin status update"""

async def test_admin_requires_admin_role():
    """Test 403 for non-admin user"""
```

---

### Task 7: Update Existing Files

**1. `backend/app/models/__init__.py`**:
```python
from app.models.feedback_submission import FeedbackSubmission
```

**2. `backend/app/models/user.py`**:
Add relationship:
```python
feedback_submissions = relationship("FeedbackSubmission", back_populates="user")
```

**3. `backend/app/api/v1/__init__.py`**:
```python
from app.api.v1.feedback import router as feedback_router
# Add to router list
```

**4. `backend/app/api/admin.py`**:
```python
from app.api.admin_feedback import router as admin_feedback_router
# Add to admin router
```

---

### Task 8: Update db_datamodel.md

Add the `feedback_submissions` table documentation per Design Document Section 3.2.

Update table count: 54 → 55

---

## Implementation Workflow

```
Step 1: Create Feature Branch
git checkout -b feature/F080-feedback-backend

Step 2: Create Migration
alembic revision -m "F080: Add feedback_submissions table"
# Implement upgrade() and downgrade()
alembic upgrade head

Step 3: RED Phase - Write Failing Tests
# Write ALL tests first for:
# - Model, Schemas, Rate Limiter, Service, API

Step 4: GREEN Phase - Implement to Pass Tests
# Implement in order:
# 1. Model
# 2. Schemas
# 3. Rate Limiter
# 4. Service
# 5. API Routes
# 6. Register routers

Step 5: REFACTOR Phase - Clean Up
# Add docstrings, type hints, clean imports

Step 6: Update Documentation
# Update db_datamodel.md with feedback_submissions table

Step 7: Verify
pytest backend/tests/unit/ -v --cov=backend/app --cov-report=term-missing
pytest backend/tests/integration/api/test_feedback_api.py -v
pytest backend/tests/integration/api/test_admin_feedback_api.py -v
ruff check backend/
mypy backend/
bandit -r backend/app/

Step 8: Generate Report
# Create docs/reports/F080-backend-implementation-report.md
```

---

## Critical Requirements Checklist

### Must Complete (AUTO-FAIL if missing):
- [ ] Tests written BEFORE implementation (TDD)
- [ ] Test coverage >= 85% for new code
- [ ] All tests passing
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)
- [ ] No security issues (bandit scan clean)
- [ ] Response matches OpenAPI schema (camelCase)
- [ ] Rate limiting works correctly
- [ ] db_datamodel.md updated in same commit

### Forbidden Practices (DO NOT DO):
- ❌ Skip writing tests
- ❌ Write implementation before tests
- ❌ Leave TODO comments
- ❌ Use enum for feedback_type (must be free string VARCHAR)
- ❌ Use UUID for feedback_id (must be SERIAL integer)
- ❌ Forget to update db_datamodel.md
- ❌ Create N+1 queries

---

## Output Deliverables

1. **New Files Created**:
   - `backend/alembic/versions/2025_12_06_1000_f080_feedback_submissions.py`
   - `backend/app/models/feedback_submission.py`
   - `backend/app/schemas/feedback.py`
   - `backend/app/services/feedback_service.py`
   - `backend/app/services/feedback_rate_limiter.py`
   - `backend/app/api/v1/feedback.py`
   - `backend/app/api/admin_feedback.py`
   - `backend/tests/unit/models/test_feedback_submission.py`
   - `backend/tests/unit/services/test_feedback_service.py`
   - `backend/tests/unit/services/test_feedback_rate_limiter.py`
   - `backend/tests/unit/schemas/test_feedback_schema.py`
   - `backend/tests/integration/api/test_feedback_api.py`
   - `backend/tests/integration/api/test_admin_feedback_api.py`

2. **Files Modified**:
   - `backend/app/models/__init__.py`
   - `backend/app/models/user.py`
   - `backend/app/api/v1/__init__.py`
   - `backend/app/api/admin.py`
   - `docs/db_datamodel.md`

3. **Verification Results**:
   - pytest output with coverage
   - ruff check output
   - mypy check output
   - bandit scan output

4. **Implementation Report**:
   - `docs/reports/F080-backend-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:
- All tests pass (100% pass rate)
- Test coverage >= 85%
- No linting errors
- No type errors
- No security issues
- API responses match OpenAPI schema (camelCase)
- Rate limiting works (5/hour per IP or user_id)
- db_datamodel.md updated correctly
