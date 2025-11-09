# Design Document: F038-Part1 - Podcast Star Ratings (Database Schema & Models)

**Feature ID**: F038-Part1
**Feature Name**: Podcast Star Ratings - Database Schema & Models
**Priority**: MEDIUM
**Effort Estimate**: Small (1-2 days)
**Dependencies**: None (foundational)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Ready for Implementation

---

## 1. Overview

### 1.1 Purpose

Implement database schema and SQLAlchemy models for a 1-5 star rating system that allows users to rate podcasts (not individual episodes) to help discover high-quality podcasts and give creators feedback.

### 1.2 Problem Statement

**Current State**:
- No rating system exists for podcasts
- Users cannot express quality feedback
- No data-driven podcast discovery mechanism
- No way to identify high-quality podcasts vs low-quality
- Creators have no feedback signal for content quality

**Consequences Without Ratings**:
1. **Poor Discovery**: Users can't find quality podcasts easily
2. **No Quality Signal**: No way to distinguish excellent vs mediocre content
3. **Creator Blindness**: Creators don't know if their content resonates
4. **Trust Issues**: New users have no social proof
5. **Missed Engagement**: No mechanism for user feedback/interaction

### 1.3 Goals

**Primary Goals**:
- Create `podcast_ratings` table to store individual ratings
- Update `podcasts` table with aggregate rating fields (avg, count)
- Enforce 1 rating per user per podcast (business rule)
- Ensure data integrity with constraints and indexes
- Support rating updates (users can change their rating)
- Support optional review text (future enhancement)

**Secondary Goals**:
- Efficient queries for rating aggregation
- Support for rating distribution calculations (5-star: X%, 4-star: Y%)
- Audit trail via timestamps (created_at, updated_at)
- Cascade deletes when user or podcast deleted

### 1.4 Non-Goals

- **Episode ratings** (only podcast-level ratings in this feature)
- **Rating API endpoints** (Part 2 - Backend API)
- **Frontend components** (Part 3 - Frontend UI)
- **Rating moderation** (anti-spam, abusive reviews handled separately)
- **Rating analytics dashboard** (separate feature)

### 1.5 Success Criteria

✅ Alembic migration creates `podcast_ratings` table successfully
✅ Migration is idempotent (can run multiple times safely)
✅ Migration rollback (downgrade) works correctly
✅ PodcastRating SQLAlchemy model passes all unit tests
✅ Podcast model updated with avg_rating and rating_count fields
✅ Constraints enforced: UNIQUE(user_id, podcast_id), CHECK(rating 1-5)
✅ Foreign key cascades work correctly (delete user → delete ratings)
✅ `docs/db_datamodel.md` updated with podcast_ratings spec
✅ Test coverage ≥ 85% for model tests
✅ No database schema drift (models match migration)

---

## 2. Database Changes

### 2.1 New Tables

#### Table: `podcast_ratings`

**Purpose**: Store individual user ratings for podcasts (1-5 stars)

**Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| rating_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Foreign key to users(user_id) |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts(podcast_id) |
| rating_value | INTEGER | NO | - | Rating value (1-5 stars) |
| review_text | TEXT | YES | NULL | Optional review text (0-2000 chars) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_podcast_ratings` on (rating_id)
- UNIQUE INDEX: `uq_podcast_ratings_user_podcast` on (user_id, podcast_id)
- INDEX: `idx_podcast_ratings_podcast_id` on (podcast_id) - for aggregation queries
- INDEX: `idx_podcast_ratings_user_id` on (user_id) - for user's ratings
- INDEX: `idx_podcast_ratings_created_at` on (created_at) - for sorting by date

**Constraints**:
- CHECK: `ck_podcast_ratings_rating_value` - rating_value BETWEEN 1 AND 5
- CHECK: `ck_podcast_ratings_review_length` - review_text IS NULL OR length(review_text) <= 2000

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Triggers**:
- `update_podcast_ratings_updated_at` - Auto-update updated_at on UPDATE

**Rationale**:
- **UNIQUE(user_id, podcast_id)**: Enforces 1 rating per user per podcast at DB level
- **CHECK(rating 1-5)**: Prevents invalid ratings (0, 6, negative, etc.)
- **CASCADE DELETE**: When user deleted, their ratings deleted (privacy compliance)
- **CASCADE DELETE**: When podcast deleted, all ratings deleted (data consistency)
- **review_text optional**: Users can rate without writing review
- **updated_at**: Tracks when user changes their rating

---

### 2.2 Modified Tables

#### Table: `podcasts`

**New Fields**:

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| avg_rating | DECIMAL(3,2) | YES | NULL | Average rating (0.00 to 5.00) |
| rating_count | INTEGER | NO | 0 | Total number of ratings |

**Purpose**: Store denormalized aggregate rating data for fast queries

**Rationale**:
- **Denormalized aggregate**: Avoids expensive COUNT() and AVG() on every podcast list query
- **DECIMAL(3,2)**: Stores values like 4.75, 3.20 (up to 5.00)
- **NULL avg_rating**: No ratings yet (distinguishes from 0.0 rating)
- **rating_count**: Used for "X ratings" display and statistical confidence

**Update Strategy**:
- When rating created/updated/deleted → recalculate avg_rating and rating_count
- Use database trigger OR application-level service (service preferred for observability)

**Index Changes**:
- INDEX: `idx_podcasts_avg_rating` on (avg_rating) - for sorting by rating

**Migration Notes**:
- Existing podcasts get `avg_rating = NULL, rating_count = 0` (no ratings yet)
- Can backfill with data migration if needed

---

### 2.3 Seed Data

**No seed data required** for ratings (user-generated content).

Optional: Could seed fake ratings for demo/development:
```sql
-- Demo ratings for podcast_id=1 (optional, development only)
INSERT INTO podcast_ratings (user_id, podcast_id, rating_value, review_text)
VALUES
  (1, 1, 5, 'Excellent podcast! Love the content.'),
  (2, 1, 4, 'Great information, could improve audio quality.'),
  (3, 1, 5, 'Best tech podcast I''ve found!');

-- Update aggregate (would normally be done by service)
UPDATE podcasts
SET avg_rating = 4.67, rating_count = 3
WHERE podcast_id = 1;
```

**Note**: Seed data only for development/testing, NOT production.

---

### 2.4 Migration Required

**Yes - Alembic migration required**

**Migration File**: `backend/alembic/versions/YYYY_MM_DD_HHMM_f038_part1_ratings_schema.py`

**Migration Operations**:

1. **Create `podcast_ratings` table**:
   - All fields, indexes, constraints, foreign keys as specified above
   - Trigger for auto-updating updated_at timestamp

2. **Alter `podcasts` table**:
   - Add column `avg_rating DECIMAL(3,2) NULL`
   - Add column `rating_count INTEGER NOT NULL DEFAULT 0`
   - Create index on `avg_rating` for sorting

3. **Idempotency**:
   - Use `IF NOT EXISTS` or exception handling
   - Check table exists before altering

4. **Rollback (downgrade)**:
   - Drop `podcast_ratings` table
   - Drop columns from `podcasts` (avg_rating, rating_count)
   - Drop index on avg_rating

**Migration Template**:
```python
"""F038-Part1: Add podcast_ratings table and aggregate fields

Revision ID: f038_part1_ratings
Revises: <previous_revision>
Create Date: 2025-11-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'f038_part1_ratings'
down_revision = '<previous_revision>'
branch_labels = None
depends_on = None

def upgrade():
    # Create podcast_ratings table
    op.create_table(
        'podcast_ratings',
        sa.Column('rating_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('rating_value', sa.Integer(), nullable=False),
        sa.Column('review_text', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('rating_id', name='pk_podcast_ratings'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.CheckConstraint('rating_value >= 1 AND rating_value <= 5', name='ck_podcast_ratings_rating_value'),
        sa.CheckConstraint('review_text IS NULL OR length(review_text) <= 2000', name='ck_podcast_ratings_review_length'),
    )

    # Create unique constraint and indexes
    op.create_index('uq_podcast_ratings_user_podcast', 'podcast_ratings', ['user_id', 'podcast_id'], unique=True)
    op.create_index('idx_podcast_ratings_podcast_id', 'podcast_ratings', ['podcast_id'])
    op.create_index('idx_podcast_ratings_user_id', 'podcast_ratings', ['user_id'])
    op.create_index('idx_podcast_ratings_created_at', 'podcast_ratings', ['created_at'])

    # Create trigger for updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_podcast_ratings_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER podcast_ratings_updated_at_trigger
        BEFORE UPDATE ON podcast_ratings
        FOR EACH ROW
        EXECUTE FUNCTION update_podcast_ratings_updated_at();
    """)

    # Add aggregate fields to podcasts table
    op.add_column('podcasts', sa.Column('avg_rating', sa.NUMERIC(precision=3, scale=2), nullable=True))
    op.add_column('podcasts', sa.Column('rating_count', sa.Integer(), server_default='0', nullable=False))
    op.create_index('idx_podcasts_avg_rating', 'podcasts', ['avg_rating'])

