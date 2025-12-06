# DD-F080: User Feedback & Communication System

**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-06
**Last Updated**: 2025-12-06
**Estimated Effort**: 3-4 days

---

## 1. Executive Summary

This design document specifies a feedback and communication system allowing both registered and anonymous users to submit feedback, subscribe to newsletters, join waitlists for upcoming features, and report issues.

### 1.1 Problem Statement

PodForger lacks a mechanism for users to:
- Provide feedback on the platform
- Subscribe to product newsletters
- Express interest in upcoming features (e.g., "Creator Tier")
- Report issues or get in touch with the team

### 1.2 Solution Overview

1. Create `feedback_submissions` table for storing all user communications
2. Public API endpoint for submissions (with rate limiting)
3. Admin panel for viewing, filtering, and managing submissions
4. Reusable frontend component (`FeedbackButton`) for flexible placement
5. Support both authenticated and anonymous submissions

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | Anonymous users can submit feedback with email | P0 |
| FR-02 | Authenticated users auto-fill email from account | P0 |
| FR-03 | Multiple feedback types: feedback, newsletter, waitlist, contact, issue | P0 |
| FR-04 | Rate limiting: 5 submissions/hour per IP (anon) or user_id (auth) | P0 |
| FR-05 | Admin can view all submissions with filters | P0 |
| FR-06 | Admin can update status and add notes | P1 |
| FR-07 | Waitlist type captures product_interest field | P1 |
| FR-08 | Reusable FeedbackButton component for any page | P1 |
| FR-09 | Users can view their own submission history | P2 |

### 2.2 Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | 85%+ test coverage for new code |
| NFR-02 | API contracts documented in OpenAPI |
| NFR-03 | Database changes via Alembic migration |
| NFR-04 | db_datamodel.md updated in same commit as migration |
| NFR-05 | TDD mandatory (RED-GREEN-REFACTOR) |

---

## 3. Database Schema Changes

### 3.1 New Table: `feedback_submissions`

```sql
CREATE TABLE feedback_submissions (
    -- Primary Key
    feedback_id         SERIAL PRIMARY KEY,

    -- User Association (nullable for anonymous)
    user_id             INTEGER NULL REFERENCES users(user_id) ON DELETE SET NULL,

    -- Core Fields
    feedback_type       VARCHAR(50) NOT NULL,      -- free string, not enum
    email               VARCHAR(255) NOT NULL,
    subject             VARCHAR(500) NULL,
    message             TEXT NOT NULL,
    product_interest    VARCHAR(100) NULL,         -- for 'waitlist' type

    -- Admin Management
    status              VARCHAR(20) NOT NULL DEFAULT 'new',
    admin_notes         TEXT NULL,

    -- Rate Limiting & Debugging
    ip_address          VARCHAR(45) NOT NULL,      -- supports IPv6
    user_agent          VARCHAR(500) NULL,
    source_page         VARCHAR(500) NULL,

    -- Timestamps
    created_date        TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_date        TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_feedback_user_id ON feedback_submissions(user_id) WHERE user_id IS NOT NULL;
CREATE INDEX idx_feedback_status ON feedback_submissions(status);
CREATE INDEX idx_feedback_type ON feedback_submissions(feedback_type);
CREATE INDEX idx_feedback_email ON feedback_submissions(email);
CREATE INDEX idx_feedback_created ON feedback_submissions(created_date DESC);
CREATE INDEX idx_feedback_rate_limit ON feedback_submissions(ip_address, created_date);

-- Status constraint
ALTER TABLE feedback_submissions ADD CONSTRAINT ck_feedback_status
    CHECK (status IN ('new', 'in_review', 'responded', 'resolved', 'archived', 'spam'));
```

### 3.2 db_datamodel.md Update

Add to Authentication & User Management section (table count: 54 → 55):

