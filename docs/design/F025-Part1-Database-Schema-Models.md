# Design Document: F025-Part1 - Episode Publishing Control (Database Schema & Models)

**Feature ID**: F025-Part1
**Feature Name**: Public/Private Episode Publishing Control - Database Schema & Models
**Priority**: HIGH
**Effort Estimate**: Small (2-3 hours)
**Dependencies**: None
**Phase**: Phase 2 - Backend Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement database schema and SQLAlchemy models to support public/private episode visibility and user subscription tiers.

### 1.2 Problem Statement

**Current State**:
- Episodes table has no visibility control field
- Users table has no subscription tier tracking
- All episodes are implicitly public (no access control)
- Cannot restrict episode visibility to Pro tier users

**Desired State**:
- Episodes have `is_public` boolean field (default: false for privacy-first approach)
- Users have `subscription_tier` enum field (free, pro, enterprise)
- Database constraints enforce data integrity
- Models provide type-safe access to new fields

### 1.3 Goals

**Primary Goals**:
- Add `is_public` field to episodes table
- Add `subscription_tier` field to users table
- Create Alembic migration (idempotent, reversible)
- Update SQLAlchemy models
- Achieve 85%+ test coverage

**Secondary Goals**:
- Document database changes in `docs/db_datamodel.md`
- Add indexes for query performance
- Provide helper properties on models

### 1.4 Non-Goals

- **API endpoints** (Part 2)
- **Frontend UI** (Part 3)
- **Permission checks** (Part 2)
- **Data migration** (all existing episodes remain private by default)

### 1.5 Success Criteria

✅ Alembic migration created and tested
✅ Migration is idempotent (can run multiple times safely)
✅ Migration has reversible `downgrade()` function
✅ `Episode` model updated with `is_public` field
✅ `User` model updated with `subscription_tier` field
✅ Models have helper properties (`user.is_pro`, `episode.is_public`)
✅ Unit tests written and passing (85%+ coverage)
✅ `docs/db_datamodel.md` updated with schema changes
✅ Migration tested: upgrade + downgrade successful

---

## 2. Database Changes

### 2.1 New Tables

**No new tables required.**

### 2.2 Modified Tables

#### Table: `episodes`

**New Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| is_public | BOOLEAN | NO | false | Whether episode is visible in community library |

**Indexes**:
- Add index on `is_public` for community library queries

**Rationale**:
- Default `false` for privacy-first approach (opt-in to public visibility)
- NOT NULL to avoid ambiguity (explicitly public or private)
- Indexed for performance when filtering public episodes

#### Table: `users`

**New Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| subscription_tier | VARCHAR(20) | NO | 'free' | User's subscription tier |

**Constraints**:
- CHECK constraint: `subscription_tier IN ('free', 'pro', 'enterprise')`

**Indexes**:
- Add index on `subscription_tier` for tier-based queries

**Rationale**:
- Separate from `role` (which is for permissions: user/admin)
- NOT NULL with default 'free' for explicit tier tracking
- CHECK constraint prevents invalid values
- Indexed for performance when filtering Pro users

### 2.3 Migration Details

**Migration File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f025_part1_episode_visibility.py`

**Migration Operations**:

1. **Add `subscription_tier` to users**:
   ```sql
   ALTER TABLE users
   ADD COLUMN subscription_tier VARCHAR(20) NOT NULL DEFAULT 'free';

   ALTER TABLE users
   ADD CONSTRAINT ck_users_subscription_tier
   CHECK (subscription_tier IN ('free', 'pro', 'enterprise'));

   CREATE INDEX idx_users_subscription_tier ON users(subscription_tier);
   ```

2. **Add `is_public` to episodes**:
   ```sql
   ALTER TABLE episodes
   ADD COLUMN is_public BOOLEAN NOT NULL DEFAULT false;

   CREATE INDEX idx_episodes_is_public ON episodes(is_public);
   ```

**Downgrade Operations**:

```sql
-- Remove columns and indexes
DROP INDEX IF EXISTS idx_episodes_is_public;
ALTER TABLE episodes DROP COLUMN IF EXISTS is_public;

DROP INDEX IF EXISTS idx_users_subscription_tier;
ALTER TABLE users DROP CONSTRAINT IF EXISTS ck_users_subscription_tier;
ALTER TABLE users DROP COLUMN IF EXISTS subscription_tier;
```

### 2.4 Data Migration

**No data migration required.**

All existing episodes will default to `is_public=false` (private).
All existing users will default to `subscription_tier='free'`.

**Future Consideration**: If we want to make existing episodes public, create separate data migration script.

---

## 3. Model Changes

### 3.1 Updated Models

#### Model: `Episode` (`backend/app/models/episode.py`)

**New Field**:
```python
class Episode(Base):
    __tablename__ = "episodes"

    # ... existing fields ...

    is_public: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
        comment="Whether episode is visible in community library"
    )
```

**Helper Property**:
```python
@property
def visibility_status(self) -> str:
    """Return human-readable visibility status"""
    return "Public" if self.is_public else "Private"