def downgrade():
    # Drop aggregate fields from podcasts
    op.drop_index('idx_podcasts_avg_rating', table_name='podcasts')
    op.drop_column('podcasts', 'rating_count')
    op.drop_column('podcasts', 'avg_rating')

    # Drop trigger and function
    op.execute("DROP TRIGGER IF EXISTS podcast_ratings_updated_at_trigger ON podcast_ratings")
    op.execute("DROP FUNCTION IF EXISTS update_podcast_ratings_updated_at()")

    # Drop indexes
    op.drop_index('idx_podcast_ratings_created_at', table_name='podcast_ratings')
    op.drop_index('idx_podcast_ratings_user_id', table_name='podcast_ratings')
    op.drop_index('idx_podcast_ratings_podcast_id', table_name='podcast_ratings')
    op.drop_index('uq_podcast_ratings_user_podcast', table_name='podcast_ratings')

    # Drop table
    op.drop_table('podcast_ratings')
```

---

## 3. API Changes

### 3.1 New Endpoints

**No API endpoints in Part 1** (database and models only).

API endpoints will be created in Part 2 (Backend API & Services).

### 3.2 Modified Endpoints

**No API modifications in Part 1**.

---

## 4. Seed Data Requirements

**Not applicable** - see section 2.3 for optional development seed data.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for PodcastRating model and relationships.

### 5.2 Unit Tests

**File**: `backend/tests/unit/models/test_podcast_rating.py`

**Test Cases** (20+ tests):

1. **Model Creation**:
   - `test_create_podcast_rating_with_valid_data`
   - `test_create_podcast_rating_with_review_text`
   - `test_create_podcast_rating_without_review_text`
   - `test_rating_id_auto_increments`
   - `test_timestamps_auto_set_on_creation`

2. **Validation**:
   - `test_rating_value_must_be_between_1_and_5`
   - `test_rating_value_cannot_be_0`
   - `test_rating_value_cannot_be_6`
   - `test_rating_value_cannot_be_negative`
   - `test_review_text_max_length_2000_chars`
   - `test_review_text_can_be_null`

3. **Unique Constraint**:
   - `test_user_can_rate_same_podcast_only_once`
   - `test_duplicate_rating_raises_integrity_error`
   - `test_user_can_rate_different_podcasts`
   - `test_different_users_can_rate_same_podcast`

4. **Foreign Key Relationships**:
   - `test_rating_has_user_relationship`
   - `test_rating_has_podcast_relationship`
   - `test_deleting_user_deletes_ratings_cascade`
   - `test_deleting_podcast_deletes_ratings_cascade`

5. **Timestamps**:
   - `test_updated_at_changes_on_update`
   - `test_created_at_does_not_change_on_update`

**File**: `backend/tests/unit/models/test_podcast.py` (additions)

**Additional Test Cases** (5+ tests):

1. **Aggregate Fields**:
   - `test_podcast_has_avg_rating_field`
   - `test_podcast_has_rating_count_field`
   - `test_avg_rating_defaults_to_null`
   - `test_rating_count_defaults_to_zero`
   - `test_avg_rating_accepts_decimal_values`

### 5.3 Integration Tests

**File**: `backend/tests/integration/models/test_rating_constraints.py`

**Test Cases** (8+ tests):

1. **Database Constraints**:
   - `test_unique_constraint_enforced_at_db_level`
   - `test_rating_value_check_constraint_enforced`
   - `test_review_length_check_constraint_enforced`
   - `test_foreign_key_cascade_on_user_delete`
   - `test_foreign_key_cascade_on_podcast_delete`

2. **Migration Tests**:
   - `test_migration_upgrade_creates_table`
   - `test_migration_downgrade_drops_table`
   - `test_migration_is_idempotent`

### 5.4 Migration Testing

**Manual Testing Steps**:

```bash
# 1. Run migration
cd backend
alembic upgrade head