```markdown
#### Table: `feedback_submissions`
- **Type**: Table
- **Description**: User feedback, newsletter subscriptions, waitlists, and issue reports

**Fields**:
| Field              | Type                     | Nullable | Default  | Description                              |
|--------------------|--------------------------|----------|----------|------------------------------------------|
| feedback_id        | INTEGER (PK)             | NO       | auto     | Primary key                              |
| user_id            | INTEGER (FK)             | YES      | NULL     | User ID if authenticated                 |
| feedback_type      | VARCHAR(50)              | NO       | -        | Type: feedback, newsletter, waitlist, etc |
| email              | VARCHAR(255)             | NO       | -        | Contact email                            |
| subject            | VARCHAR(500)             | YES      | NULL     | Optional subject line                    |
| message            | TEXT                     | NO       | -        | Message content                          |
| product_interest   | VARCHAR(100)             | YES      | NULL     | Product interest for waitlist            |
| status             | VARCHAR(20)              | NO       | 'new'    | Workflow status                          |
| admin_notes        | TEXT                     | YES      | NULL     | Admin notes/comments                     |
| ip_address         | VARCHAR(45)              | NO       | -        | IP for rate limiting                     |
| user_agent         | VARCHAR(500)             | YES      | NULL     | Browser user agent                       |
| source_page        | VARCHAR(500)             | YES      | NULL     | Page where submitted                     |
| created_date       | TIMESTAMP WITH TIME ZONE | NO       | now()    | Creation timestamp                       |
| updated_date       | TIMESTAMP WITH TIME ZONE | NO       | now()    | Last update timestamp                    |

**Indexes**:
- PRIMARY KEY: `pk_feedback_submissions` on (feedback_id)
- INDEX: `idx_feedback_user_id` on (user_id) WHERE user_id IS NOT NULL
- INDEX: `idx_feedback_status` on (status)
- INDEX: `idx_feedback_type` on (feedback_type)
- INDEX: `idx_feedback_email` on (email)
- INDEX: `idx_feedback_created` on (created_date DESC)
- INDEX: `idx_feedback_rate_limit` on (ip_address, created_date)

**Constraints**:
- CHECK: `ck_feedback_status` - status IN ('new', 'in_review', 'responded', 'resolved', 'archived', 'spam')

**Foreign Keys**:
- user_id → users(user_id) ON DELETE SET NULL
```

---

## 4. API Specification

### 4.1 Endpoints Overview

| Method | Endpoint | Auth | Purpose |
|--------|----------|------|---------|
| POST | `/api/v1/feedback` | Optional | Submit feedback |
| GET | `/api/v1/feedback/my` | Required | List own submissions |
| GET | `/api/v1/admin/feedback` | Admin | List all with filters |
| GET | `/api/v1/admin/feedback/{id}` | Admin | Get detail |
| PATCH | `/api/v1/admin/feedback/{id}` | Admin | Update status/notes |

### 4.2 OpenAPI 3.0.3 Contract

