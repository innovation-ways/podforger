# F092 Code Review Prompt

**Feature**: F092 - User Profile Deletion (Soft Delete)
**Design Document**: `docs/design/DD-F092-User-Profile-Deletion.md`

---

## Review Scope

This review covers both backend and frontend implementation of F092:
- **Backend**: Database migration, User model, Deletion service, API endpoints
- **Frontend**: DeleteAccountSection component, API integration, Settings page

---

## Review Checklist

### Design Compliance

- [ ] **Design document followed**: Implementation matches DD-F092 specifications
- [ ] **Soft delete pattern**: Data preserved but made inaccessible
- [ ] **Email modification**: Uses `_delYYMMDD` suffix format
- [ ] **Cascade operations**: All related data handled correctly
- [ ] **Security requirements**: Password verification, confirmation text

---

### Backend Review

#### Database Migration

**Files to Review**:
- `backend/alembic/versions/2025_12_19_*_f092_user_profile_deletion.py`

**Review Criteria**:
- [ ] UserStatus enum created with all 5 values (active, deleted, suspended, under_review, reported)
- [ ] `deleted_at` column added as TIMESTAMP WITH TIME ZONE, nullable
- [ ] `status` column added with NOT NULL and default 'active'
- [ ] Partial indexes created for efficient queries
- [ ] Existing users updated based on is_active value
- [ ] downgrade() function completely reverses changes
- [ ] Migration tested both ways (upgrade + downgrade)

```bash
# Verify migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

#### User Model Updates

**Files to Review**:
- `backend/app/models/user.py`

**Review Criteria**:
- [ ] `UserStatus` enum class defined with correct values
- [ ] `deleted_at` field with proper type (TIMESTAMP with timezone)
- [ ] `status` field with enum type and server_default
- [ ] Type hints present for both new fields
- [ ] Docstrings explain field purpose

#### Deletion Schemas

**Files to Review**:
- `backend/app/schemas/user_deletion.py`

**Review Criteria**:
- [ ] `DeleteAccountRequest` has password and confirmation fields
- [ ] `confirmation` field has validator for exact match "DELETE MY ACCOUNT"
- [ ] `DeleteAccountResponse` has success, message, deleted_at
- [ ] `DeletionStatusResponse` has all admin-visible fields
- [ ] All fields have proper type annotations
- [ ] Field descriptions for OpenAPI documentation

#### Deletion Service

**Files to Review**:
- `backend/app/services/user_deletion_service.py`

**Review Criteria**:
- [ ] Password verification using `verify_password()`
- [ ] Active subscription check before deletion
- [ ] Email modified with correct date suffix format
- [ ] User status set to DELETED
- [ ] User is_active set to False
- [ ] hashed_password cleared (empty string)
- [ ] All podcasts status set to 'deleted'
- [ ] All episodes status set to 'deleted'
- [ ] All schedules disabled (is_active = False)
- [ ] User's podcast subscriptions removed
- [ ] Subscriptions to user's podcasts removed
- [ ] Password reset tokens deleted
- [ ] Proper transaction handling (atomicity)
- [ ] Audit log entry created
- [ ] Async/await used correctly throughout
- [ ] No N+1 query issues (use batch updates)

```python
# Verify batch update pattern used
# Wrong:
for podcast in user.podcasts:
    podcast.status = 'deleted'