```

#### Model: `User` (`backend/app/models/user.py`)

**New Field**:
```python
class User(Base):
    __tablename__ = "users"

    # ... existing fields ...

    subscription_tier: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="free",
        server_default=text("'free'"),
        comment="User subscription tier: free, pro, enterprise"
    )
```

**Helper Properties**:
```python
@property
def is_free(self) -> bool:
    """Check if user is on free tier"""
    return self.subscription_tier == "free"

@property
def is_pro(self) -> bool:
    """Check if user is on pro tier or higher"""
    return self.subscription_tier in ("pro", "enterprise")

@property
def is_enterprise(self) -> bool:
    """Check if user is on enterprise tier"""
    return self.subscription_tier == "enterprise"
```

### 3.2 Model Relationships

**No new relationships required.**

Existing relationships remain unchanged:
- `Episode.podcast` → `Podcast`
- `User.podcasts` → `Podcast`

---

## 4. Test Requirements

### 4.1 Test Coverage Target

**Target**: 85%+ test coverage for all new model code.

### 4.2 Unit Tests

**File**: `backend/tests/unit/models/test_episode_model.py`

**Test Cases** (12+ tests):

1. **Episode `is_public` Field**:
   - `test_episode_is_public_defaults_to_false`
   - `test_episode_can_be_created_as_public`
   - `test_episode_can_be_created_as_private`
   - `test_episode_is_public_can_be_updated`
   - `test_episode_visibility_status_returns_public`
   - `test_episode_visibility_status_returns_private`

2. **Database Constraints**:
   - `test_episode_is_public_cannot_be_null`

**File**: `backend/tests/unit/models/test_user_model.py`

**Test Cases** (15+ tests):

1. **User `subscription_tier` Field**:
   - `test_user_subscription_tier_defaults_to_free`
   - `test_user_can_be_created_with_pro_tier`
   - `test_user_can_be_created_with_enterprise_tier`
   - `test_user_subscription_tier_can_be_updated`
   - `test_user_subscription_tier_cannot_be_null`
   - `test_user_subscription_tier_invalid_value_raises_error`

2. **User Helper Properties**:
   - `test_user_is_free_returns_true_for_free_tier`
   - `test_user_is_free_returns_false_for_pro_tier`
   - `test_user_is_pro_returns_true_for_pro_tier`
   - `test_user_is_pro_returns_true_for_enterprise_tier`
   - `test_user_is_pro_returns_false_for_free_tier`
   - `test_user_is_enterprise_returns_true_for_enterprise_tier`
   - `test_user_is_enterprise_returns_false_for_pro_tier`

### 4.3 Migration Tests

**File**: `backend/tests/migrations/test_f025_part1_migration.py`

**Test Cases** (5+ tests):

1. `test_migration_upgrade_adds_episodes_is_public_column`
2. `test_migration_upgrade_adds_users_subscription_tier_column`
3. `test_migration_upgrade_creates_indexes`
4. `test_migration_downgrade_removes_columns_and_indexes`
5. `test_migration_is_idempotent` (can run upgrade multiple times)

---

## 5. Security Considerations

### 5.1 Privacy-First Default

**Decision**: `is_public` defaults to `false` (private).

**Rationale**:
- Privacy-first approach (users opt-in to public visibility)
- Prevents accidental exposure of private episodes
- Complies with GDPR principles (data minimization)

### 5.2 Subscription Tier Security

**No security implications at database level.**

Subscription tier is informational field. Permission checks happen in API layer (Part 2).

---

## 6. Performance Considerations

### 6.1 Indexes

**Added Indexes**:
1. `idx_episodes_is_public` on `episodes(is_public)`
   - **Usage**: Community library queries (`WHERE is_public = true`)
   - **Cardinality**: Low (boolean), but still beneficial for filtering

2. `idx_users_subscription_tier` on `users(subscription_tier)`
   - **Usage**: Admin analytics, tier-based filtering
   - **Cardinality**: Low (3 values), but beneficial for aggregate queries

**Index Size Estimate**:
- `idx_episodes_is_public`: ~10KB (assuming 10,000 episodes)
- `idx_users_subscription_tier`: ~5KB (assuming 5,000 users)

**Query Performance Impact**:
- Community library query: **Before**: Full table scan, **After**: Index scan (~100x faster)

---

## 7. Documentation Updates

### 7.1 Update `docs/db_datamodel.md`

**Section**: `episodes` table (line 300-339)

**Add**:
```markdown
| is_public | BOOLEAN | NO | false | Public visibility for community library |
```

**Indexes**:
```markdown
- INDEX: `idx_episodes_is_public` on (is_public)
```

**Section**: `users` table (line 995-1035)

**Add**:
```markdown
| subscription_tier | VARCHAR(20) | NO | 'free' | Subscription tier: free/pro/enterprise |
```

**Constraints**:
```markdown
- CHECK: `ck_users_subscription_tier` - subscription_tier IN ('free', 'pro', 'enterprise')
```

**Indexes**:
```markdown
- INDEX: `idx_users_subscription_tier` on (subscription_tier)
```

**Update table count**: 42 tables (no change - no new tables added)

---

## 8. Implementation Plan

### 8.1 Phase 1: Alembic Migration (1 hour)

**Tasks**:
1. Create migration file
2. Write `upgrade()` function
3. Write `downgrade()` function
4. Test migration: `alembic upgrade head`
5. Test rollback: `alembic downgrade -1`
6. Verify idempotency

**Deliverables**:
- Migration file in `backend/alembic/versions/`

### 8.2 Phase 2: Model Updates (30 minutes)

**Tasks**:
1. Update `Episode` model (add `is_public` field)
2. Update `User` model (add `subscription_tier` field)
3. Add helper properties
4. Update `__repr__` methods if needed

**Deliverables**:
- `backend/app/models/episode.py` updated
- `backend/app/models/user.py` updated

### 8.3 Phase 3: Unit Tests (1 hour)

**Tasks**:
1. Write episode model tests (7+ tests)
2. Write user model tests (8+ tests)
3. Write migration tests (5+ tests)
4. Achieve 85%+ coverage
5. All tests passing

**Deliverables**:
- `backend/tests/unit/models/test_episode_model.py` updated
- `backend/tests/unit/models/test_user_model.py` updated
- `backend/tests/migrations/test_f025_part1_migration.py` created

### 8.4 Phase 4: Documentation (30 minutes)

**Tasks**:
1. Update `docs/db_datamodel.md`
2. Create implementation report
3. Document any issues encountered

**Deliverables**:
- `docs/db_datamodel.md` updated
- Implementation report

---

## 9. Acceptance Criteria

### 9.1 Functional Acceptance

- [ ] Alembic migration created
- [ ] Migration upgrade succeeds
- [ ] Migration downgrade succeeds
- [ ] Migration is idempotent
- [ ] `episodes.is_public` field exists (default: false)
- [ ] `users.subscription_tier` field exists (default: 'free')
- [ ] Indexes created
- [ ] Constraints created

### 9.2 Technical Acceptance

- [ ] Test coverage ≥ 85%
- [ ] All tests passing (100% pass rate)
- [ ] No linting errors (ruff, mypy clean)
- [ ] Models follow SQLAlchemy 2.0 patterns
- [ ] Type hints on all new code
- [ ] `docs/db_datamodel.md` updated
- [ ] Helper properties implemented

### 9.3 Code Review Acceptance

- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] Database migration checklist verified
- [ ] TDD compliance verified
- [ ] Documentation updated

---

## 10. Definition of Done

**F025-Part1 is considered DONE when**:

✅ **Database Schema**:
- Alembic migration created and tested
- Migration reversible (downgrade works)
- Migration idempotent (safe to re-run)
- Indexes created
- Constraints created

✅ **Models**:
- `Episode` model updated with `is_public`
- `User` model updated with `subscription_tier`
- Helper properties implemented
- Type hints added

✅ **Tests**:
- Unit tests written (20+ tests total)
- Migration tests written (5+ tests)
- All tests passing (100% pass rate)
- Test coverage ≥ 85%

✅ **Documentation**:
- `docs/db_datamodel.md` updated
- Implementation report written
- Table count verified (42 tables)

✅ **Code Review**:
- Code review report generated
- Review PASSED (zero CRITICAL, zero HIGH)

---

## 11. Rollback Plan

### 11.1 Rollback Triggers

- Migration fails on staging
- Tests fail after migration
- Performance degradation detected
- Data integrity issues

### 11.2 Rollback Procedure

**Quick Rollback**:
```bash
# Downgrade migration
alembic downgrade -1
```

**Verify Rollback**:
```bash
# Check schema
psql -U postgres -d podforger -c "\d episodes"
psql -U postgres -d podforger -c "\d users"

# Verify columns removed
```

### 11.3 Rollback Testing

**Test Scenarios**:
1. Downgrade migration → verify columns removed
2. Downgrade migration → upgrade again → verify idempotent
3. Rollback with existing data → verify no data loss

---

## 12. References

- **Alembic Documentation**: https://alembic.sqlalchemy.org/
- **SQLAlchemy 2.0 Mapped Column**: https://docs.sqlalchemy.org/en/20/orm/mapping_api.html#sqlalchemy.orm.mapped_column
- **WCAG Privacy Guidelines**: https://www.w3.org/TR/privacy-principles/
- **docs/db_datamodel.md**: Database schema reference
- **docs/AI_DEVELOPMENT_GUIDELINE.md**: TDD workflow

---

## 13. Open Questions

**Resolved**:

1. ✅ **Default visibility**: Private (false) for privacy-first approach
2. ✅ **Subscription tiers**: free, pro, enterprise (room for growth)
3. ✅ **Existing data**: No migration needed (defaults apply)
4. ✅ **Index on boolean**: Yes (beneficial for filtering)

**No open questions remaining.**

---

**Document End**