```yaml
openapi: 3.0.3
info:
  title: PodForger Feedback API
  version: 1.0.0

paths:
  /api/v1/feedback:
    post:
      operationId: submitFeedback
      summary: Submit feedback
      description: |
        Submit feedback from any user (anonymous or authenticated).
        Rate limited to 5 submissions per hour per IP (anonymous) or user_id (authenticated).
        For authenticated users, email is taken from their account.
      tags: [Feedback]
      security:
        - cookieAuth: []
        - {}  # Also allows unauthenticated
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/FeedbackCreate'
      responses:
        '201':
          description: Feedback submitted successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/FeedbackSubmitResponse'
        '400':
          description: Validation error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
        '429':
          description: Rate limit exceeded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'

  /api/v1/feedback/my:
    get:
      operationId: listMyFeedback
      summary: List user's own feedback submissions
      tags: [Feedback]
      security:
        - cookieAuth: []
      parameters:
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
            maximum: 100
        - name: offset
          in: query
          schema:
            type: integer
            default: 0
      responses:
        '200':
          description: List of user's feedback submissions
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/FeedbackListResponse'
        '401':
          description: Authentication required

  /api/v1/admin/feedback:
    get:
      operationId: listAllFeedback
      summary: List all feedback with filters (admin only)
      tags: [Admin - Feedback]
      security:
        - cookieAuth: []
      parameters:
        - name: feedback_type
          in: query
          schema:
            type: string
        - name: status
          in: query
          schema:
            type: string
            enum: [new, in_review, responded, resolved, archived, spam]
        - name: email
          in: query
          schema:
            type: string
        - name: date_from
          in: query
          schema:
            type: string
            format: date
        - name: date_to
          in: query
          schema:
            type: string
            format: date
        - name: limit
          in: query
          schema:
            type: integer
            default: 25
            maximum: 100
        - name: offset
          in: query
          schema:
            type: integer
            default: 0
      responses:
        '200':
          description: Paginated feedback list with stats
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AdminFeedbackListResponse'
        '403':
          description: Admin access required

  /api/v1/admin/feedback/{feedback_id}:
    get:
      operationId: getFeedbackDetail
      summary: Get feedback details (admin only)
      tags: [Admin - Feedback]
      security:
        - cookieAuth: []
      parameters:
        - name: feedback_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        '200':
          description: Feedback details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/FeedbackDetailResponse'
        '404':
          description: Feedback not found

    patch:
      operationId: updateFeedback
      summary: Update feedback status and notes (admin only)
      tags: [Admin - Feedback]
      security:
        - cookieAuth: []
      parameters:
        - name: feedback_id
          in: path
          required: true
          schema:
            type: integer
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/FeedbackUpdate'
      responses:
        '200':
          description: Updated feedback
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/FeedbackDetailResponse'
        '404':
          description: Feedback not found

components:
  securitySchemes:
    cookieAuth:
      type: apiKey
      in: cookie
      name: next-auth.session-token

  schemas:
    FeedbackCreate:
      type: object
      required:
        - feedbackType
        - message
      properties:
        feedbackType:
          type: string
          description: Type of feedback (feedback, newsletter, waitlist, contact, issue)
          example: "feedback"
        email:
          type: string
          format: email
          description: Contact email (required for anonymous, ignored for authenticated)
        subject:
          type: string
          maxLength: 500
          description: Optional subject line
        message:
          type: string
          minLength: 1
          maxLength: 10000
          description: Feedback message content
        productInterest:
          type: string
          maxLength: 100
          description: Product interest (for waitlist type, e.g., 'creator_tier')
        sourcePage:
          type: string
          maxLength: 500
          description: Page where feedback was submitted

    FeedbackSubmitResponse:
      type: object
      properties:
        feedbackId:
          type: integer
        message:
          type: string
          example: "Thank you for your feedback!"

    FeedbackRead:
      type: object
      properties:
        feedbackId:
          type: integer
        feedbackType:
          type: string
        email:
          type: string
        subject:
          type: string
          nullable: true
        message:
          type: string
        productInterest:
          type: string
          nullable: true
        status:
          type: string
        createdDate:
          type: string
          format: date-time

    FeedbackDetailResponse:
      type: object
      properties:
        feedbackId:
          type: integer
        feedbackType:
          type: string
        email:
          type: string
        subject:
          type: string
          nullable: true
        message:
          type: string
        productInterest:
          type: string
          nullable: true
        status:
          type: string
        adminNotes:
          type: string
          nullable: true
        userId:
          type: integer
          nullable: true
        ipAddress:
          type: string
        userAgent:
          type: string
          nullable: true
        sourcePage:
          type: string
          nullable: true
        createdDate:
          type: string
          format: date-time
        updatedDate:
          type: string
          format: date-time

    FeedbackUpdate:
      type: object
      properties:
        status:
          type: string
          enum: [new, in_review, responded, resolved, archived, spam]
        adminNotes:
          type: string

    FeedbackListResponse:
      type: object
      properties:
        submissions:
          type: array
          items:
            $ref: '#/components/schemas/FeedbackRead'
        total:
          type: integer
        offset:
          type: integer
        limit:
          type: integer

    AdminFeedbackListResponse:
      type: object
      properties:
        submissions:
          type: array
          items:
            $ref: '#/components/schemas/FeedbackDetailResponse'
        total:
          type: integer
        offset:
          type: integer
        limit:
          type: integer
        stats:
          type: object
          properties:
            byType:
              type: object
              additionalProperties:
                type: integer
            byStatus:
              type: object
              additionalProperties:
                type: integer

    ErrorResponse:
      type: object
      properties:
        detail:
          type: string
```

