# F092 Agent Launch Sequence

**Feature**: F092 - User Profile Deletion (Soft Delete)
**Design Document**: `docs/design/DD-F092-User-Profile-Deletion.md`
**Estimated Total Time**: 8-12 hours

---

## Phase Overview

| Phase | Description | Est. Hours | Dependencies |
|-------|-------------|------------|--------------|
| 1 | Backend Implementation | 3-4 | None |
| 2 | Backend Code Review | 1-2 | Phase 1 |
| 3 | Frontend Implementation | 2-3 | Phase 1 (API available) |
| 4 | Frontend Code Review | 1-2 | Phase 3 |
| 5 | Integration Testing | 1-2 | Phases 2, 4 |

**Parallelization**: After Phase 1 completes and passes review, Phase 3 can begin. Backend and Frontend can be developed by different agents.

---

## Agent Launch Instructions

### Phase 1: Backend Implementation (MUST RUN FIRST)

```
Please implement the backend portion of F092 - User Profile Deletion.

Read and follow the implementation prompt:
docs/prompts/F092-backend-implementation-prompt.md

Key requirements:
- Create Alembic migration for UserStatus enum and soft delete fields
- Update User model with status and deleted_at fields
- Create DeleteAccountRequest/Response schemas
- Implement UserDeletionService with cascade operations
- Add DELETE /users/me/account endpoint
- Add admin deletion-status endpoint
- Update public queries to filter deleted users
- Test coverage ≥85%
- Follow TDD: Write tests FIRST, then implementation

Create implementation report when done:
docs/reports/F092-backend-implementation-report.md
```

**Verify before proceeding**:
- [ ] Migration applies and rolls back successfully
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] API endpoint returns correct responses
- [ ] Coverage ≥85%

---

### Phase 2: Backend Code Review (After Phase 1)

```
Please review the backend implementation of F092 - User Profile Deletion.

Read and follow the review prompt:
docs/prompts/F092-review-prompt.md

Review areas:
- Database migration (UserStatus enum, deleted_at, indexes)
- User model updates
- Deletion schemas (validation, types)
- UserDeletionService (cascade operations, transaction safety)
- API endpoints (auth, error handling, status codes)
- Query filter updates (exclude deleted users)
- Test coverage and quality
- Security (password handling, session invalidation)
- Code quality (linting, types)

Create review report:
docs/reports/F092-backend-code-review-report.md

Decision: PASS (proceed to frontend) or FAIL (require fixes)
```

**Blockers for Phase 3**:
- Any CRITICAL issues must be resolved
- Any HIGH issues should be resolved or have mitigation plan

---

### Phase 3: Frontend Implementation (After Phase 2 PASS)

```
Please implement the frontend portion of F092 - User Profile Deletion.

Read and follow the implementation prompt:
docs/prompts/F092-frontend-implementation-prompt.md

Key requirements:
- Create TypeScript types for deletion API
- Create API client function for DELETE /users/me/account
- Create React Query hook useDeleteAccount
- Create DeleteAccountSection component with:
  - Red danger zone styling
  - Confirmation dialog with warnings
  - Password verification input
  - "DELETE MY ACCOUNT" confirmation input
  - Active subscription blocking
  - Loading and error states
- Update settings page to include DeleteAccountSection
- Update sign-in page for deleted=true redirect
- Write unit tests and E2E tests

Create implementation report when done:
docs/reports/F092-frontend-implementation-report.md
```

**Note**: Ensure backend API is deployed/available before testing integration.

---

### Phase 4: Frontend Code Review (After Phase 3)

```
Please review the frontend implementation of F092 - User Profile Deletion.

Read and follow the review prompt:
docs/prompts/F092-review-prompt.md

Review areas:
- TypeScript types match backend schemas
- API client implementation
- React Query hook with query invalidation
- DeleteAccountSection component:
  - UI matches design (red danger zone)
  - Dialog flow (password + confirmation)
  - Subscription warning
  - Loading and error states
  - SignOut and redirect handling
  - Accessibility (WCAG 2.1 AA)
- Settings page integration
- Sign-in page redirect handling
- Test coverage
- Code quality (ESLint, TypeScript)

Create review report:
docs/reports/F092-frontend-code-review-report.md

Decision: PASS (merge to feature branch) or FAIL (require fixes)
```

---

### Phase 5: Integration Testing (After Phases 2, 4 PASS)

```
Please perform integration testing for F092 - User Profile Deletion.

Test scenarios:

1. Happy Path:
   - Navigate to Settings page
   - Click "Delete Account" button
   - Enter correct password
   - Type "DELETE MY ACCOUNT" exactly
   - Click Confirm
   - Verify redirect to login page
   - Verify toast message shows
   - Verify cannot log in with same credentials

2. Error Cases:
   - Wrong password shows error toast
   - Wrong confirmation keeps button disabled
   - Case-sensitive confirmation ("delete my account" fails)
   - Active subscription shows warning and blocks deletion

3. Data Verification:
   - User status = 'deleted' in database
   - deleted_at timestamp is set
   - hashed_password is empty string
   - Email has _delYYMMDD suffix
   - User's podcasts status = 'deleted'
   - User's episodes status = 'deleted'
   - User's schedules is_active = false
   - User's podcast subscriptions removed
   - Subscriptions to user's podcasts removed
   - Password reset tokens deleted

4. Access Control:
   - Deleted user's public podcasts not in /public/podcasts
   - Direct URL to deleted user's podcast returns 404
   - Admin can view deleted user in admin panel

Run commands:
cd backend && pytest tests/integration/ -v -k "deletion"
cd frontend && npx playwright test user-deletion.spec.ts

Create integration test report:
docs/reports/F092-integration-test-report.md

Include:
- Test scenarios and results
- Screenshots of key flows
- Database state verification
- Any issues found
```