# Right:
await db.execute(
    update(Podcast).where(Podcast.user_id == user_id).values(status='deleted')
)
```

#### API Endpoints

**Files to Review**:
- `backend/app/api/v1/user_profile.py` (or `users.py`)
- `backend/app/api/v1/admin/users.py`

**Review Criteria**:
- [ ] DELETE `/users/me/account` endpoint exists
- [ ] Requires authentication
- [ ] Returns correct status codes (200, 400, 401, 403, 409)
- [ ] Admin endpoint for deletion status exists
- [ ] Admin endpoint requires admin role
- [ ] OpenAPI documentation complete
- [ ] Error messages are user-friendly

#### Query Filter Updates

**Files to Review**:
- `backend/app/services/public_podcast_service.py`
- `backend/app/api/v1/public_podcasts.py`

**Review Criteria**:
- [ ] Public podcast queries filter `User.status == 'active'`
- [ ] Deleted user content returns 404
- [ ] Search excludes deleted user content

---

### Frontend Review

#### TypeScript Types

**Files to Review**:
- `frontend/src/types/api/user-deletion.generated.ts`

**Review Criteria**:
- [ ] Types match backend schemas exactly
- [ ] Union types used for status enum
- [ ] Optional fields marked with `| null`

#### API Client

**Files to Review**:
- `frontend/lib/api/user-deletion.ts`

**Review Criteria**:
- [ ] Uses DELETE method
- [ ] Sends request body correctly
- [ ] Returns typed response
- [ ] Error handling present

#### React Query Hook

**Files to Review**:
- `frontend/lib/hooks/useDeleteAccount.ts`

**Review Criteria**:
- [ ] Uses `useMutation`
- [ ] Invalidates relevant queries on success
- [ ] Returns mutation object with isPending, error

#### DeleteAccountSection Component

**Files to Review**:
- `frontend/components/settings/DeleteAccountSection.tsx`

**Review Criteria**:
- [ ] Red/danger zone styling applied
- [ ] Confirmation dialog with AlertDialog
- [ ] Password input field present
- [ ] Confirmation text input validates exact match
- [ ] Confirm button disabled until valid
- [ ] Active subscription warning displayed
- [ ] Inputs disabled when subscription active
- [ ] Loading state shown during deletion
- [ ] Error messages displayed via toast
- [ ] SignOut called after successful deletion
- [ ] Redirect to login with deleted=true param
- [ ] Dialog inputs cleared on close
- [ ] Proper accessibility (labels, aria)
- [ ] data-testid attributes present

#### Settings Page Integration

**Files to Review**:
- `frontend/app/(dashboard)/dashboard/settings/page.tsx`

**Review Criteria**:
- [ ] DeleteAccountSection imported and rendered
- [ ] Placed after Security section
- [ ] Subscription status passed as prop
- [ ] Not inside the form element (separate section)

#### Sign-in Page

**Files to Review**:
- `frontend/app/(auth)/auth/signin/page.tsx`

**Review Criteria**:
- [ ] Checks for `deleted=true` query param
- [ ] Shows toast message for deleted users
- [ ] Cleans up URL after showing message

---

## Code Quality Standards

### Python Standards

- [ ] Type hints on all public functions
- [ ] Docstrings for classes and public methods
- [ ] No TODO comments (create issues instead)
- [ ] No hardcoded values (use settings/constants)
- [ ] Async/await used correctly
- [ ] Proper error handling (no bare except)
- [ ] SQLAlchemy 2.0 patterns used

### TypeScript Standards

- [ ] Strict mode compatible
- [ ] No `any` types
- [ ] Props interfaces defined
- [ ] Event handlers properly typed
- [ ] Component exports correct

### Testing Standards

- [ ] TDD followed (tests written first)
- [ ] Unit tests mock external dependencies
- [ ] Integration tests use real database
- [ ] Coverage ≥85% for new code
- [ ] Test names describe expected behavior
- [ ] E2E tests cover happy path and error cases

### Linting & Type Checking

```bash
# Backend
ruff check backend/
mypy backend/

# Frontend
cd frontend && npm run lint
cd frontend && npm run type-check
```

- [ ] No ruff errors
- [ ] No mypy errors
- [ ] No ESLint errors
- [ ] No TypeScript errors

---

## Security Review

### Authentication & Authorization

- [ ] Endpoint requires authentication
- [ ] User can only delete own account
- [ ] Admin endpoint requires admin role
- [ ] No privilege escalation possible

### Password Handling

- [ ] Password verified before deletion
- [ ] Password cleared after deletion (empty string)
- [ ] Password reset tokens deleted
- [ ] bcrypt/argon2 comparison used

### Session Security

- [ ] Session invalidated after deletion
- [ ] NextAuth signOut called
- [ ] No session reuse possible after deletion

### Data Protection

- [ ] Personal data preserved (GDPR compliance)
- [ ] Billing records preserved (legal requirement)
- [ ] Email modified but traceable
- [ ] Audit log entry created

### Input Validation

- [ ] Password required and non-empty
- [ ] Confirmation must exactly match "DELETE MY ACCOUNT"
- [ ] Pydantic validation on backend
- [ ] Client-side validation on frontend

---

## Performance Review

### Database Operations

- [ ] Single transaction for all operations
- [ ] Batch updates used (not individual)
- [ ] Indexes utilized for filtering
- [ ] No N+1 query patterns

### API Response Time

- [ ] Deletion completes within 5 seconds
- [ ] Frontend shows loading state

---

## Common Issues to Check

### 1. Missing Transaction

```python
# Wrong: Operations not atomic
await db.execute(update(User)...)
await db.execute(update(Podcast)...)  # Fails here = partial deletion