### 4.3 TypeScript Types

```typescript
// frontend/src/types/api/feedback.generated.ts

export type FeedbackStatus = 'new' | 'in_review' | 'responded' | 'resolved' | 'archived' | 'spam';

export interface FeedbackCreate {
  feedbackType: string;
  email?: string;
  subject?: string;
  message: string;
  productInterest?: string;
  sourcePage?: string;
}

export interface FeedbackSubmitResponse {
  feedbackId: number;
  message: string;
}

export interface FeedbackRead {
  feedbackId: number;
  feedbackType: string;
  email: string;
  subject: string | null;
  message: string;
  productInterest: string | null;
  status: FeedbackStatus;
  createdDate: string;
}

export interface FeedbackDetailResponse extends FeedbackRead {
  adminNotes: string | null;
  userId: number | null;
  ipAddress: string;
  userAgent: string | null;
  sourcePage: string | null;
  updatedDate: string;
}

export interface FeedbackUpdate {
  status?: FeedbackStatus;
  adminNotes?: string;
}

export interface FeedbackListResponse {
  submissions: FeedbackRead[];
  total: number;
  offset: number;
  limit: number;
}

export interface AdminFeedbackListResponse {
  submissions: FeedbackDetailResponse[];
  total: number;
  offset: number;
  limit: number;
  stats: {
    byType: Record<string, number>;
    byStatus: Record<FeedbackStatus, number>;
  };
}

export interface FeedbackQueryParams {
  feedbackType?: string;
  status?: FeedbackStatus;
  email?: string;
  dateFrom?: string;
  dateTo?: string;
  limit?: number;
  offset?: number;
}
```

---

## 5. Backend Implementation

### 5.1 Model

**Location**: `backend/app/models/feedback_submission.py`

```python
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class FeedbackSubmission(Base):
    """User feedback, newsletter subscriptions, waitlists, and issue reports."""

    __tablename__ = "feedback_submissions"

    # Primary Key
    feedback_id = Column(Integer, primary_key=True, autoincrement=True)

    # User Association
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True, index=True)

    # Core Fields
    feedback_type = Column(String(50), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    subject = Column(String(500), nullable=True)
    message = Column(Text, nullable=False)
    product_interest = Column(String(100), nullable=True)

    # Admin Management
    status = Column(String(20), nullable=False, server_default="new", index=True)
    admin_notes = Column(Text, nullable=True)

    # Rate Limiting & Debugging
    ip_address = Column(String(45), nullable=False)
    user_agent = Column(String(500), nullable=True)
    source_page = Column(String(500), nullable=True)

    # Timestamps
    created_date = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    updated_date = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationship
    user = relationship("User", back_populates="feedback_submissions")

    # Type constants (common values, not enforced)
    TYPE_FEEDBACK = "feedback"
    TYPE_NEWSLETTER = "newsletter"
    TYPE_WAITLIST = "waitlist"
    TYPE_CONTACT = "contact"
    TYPE_ISSUE = "issue"

    # Status constants
    STATUS_NEW = "new"
    STATUS_IN_REVIEW = "in_review"
    STATUS_RESPONDED = "responded"
    STATUS_RESOLVED = "resolved"
    STATUS_ARCHIVED = "archived"
    STATUS_SPAM = "spam"

    VALID_STATUSES = [STATUS_NEW, STATUS_IN_REVIEW, STATUS_RESPONDED, STATUS_RESOLVED, STATUS_ARCHIVED, STATUS_SPAM]
```