# 2. Verify table created
psql -U podforger -d podforger -c "\d podcast_ratings"
psql -U podforger -d podforger -c "\d podcasts"

# 3. Test rollback
alembic downgrade -1

# 4. Verify table dropped
psql -U podforger -d podforger -c "\d podcast_ratings"  # Should not exist

# 5. Re-apply migration (idempotency test)
alembic upgrade head
alembic upgrade head  # Should succeed without errors
```

---

## 6. Security Considerations

### 6.1 Data Privacy

- **Cascade deletes**: When user deleted, their ratings automatically deleted (GDPR compliance)
- **No PII in ratings**: review_text sanitized server-side (Part 2)
- **User attribution**: rating_id + user_id linkage for moderation

### 6.2 Data Integrity

- **Unique constraint**: Prevents duplicate ratings at database level
- **Check constraints**: Prevents invalid data (rating 0, 6, 100, etc.)
- **Foreign key constraints**: Prevents orphaned ratings

### 6.3 Abuse Prevention

**Not in Part 1** - handled by Part 2 (API layer):
- Rate limiting on rating submission (F022 integration)
- CAPTCHA on first rating (optional)
- Review text moderation (profanity filter)
- Ban/suspend users from rating (status check)

---

## 7. Performance Considerations

### 7.1 Query Performance

**Efficient Indexes**:
- `idx_podcast_ratings_podcast_id`: Fast aggregation queries (`SELECT AVG(rating_value) WHERE podcast_id = X`)
- `idx_podcast_ratings_user_id`: Fast user rating history queries
- `idx_podcasts_avg_rating`: Fast sorting by rating in podcast lists

**Denormalized Aggregates**:
- `podcasts.avg_rating` and `rating_count` avoid expensive joins on every podcast query
- Trade-off: Slightly more complex update logic vs much faster reads

**Expected Query Performance**:
- Get podcast with rating: < 5ms (indexed lookup)
- Calculate aggregate for 1000 ratings: < 50ms (with index)
- Update aggregate: < 10ms (single UPDATE)

### 7.2 Storage Estimates

**Storage per rating**:
- rating_id (4 bytes) + user_id (4) + podcast_id (4) + rating_value (4) + timestamps (16) + review_text (avg 200 bytes) = ~230 bytes per rating

**Projected storage**:
- 1,000 users × 5 podcasts × 0.3 rating rate = 1,500 ratings = ~345 KB
- 10,000 users × 10 podcasts × 0.2 rating rate = 20,000 ratings = ~4.6 MB
- 100,000 users × 5 podcasts × 0.15 rating rate = 75,000 ratings = ~17 MB

**Conclusion**: Negligible storage impact even at scale.

---

## 8. Documentation Updates

### 8.1 Required Updates

**File**: `docs/db_datamodel.md`

**Changes**:
1. Update table count in header (42 → 43 tables)
2. Add new section under "User Engagement Tables":
   ```markdown
   #### Table: `podcast_ratings`
   - **Type**: Table
   - **Description**: User ratings for podcasts (1-5 stars)

   **Fields**: [full table spec as defined in section 2.1]

   **Indexes**: [all indexes]
   **Constraints**: [all constraints]
   **Foreign Keys**: [cascade rules]
   **Referenced By**: None
   ```

3. Update `podcasts` table section:
   - Add `avg_rating` and `rating_count` fields to field list
   - Add `idx_podcasts_avg_rating` to indexes
   - Update "Referenced By" to include `podcast_ratings`

**File**: `CLAUDE.md`

**Changes**:
- Add note in "Database Architecture" section about podcast_ratings table
- Document business rule: 1 rating per user per podcast

---

## 9. Rollback Plan

### 9.1 Migration Rollback

**Command**:
```bash
alembic downgrade -1
```

**Verification**:
```sql
-- Verify table dropped
SELECT table_name FROM information_schema.tables
WHERE table_name = 'podcast_ratings';  -- Should return 0 rows