---

## Execution Order

### Sequential Execution (Safest)

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5
```

### Parallel Execution (Faster - requires coordination)

```
Phase 1 → Phase 2 ─┐
                   ├→ Phase 5
Phase 3 → Phase 4 ─┘
```

**Note**: Phase 3 can start after Phase 1 completes (API available), but should wait for Phase 2 PASS before merging.

---

## Pre-Launch Checklist

Before launching implementation agents:

- [ ] Design document reviewed and approved: `docs/design/DD-F092-User-Profile-Deletion.md`
- [ ] Feature branch created: `feature/F092-user-profile-deletion`
- [ ] `docs/db_datamodel.md` prepared for update with new fields
- [ ] `docs/api-design.md` prepared for update with new endpoint
- [ ] Database migrations are up to date (`alembic upgrade head`)
- [ ] Docker environment is working
- [ ] Test user with active subscription available for testing subscription blocking

---

## Reference Documents

| Document | Purpose |
|----------|---------|
| `docs/design/DD-F092-User-Profile-Deletion.md` | Full design specification |
| `docs/prompts/F092-backend-implementation-prompt.md` | Backend implementation |
| `docs/prompts/F092-frontend-implementation-prompt.md` | Frontend implementation |
| `docs/prompts/F092-review-prompt.md` | Code review checklist |

---

## Reference Source Files

### Backend (To Modify/Create)
- `backend/alembic/versions/` - New migration
- `backend/app/models/user.py` - Add UserStatus enum, deleted_at, status
- `backend/app/schemas/user_deletion.py` - NEW: Request/Response schemas
- `backend/app/services/user_deletion_service.py` - NEW: Deletion service
- `backend/app/api/v1/user_profile.py` - Add DELETE endpoint
- `backend/app/api/v1/admin/users.py` - Add deletion-status endpoint
- `backend/app/services/public_podcast_service.py` - Update queries

### Frontend (To Modify/Create)
- `frontend/src/types/api/user-deletion.generated.ts` - NEW: Types
- `frontend/lib/api/user-deletion.ts` - NEW: API client
- `frontend/lib/hooks/useDeleteAccount.ts` - NEW: React Query hook
- `frontend/components/settings/DeleteAccountSection.tsx` - NEW: Component
- `frontend/components/settings/index.ts` - Add export
- `frontend/app/(dashboard)/dashboard/settings/page.tsx` - Add section
- `frontend/app/(auth)/auth/signin/page.tsx` - Handle deleted redirect

### Test Files (To Create)
- `backend/tests/unit/services/test_user_deletion_service.py`
- `backend/tests/integration/api/test_user_deletion_api.py`
- `frontend/tests/unit/components/settings/DeleteAccountSection.test.tsx`
- `frontend/tests/e2e/specs/user-deletion.spec.ts`

---

## Success Criteria

F092 is complete when:

1. **Database** has UserStatus enum and soft delete fields on users table
2. **Backend** implements soft delete with all cascade operations
3. **API** DELETE /users/me/account works with password verification
4. **API** returns 409 if user has active subscription
5. **Frontend** shows danger zone delete section in settings
6. **Frontend** confirmation dialog requires password + typed confirmation
7. **Frontend** redirects to login after successful deletion
8. **Deleted user** cannot log in again
9. **Deleted user** content returns 404
10. **Public queries** exclude deleted user content
11. **Admin** can view deleted users
12. **All tests** pass with ≥85% coverage
13. **Code review** passes with no critical/major issues

---

## Rollback Plan

If issues occur during deployment:

1. **Database**: Migration has proper `downgrade()` function
   ```bash
   alembic downgrade -1
   ```

2. **Backend**: Revert code changes, database is backward compatible
   ```bash
   git revert <commit-sha>
   ```

3. **Frontend**: Deploy previous version from git
   ```bash
   git checkout main -- frontend/
   npm run build && npm run start
   ```

4. **Data Recovery** (if users were deleted before rollback):
   ```sql
   -- Restore deleted users (NOTE: passwords cannot be recovered)
   UPDATE users
   SET
       is_active = true,
       email = REPLACE(email, '_del' || SUBSTRING(email FROM '_del([0-9]{6})$'), ''),
       status = 'active',
       deleted_at = NULL
   WHERE status = 'deleted';

   -- Restore podcasts
   UPDATE podcasts SET status = 'active' WHERE status = 'deleted';

   -- Restore episodes
   UPDATE episodes SET status = 'active' WHERE status = 'deleted';
   ```

---

## Post-Launch Verification

After deploying to production:

1. **Visual Check**: Navigate to Settings, verify Delete Account section visible
2. **Dialog Test**: Click Delete Account, verify dialog opens with warnings
3. **Validation Test**: Verify button stays disabled without correct inputs
4. **Error Test**: Try wrong password, verify error message
5. **Subscription Test**: User with subscription sees warning
6. **Full Flow Test** (on test account): Complete deletion, verify redirect
7. **Data Check**: Verify user record in database has correct status
8. **Access Check**: Verify deleted user cannot log in

---

## Dependencies

F092 depends on these existing features being functional:
- **F047 (Stripe)**: Subscription status check before deletion
- **F070 (NextAuth)**: Session invalidation and sign-out
- **F083 (Public Library)**: Query filters for public content

---

**Document End**