### 5.2 Service

**Location**: `backend/app/services/feedback_service.py`

Key methods:
- `create_submission(data, user_id, ip_address, user_agent)` - Create new submission
- `check_rate_limit(user_id, ip_address)` - Check if rate limited
- `get_submissions(filters, limit, offset)` - Admin list with filters
- `get_user_submissions(user_id, limit, offset)` - User's own submissions
- `update_submission(feedback_id, status, admin_notes)` - Admin update
- `get_stats()` - Count by type and status

### 5.3 Rate Limiter

**Location**: `backend/app/services/feedback_rate_limiter.py`

```python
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

        Rate limit: 5 submissions per hour per user_id (if authenticated)
        or per IP address (if anonymous).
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

        return count >= self.MAX_SUBMISSIONS_PER_HOUR
```

---

## 6. Frontend Implementation

### 6.1 FeedbackButton Component

**Location**: `frontend/components/feedback/FeedbackButton.tsx`

```tsx
interface FeedbackButtonProps {
  type?: string;              // Default: 'feedback'
  productInterest?: string;   // For waitlist type
  buttonText?: string;        // Default: 'Send Feedback'
  variant?: 'default' | 'outline' | 'ghost' | 'link';
  size?: 'default' | 'sm' | 'lg' | 'icon';
  className?: string;
  children?: React.ReactNode;
}

export function FeedbackButton({
  type = 'feedback',
  productInterest,
  buttonText,
  variant = 'default',
  size = 'default',
  className,
  children
}: FeedbackButtonProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Button
        variant={variant}
        size={size}
        onClick={() => setIsOpen(true)}
        className={className}
      >
        {children ?? (
          <>
            <MessageSquare className="h-4 w-4 mr-2" />
            {buttonText ?? 'Send Feedback'}
          </>
        )}
      </Button>
      <FeedbackModal
        open={isOpen}
        onOpenChange={setIsOpen}
        feedbackType={type}
        productInterest={productInterest}
      />
    </>
  );
}
```

### 6.2 Form Fields by Type

| Type | Fields |
|------|--------|
| `feedback` | email (auto-fill if auth), message |
| `newsletter` | email (auto-fill if auth), consent checkbox |
| `waitlist` | email (auto-fill if auth), message (optional), hidden productInterest |
| `contact` | email (auto-fill if auth), subject, message |
| `issue` | email (auto-fill if auth), subject, message |

### 6.3 Admin Panel Integration

**Location**: `frontend/src/admin/resources/feedback/`

Files:
- `FeedbackList.tsx` - Datagrid with filters
- `FeedbackShow.tsx` - Detail view
- `FeedbackEdit.tsx` - Status/notes editing
- `index.ts` - Resource registration

---

## 7. Test Requirements

### 7.1 Backend Unit Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `test_feedback_submission.py` | Model creation, to_dict, constants |
| `test_feedback_service.py` | CRUD operations, validation |
| `test_feedback_rate_limiter.py` | Rate limit logic (allow/deny) |
| `test_feedback_schema.py` | Schema validation, serialization |

### 7.2 Backend Integration Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `test_feedback_api.py` | POST (anon/auth), GET my, rate limit, validation |
| `test_admin_feedback_api.py` | List, detail, update, filters, 403 |

### 7.3 Frontend Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `FeedbackButton.test.tsx` | Renders, opens modal, passes type |
| `FeedbackForm.test.tsx` | Fields by type, email auto-fill, validation |
| `useFeedback.test.ts` | Mutation, error handling |
| `feedback.spec.ts` | E2E: anonymous submit, authenticated submit |

---

## 8. Security Considerations

| Risk | Mitigation |
|------|------------|
| Spam submissions | Rate limiting (5/hour per IP or user) |
| Email harvesting | Admin-only access to email list |
| XSS in messages | Frontend escaping, no HTML rendering |
| SQL injection | SQLAlchemy ORM (parameterized queries) |
| Unauthorized admin access | Admin role check on all admin endpoints |