-- Verify podcast columns dropped
SELECT column_name FROM information_schema.columns
WHERE table_name = 'podcasts' AND column_name IN ('avg_rating', 'rating_count');  -- Should return 0 rows
```

### 9.2 Data Loss Warning

⚠️ **WARNING**: Rolling back migration will DELETE all rating data permanently.

**Mitigation**:
- Backup database before migration: `pg_dump podforger > backup_pre_ratings.sql`
- Test migration in development first
- If rollback needed in production, export ratings first:
  ```sql
  COPY podcast_ratings TO '/tmp/ratings_backup.csv' CSV HEADER;
  ```

---

## 10. Definition of Done

**Part 1 Complete When**:

- [ ] Alembic migration file created and reviewed
- [ ] Migration upgrade runs successfully (creates table and columns)
- [ ] Migration downgrade runs successfully (drops table and columns)
- [ ] Migration is idempotent (can run twice without errors)
- [ ] PodcastRating SQLAlchemy model implemented
- [ ] Podcast model updated with avg_rating and rating_count
- [ ] All unit tests pass (20+ tests)
- [ ] All integration tests pass (8+ tests)
- [ ] Test coverage ≥ 85%
- [ ] `docs/db_datamodel.md` updated
- [ ] `CLAUDE.md` updated with notes
- [ ] Code review passed (zero CRITICAL, zero HIGH issues)
- [ ] Migration tested in development environment
- [ ] Database backup created before migration

---

## 11. Dependencies

**Required Before Starting**:
- PostgreSQL 15+ running
- Alembic configured
- SQLAlchemy 2.0+ installed
- Existing `users` and `podcasts` tables

**Blocks**:
- Part 2 (Backend API) - needs this database schema
- Part 3 (Frontend UI) - indirectly needs this (via Part 2 API)

---

## 12. Risk Assessment

### 12.1 Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Migration fails in production | LOW | HIGH | Test in dev/staging first, have rollback plan |
| Duplicate ratings bypass unique constraint | LOW | MEDIUM | Add API-level check as backup |
| Performance impact on podcast queries | LOW | MEDIUM | Monitor query times, adjust indexes if needed |
| Aggregate calculation drift | MEDIUM | MEDIUM | Part 2 will have reconciliation job |

### 12.2 Data Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Accidental data deletion | LOW | HIGH | Backup before migration |
| Constraint violations on existing data | VERY LOW | LOW | No existing ratings data yet |

---

## 13. Success Metrics

**Post-Implementation Metrics** (tracked in Part 2/3):
- Rating submission success rate > 95%
- Average query time for podcast list with ratings < 100ms
- Zero constraint violation errors in production
- Database size increase < 1MB per 5000 ratings

---

## 14. Related Documentation

- **Part 2**: F038-Part2-Backend-API.md (rating services and endpoints)
- **Part 3**: F038-Part3-Frontend-UI.md (rating components and integration)
- **Database Schema**: docs/db_datamodel.md (updated by this feature)
- **AI Development Workflow**: docs/AI_DEVELOPMENT_GUIDELINE.md

---

**Document End**