# Right: Wrap in transaction
async with db.begin():
    await db.execute(update(User)...)
    await db.execute(update(Podcast)...)
```

### 2. Wrong Email Suffix Format

```python
# Wrong: YYYYMMDD
email=f"{user.email}_del{deleted_at.strftime('%Y%m%d')}"

# Right: YYMMDD
email=f"{user.email}_del{deleted_at.strftime('%y%m%d')}"
```

### 3. Hardcoded Confirmation Text

```python
# Wrong: Hardcoded string
if request.confirmation != "DELETE MY ACCOUNT":

# Right: Use constant or validator
DELETION_CONFIRMATION_TEXT = "DELETE MY ACCOUNT"
```

### 4. Missing User Filter in Queries

```python
# Wrong: No user status filter
query = select(Podcast).where(Podcast.is_public == True)

# Right: Filter deleted users
query = select(Podcast).join(User).where(
    Podcast.is_public == True,
    User.status == UserStatus.ACTIVE
)
```

### 5. Frontend - Not Clearing Dialog State

```typescript
// Wrong: State persists between opens
const handleClose = () => {
  setIsDialogOpen(false);
};

// Right: Clear all inputs
const handleClose = () => {
  setIsDialogOpen(false);
  setPassword('');
  setConfirmation('');
};
```

### 6. Frontend - Missing Loading State

```typescript
// Wrong: No feedback during deletion
<Button onClick={handleDelete}>Delete</Button>

// Right: Show loading
<Button disabled={isPending}>
  {isPending ? <Loader2 className="animate-spin" /> : 'Delete'}
</Button>
```

---

## Review Output

After reviewing, create report at: `docs/reports/F092-code-review-report.md`

Include:
- Overall assessment (APPROVED / CHANGES REQUIRED)
- Issues found (categorized by severity)
- Recommendations
- Test coverage summary
- Any blockers for merge

### Issue Severity

- **CRITICAL**: Must fix before merge (security, data loss, breaking changes)
- **MAJOR**: Should fix before merge (bugs, missing tests)
- **MINOR**: Can fix in follow-up (style, optimization)
- **NOTE**: Suggestions for future improvement

---

## Review Commands

```bash
# Clone and setup
git checkout feature/F092-user-profile-deletion

# Backend tests
cd backend
pytest tests/unit/services/test_user_deletion_service.py -v
pytest tests/integration/api/test_user_deletion_api.py -v
pytest --cov=app/services/user_deletion_service --cov-report=term-missing

# Backend lint/type
ruff check backend/
mypy backend/

# Frontend tests
cd frontend
npm run test -- --grep "DeleteAccountSection"
npx playwright test user-deletion.spec.ts

# Frontend lint/type
npm run lint
npm run type-check

# Migration verification
cd backend
alembic upgrade head
alembic downgrade -1
alembic upgrade head

# Full test suite
make test
```

---

## Acceptance Testing

### Manual Testing Checklist

1. **Happy Path**:
   - [ ] Navigate to Settings
   - [ ] Click "Delete Account"
   - [ ] Enter correct password
   - [ ] Type "DELETE MY ACCOUNT"
   - [ ] Click Confirm
   - [ ] Verify redirect to login
   - [ ] Verify cannot log in again

2. **Error Cases**:
   - [ ] Wrong password shows error
   - [ ] Wrong confirmation keeps button disabled
   - [ ] Active subscription shows warning and blocks

3. **Data Verification**:
   - [ ] User status = 'deleted' in database
   - [ ] deleted_at timestamp set
   - [ ] hashed_password is empty
   - [ ] Email has _delYYMMDD suffix
   - [ ] User's podcasts status = 'deleted'
   - [ ] User's episodes status = 'deleted'
   - [ ] User's schedules disabled
   - [ ] User's subscriptions removed

4. **Access Control**:
   - [ ] Deleted user's public podcasts not visible
   - [ ] Direct podcast URL returns 404
   - [ ] Admin can still view deleted user

---

**Document End**