---

## 9. Implementation Plan

### Phase 1: Backend (Day 1)
1. Create Alembic migration
2. Create model (`feedback_submission.py`)
3. Create schemas (`feedback.py`)
4. Create rate limiter service
5. Create feedback service
6. Create API routes
7. Unit + integration tests
8. Update db_datamodel.md

### Phase 2: Frontend (Day 2)
1. Create TypeScript types
2. Create API client
3. Create useFeedback hook
4. Create FeedbackButton, FeedbackForm, FeedbackModal
5. Unit tests for components/hooks
6. Add to dashboard navbar

### Phase 3: Admin Panel (Day 3)
1. Create FeedbackList, FeedbackShow, FeedbackEdit
2. Register resource in React Admin
3. E2E tests

### Phase 4: Review (Day 4)
1. Code review
2. Fix issues
3. Final testing

---

## 10. Files to Create

### Backend (13 files)
1. `backend/alembic/versions/2025_12_06_1000_f080_feedback_submissions.py`
2. `backend/app/models/feedback_submission.py`
3. `backend/app/schemas/feedback.py`
4. `backend/app/services/feedback_service.py`
5. `backend/app/services/feedback_rate_limiter.py`
6. `backend/app/api/v1/feedback.py`
7. `backend/app/api/admin_feedback.py`
8. `backend/tests/unit/models/test_feedback_submission.py`
9. `backend/tests/unit/services/test_feedback_service.py`
10. `backend/tests/unit/services/test_feedback_rate_limiter.py`
11. `backend/tests/unit/schemas/test_feedback_schema.py`
12. `backend/tests/integration/api/test_feedback_api.py`
13. `backend/tests/integration/api/test_admin_feedback_api.py`

### Frontend (15 files)
14. `frontend/src/types/api/feedback.generated.ts`
15. `frontend/lib/api/feedback.ts`
16. `frontend/lib/hooks/useFeedback.ts`
17. `frontend/components/feedback/FeedbackButton.tsx`
18. `frontend/components/feedback/FeedbackForm.tsx`
19. `frontend/components/feedback/FeedbackModal.tsx`
20. `frontend/components/feedback/index.ts`
21. `frontend/src/admin/resources/feedback/FeedbackList.tsx`
22. `frontend/src/admin/resources/feedback/FeedbackShow.tsx`
23. `frontend/src/admin/resources/feedback/FeedbackEdit.tsx`
24. `frontend/src/admin/resources/feedback/index.ts`
25. `frontend/tests/unit/components/feedback/FeedbackButton.test.tsx`
26. `frontend/tests/unit/components/feedback/FeedbackForm.test.tsx`
27. `frontend/tests/unit/hooks/useFeedback.test.ts`
28. `frontend/tests/e2e/specs/feedback.spec.ts`

---

## 11. Files to Modify

1. `docs/db_datamodel.md` - Add feedback_submissions table
2. `backend/app/models/__init__.py` - Export FeedbackSubmission
3. `backend/app/models/user.py` - Add feedback_submissions relationship
4. `backend/app/api/v1/__init__.py` - Register feedback router
5. `backend/app/api/admin.py` - Register admin feedback router
6. `frontend/src/admin/App.tsx` - Add feedback resource
7. Dashboard layout component - Add FeedbackButton to navbar

---

## 12. Acceptance Criteria

- [ ] Anonymous users can submit feedback with email
- [ ] Authenticated users have email auto-filled
- [ ] Rate limiting prevents > 5 submissions/hour
- [ ] Admin can view, filter, and update submissions
- [ ] FeedbackButton can be placed anywhere in the app
- [ ] All tests passing with 85%+ coverage
- [ ] db_datamodel.md updated
- [ ] No linting/type errors

---

## 13. References

- Implementation Prompts: `docs/prompts/F080-*.md`
- Similar Feature: DD-F060 (user_notifications table pattern)
- React Admin Pattern: `frontend/src/admin/resources/users/`
