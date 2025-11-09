# Implementation Prompt: F038-Part1 - Podcast Star Ratings (Database Schema & Models)

**AI Agent Role**: Developer Agent
**Feature**: F038-Part1 - Podcast Star Ratings (Database Schema & Models)
**Design Document**: `docs/design/F038-Part1-Database-Schema.md`
**Workflow**: TDD (RED-GREEN-REFACTOR)

---

## Instructions for AI Developer Agent

You are implementing **F038-Part1: Podcast Star Ratings - Database Schema & Models** following strict TDD discipline.

### Your Task

Create the database schema and SQLAlchemy models for a podcast rating system (1-5 stars) with the following deliverables:

1. **Alembic Migration** - Create `podcast_ratings` table and update `podcasts` table
2. **SQLAlchemy Models** - PodcastRating model and Podcast model updates
3. **Unit Tests** - Comprehensive model tests (20+ tests)
4. **Integration Tests** - Database constraint and migration tests (8+ tests)
5. **Documentation Updates** - Update `docs/db_datamodel.md`

---

## TDD Workflow (RED-GREEN-REFACTOR)

### 🔴 RED Phase: Write Failing Tests First

**STEP 1**: Read the design document completely
- File: `docs/design/F038-Part1-Database-Schema.md`
- Pay special attention to sections 2 (Database Changes) and 5 (Test Requirements)

**STEP 2**: Create test files BEFORE writing any implementation code

```bash
# Create test files (will fail initially - this is expected!)
touch backend/tests/unit/models/test_podcast_rating.py
touch backend/tests/integration/models/test_rating_constraints.py
```

**STEP 3**: Write all unit tests first (see section "Unit Tests to Write" below)

- Write tests in `backend/tests/unit/models/test_podcast_rating.py`
- Write 20+ tests covering model creation, validation, relationships, constraints
- **Tests MUST fail** initially (models don't exist yet)
- Run tests: `pytest backend/tests/unit/models/test_podcast_rating.py -v`
- **Verify tests fail** - this proves you're testing something!

**STEP 4**: Write integration tests

- Write tests in `backend/tests/integration/models/test_rating_constraints.py`
- Write 8+ tests covering database constraints, cascades, migration
- Tests will fail (table doesn't exist yet)

### 🟢 GREEN Phase: Write Minimal Code to Pass

**STEP 5**: Create Alembic migration

Create file: `backend/alembic/versions/YYYY_MM_DD_HHMM_f038_part1_ratings_schema.py`

```python
"""F038-Part1: Add podcast_ratings table and aggregate fields

Revision ID: f038_part1_ratings
Revises: <previous_revision>
Create Date: 2025-11-09
"""
from alembic import op
import sqlalchemy as sa

revision = 'f038_part1_ratings'
down_revision = '<previous_revision>'  # Update with actual previous revision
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

    # Create indexes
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

**STEP 6**: Run migration

```bash
cd backend
alembic upgrade head
```

**STEP 7**: Create SQLAlchemy models

Create file: `backend/app/models/podcast_rating.py`

```python
"""SQLAlchemy model for podcast ratings"""
from sqlalchemy import Column, Integer, Text, ForeignKey, CheckConstraint, TIMESTAMP, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import Base

class PodcastRating(Base):
    """User ratings for podcasts (1-5 stars)"""

    __tablename__ = "podcast_ratings"

    rating_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False)
    rating_value = Column(Integer, nullable=False)
    review_text = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="podcast_ratings")
    podcast = relationship("Podcast", back_populates="ratings")

    # Table constraints
    __table_args__ = (
        CheckConstraint('rating_value >= 1 AND rating_value <= 5', name='ck_podcast_ratings_rating_value'),
        CheckConstraint('review_text IS NULL OR length(review_text) <= 2000', name='ck_podcast_ratings_review_length'),
        Index('uq_podcast_ratings_user_podcast', 'user_id', 'podcast_id', unique=True),
        Index('idx_podcast_ratings_podcast_id', 'podcast_id'),
        Index('idx_podcast_ratings_user_id', 'user_id'),
        Index('idx_podcast_ratings_created_at', 'created_at'),
    )

    def __repr__(self):
        return f"<PodcastRating(rating_id={self.rating_id}, podcast_id={self.podcast_id}, user_id={self.user_id}, rating={self.rating_value})>"
```

**STEP 8**: Update Podcast model

Update file: `backend/app/models/podcast.py`

Add these fields to the Podcast model:

```python
from sqlalchemy import DECIMAL

# Add to Podcast class
avg_rating = Column(DECIMAL(3, 2), nullable=True)
rating_count = Column(Integer, server_default='0', nullable=False)

# Add relationship
ratings = relationship("PodcastRating", back_populates="podcast", cascade="all, delete-orphan")
```

**STEP 9**: Update User model

Update file: `backend/app/models/user.py`

Add relationship to User model:

```python
# Add to User class
podcast_ratings = relationship("PodcastRating", back_populates="user", cascade="all, delete-orphan")
```

**STEP 10**: Run tests again

```bash
pytest backend/tests/unit/models/test_podcast_rating.py -v
pytest backend/tests/integration/models/test_rating_constraints.py -v
```

**Tests should now pass!** ✅

### 🔵 REFACTOR Phase: Clean Up Code

**STEP 11**: Review and refactor

- Extract any magic numbers to constants
- Add comprehensive docstrings
- Ensure type hints are complete
- Follow PodForger naming conventions (snake_case)

**STEP 12**: Verify test coverage

```bash
pytest --cov=backend/app/models/podcast_rating --cov-report=term-missing backend/tests/unit/models/test_podcast_rating.py
```

**Target**: 85%+ coverage

---

## Unit Tests to Write

**File**: `backend/tests/unit/models/test_podcast_rating.py`

```python
"""Unit tests for PodcastRating model"""
import pytest
from sqlalchemy.exc import IntegrityError
from app.models.podcast_rating import PodcastRating
from app.models.podcast import Podcast
from app.models.user import User

class TestPodcastRatingModel:
    """Unit tests for PodcastRating model"""

    def test_create_podcast_rating_with_valid_data(self, test_db, sample_user, sample_podcast):
        """Should create rating with valid data"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5,
            review_text="Excellent podcast!"
        )
        test_db.add(rating)
        test_db.commit()

        assert rating.rating_id is not None
        assert rating.user_id == sample_user.user_id
        assert rating.podcast_id == sample_podcast.podcast_id
        assert rating.rating_value == 5
        assert rating.review_text == "Excellent podcast!"
        assert rating.created_at is not None
        assert rating.updated_at is not None

    def test_create_podcast_rating_without_review_text(self, test_db, sample_user, sample_podcast):
        """Should create rating without review text"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=4
        )
        test_db.add(rating)
        test_db.commit()

        assert rating.rating_id is not None
        assert rating.review_text is None

    def test_rating_value_cannot_be_0(self, test_db, sample_user, sample_podcast):
        """Should reject rating value of 0"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=0
        )
        test_db.add(rating)

        with pytest.raises(IntegrityError):
            test_db.commit()

    def test_rating_value_cannot_be_6(self, test_db, sample_user, sample_podcast):
        """Should reject rating value of 6"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=6
        )
        test_db.add(rating)

        with pytest.raises(IntegrityError):
            test_db.commit()

    def test_rating_value_cannot_be_negative(self, test_db, sample_user, sample_podcast):
        """Should reject negative rating value"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=-1
        )
        test_db.add(rating)

        with pytest.raises(IntegrityError):
            test_db.commit()

    def test_review_text_max_length_2000_chars(self, test_db, sample_user, sample_podcast):
        """Should reject review text > 2000 chars"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5,
            review_text="x" * 2001
        )
        test_db.add(rating)

        with pytest.raises(IntegrityError):
            test_db.commit()

    def test_user_can_rate_same_podcast_only_once(self, test_db, sample_user, sample_podcast):
        """Should prevent duplicate ratings (unique constraint)"""
        # Create first rating
        rating1 = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        test_db.add(rating1)
        test_db.commit()

        # Attempt duplicate rating
        rating2 = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=3
        )
        test_db.add(rating2)

        with pytest.raises(IntegrityError):
            test_db.commit()

    def test_user_can_rate_different_podcasts(self, test_db, sample_user, sample_podcast, another_podcast):
        """Should allow user to rate multiple podcasts"""
        rating1 = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        rating2 = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=another_podcast.podcast_id,
            rating_value=4
        )
        test_db.add_all([rating1, rating2])
        test_db.commit()

        assert rating1.rating_id is not None
        assert rating2.rating_id is not None

    def test_different_users_can_rate_same_podcast(self, test_db, sample_user, another_user, sample_podcast):
        """Should allow different users to rate same podcast"""
        rating1 = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        rating2 = PodcastRating(
            user_id=another_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=3
        )
        test_db.add_all([rating1, rating2])
        test_db.commit()

        assert rating1.rating_id is not None
        assert rating2.rating_id is not None

    def test_rating_has_user_relationship(self, test_db, sample_user, sample_podcast):
        """Should have relationship to User model"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        test_db.add(rating)
        test_db.commit()

        assert rating.user is not None
        assert rating.user.user_id == sample_user.user_id

    def test_rating_has_podcast_relationship(self, test_db, sample_user, sample_podcast):
        """Should have relationship to Podcast model"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        test_db.add(rating)
        test_db.commit()

        assert rating.podcast is not None
        assert rating.podcast.podcast_id == sample_podcast.podcast_id

    def test_deleting_user_deletes_ratings_cascade(self, test_db, sample_user, sample_podcast):
        """Should cascade delete ratings when user deleted"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        test_db.add(rating)
        test_db.commit()

        rating_id = rating.rating_id

        # Delete user
        test_db.delete(sample_user)
        test_db.commit()

        # Rating should be deleted
        deleted_rating = test_db.query(PodcastRating).filter_by(rating_id=rating_id).first()
        assert deleted_rating is None

    def test_deleting_podcast_deletes_ratings_cascade(self, test_db, sample_user, sample_podcast):
        """Should cascade delete ratings when podcast deleted"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=5
        )
        test_db.add(rating)
        test_db.commit()

        rating_id = rating.rating_id

        # Delete podcast
        test_db.delete(sample_podcast)
        test_db.commit()

        # Rating should be deleted
        deleted_rating = test_db.query(PodcastRating).filter_by(rating_id=rating_id).first()
        assert deleted_rating is None

    def test_updated_at_changes_on_update(self, test_db, sample_user, sample_podcast):
        """Should update updated_at timestamp when rating updated"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=3
        )
        test_db.add(rating)
        test_db.commit()

        original_updated_at = rating.updated_at

        # Update rating
        rating.rating_value = 5
        test_db.commit()

        assert rating.updated_at > original_updated_at

    def test_created_at_does_not_change_on_update(self, test_db, sample_user, sample_podcast):
        """Should NOT change created_at when rating updated"""
        rating = PodcastRating(
            user_id=sample_user.user_id,
            podcast_id=sample_podcast.podcast_id,
            rating_value=3
        )
        test_db.add(rating)
        test_db.commit()

        original_created_at = rating.created_at

        # Update rating
        rating.rating_value = 5
        test_db.commit()

        assert rating.created_at == original_created_at

    def test_podcast_has_avg_rating_field(self, test_db, sample_podcast):
        """Should have avg_rating field on Podcast model"""
        assert hasattr(sample_podcast, 'avg_rating')

    def test_podcast_has_rating_count_field(self, test_db, sample_podcast):
        """Should have rating_count field on Podcast model"""
        assert hasattr(sample_podcast, 'rating_count')
        assert sample_podcast.rating_count == 0  # Default value

    def test_avg_rating_accepts_decimal_values(self, test_db, sample_podcast):
        """Should accept decimal values for avg_rating (e.g., 4.75)"""
        sample_podcast.avg_rating = 4.75
        test_db.commit()

        assert sample_podcast.avg_rating == 4.75

# Add more tests as needed (target: 20+ tests total)
```

**Test Fixtures** (`backend/tests/conftest.py`):

Add these fixtures if they don't exist:

```python
@pytest.fixture
def sample_user(test_db):
    """Create sample user for testing"""
    user = User(
        email="test@example.com",
        hashed_password="hashed",
        first_name="Test",
        last_name="User"
    )
    test_db.add(user)
    test_db.commit()
    return user

@pytest.fixture
def another_user(test_db):
    """Create another user for testing"""
    user = User(
        email="another@example.com",
        hashed_password="hashed",
        first_name="Another",
        last_name="User"
    )
    test_db.add(user)
    test_db.commit()
    return user

@pytest.fixture
def sample_podcast(test_db, sample_user):
    """Create sample podcast for testing"""
    podcast = Podcast(
        user_id=sample_user.user_id,
        title="Test Podcast",
        description="Test description",
        language_code="en"
    )
    test_db.add(podcast)
    test_db.commit()
    return podcast

@pytest.fixture
def another_podcast(test_db, sample_user):
    """Create another podcast for testing"""
    podcast = Podcast(
        user_id=sample_user.user_id,
        title="Another Podcast",
        description="Another description",
        language_code="en"
    )
    test_db.add(podcast)
    test_db.commit()
    return podcast
```

---

## Integration Tests to Write

**File**: `backend/tests/integration/models/test_rating_constraints.py`

```python
"""Integration tests for database constraints on podcast_ratings"""
import pytest
from sqlalchemy.exc import IntegrityError
from app.models.podcast_rating import PodcastRating

class TestRatingDatabaseConstraints:
    """Integration tests for podcast_ratings database constraints"""

    def test_unique_constraint_enforced_at_db_level(self, test_db, sample_user, sample_podcast):
        """Should enforce unique(user_id, podcast_id) at database level"""
        # Insert first rating directly via SQL
        test_db.execute(
            "INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (:u, :p, :r)",
            {"u": sample_user.user_id, "p": sample_podcast.podcast_id, "r": 5}
        )
        test_db.commit()

        # Attempt duplicate insert
        with pytest.raises(IntegrityError):
            test_db.execute(
                "INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (:u, :p, :r)",
                {"u": sample_user.user_id, "p": sample_podcast.podcast_id, "r": 3}
            )
            test_db.commit()

    def test_rating_value_check_constraint_enforced(self, test_db, sample_user, sample_podcast):
        """Should enforce rating_value between 1 and 5 at database level"""
        with pytest.raises(IntegrityError):
            test_db.execute(
                "INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (:u, :p, :r)",
                {"u": sample_user.user_id, "p": sample_podcast.podcast_id, "r": 10}
            )
            test_db.commit()

    def test_review_length_check_constraint_enforced(self, test_db, sample_user, sample_podcast):
        """Should enforce review_text max length at database level"""
        with pytest.raises(IntegrityError):
            test_db.execute(
                "INSERT INTO podcast_ratings (user_id, podcast_id, rating_value, review_text) VALUES (:u, :p, :r, :t)",
                {"u": sample_user.user_id, "p": sample_podcast.podcast_id, "r": 5, "t": "x" * 2001}
            )
            test_db.commit()

    def test_foreign_key_cascade_on_user_delete(self, test_db, sample_user, sample_podcast):
        """Should cascade delete ratings when user deleted"""
        rating_id = test_db.execute(
            "INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (:u, :p, :r) RETURNING rating_id",
            {"u": sample_user.user_id, "p": sample_podcast.podcast_id, "r": 5}
        ).scalar()
        test_db.commit()

        # Delete user
        test_db.execute("DELETE FROM users WHERE user_id = :u", {"u": sample_user.user_id})
        test_db.commit()

        # Rating should be deleted
        result = test_db.execute(
            "SELECT COUNT(*) FROM podcast_ratings WHERE rating_id = :r",
            {"r": rating_id}
        ).scalar()
        assert result == 0

    def test_foreign_key_cascade_on_podcast_delete(self, test_db, sample_user, sample_podcast):
        """Should cascade delete ratings when podcast deleted"""
        rating_id = test_db.execute(
            "INSERT INTO podcast_ratings (user_id, podcast_id, rating_value) VALUES (:u, :p, :r) RETURNING rating_id",
            {"u": sample_user.user_id, "p": sample_podcast.podcast_id, "r": 5}
        ).scalar()
        test_db.commit()

        # Delete podcast
        test_db.execute("DELETE FROM podcasts WHERE podcast_id = :p", {"p": sample_podcast.podcast_id})
        test_db.commit()

        # Rating should be deleted
        result = test_db.execute(
            "SELECT COUNT(*) FROM podcast_ratings WHERE rating_id = :r",
            {"r": rating_id}
        ).scalar()
        assert result == 0

    # Add migration tests
    def test_migration_upgrade_creates_table(self, alembic_config):
        """Should create podcast_ratings table on upgrade"""
        # Test upgrade
        alembic.command.upgrade(alembic_config, "head")

        # Verify table exists
        # (implementation depends on test setup)

    def test_migration_downgrade_drops_table(self, alembic_config):
        """Should drop podcast_ratings table on downgrade"""
        # Test downgrade
        alembic.command.downgrade(alembic_config, "-1")

        # Verify table does not exist

    def test_migration_is_idempotent(self, alembic_config):
        """Should be able to run migration multiple times"""
        alembic.command.upgrade(alembic_config, "head")
        alembic.command.upgrade(alembic_config, "head")  # Should not fail

# Add more tests as needed (target: 8+ tests total)
```

---

## Documentation Updates

**STEP 13**: Update `docs/db_datamodel.md`

1. Update table count in header: `42 tables` → `43 tables`

2. Add new section after existing tables:

```markdown
#### Table: `podcast_ratings`
- **Type**: Table
- **Description**: User ratings for podcasts (1-5 stars)

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| rating_id | INTEGER (PK) | NO | auto | Primary key |
| user_id | INTEGER (FK) | NO | - | Foreign key to users |
| podcast_id | INTEGER (FK) | NO | - | Foreign key to podcasts |
| rating_value | INTEGER | NO | - | Rating value (1-5 stars) |
| review_text | TEXT | YES | NULL | Optional review text (max 2000 chars) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | now() | Creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | now() | Last update timestamp |

**Indexes**:
- PRIMARY KEY: `pk_podcast_ratings` on (rating_id)
- UNIQUE INDEX: `uq_podcast_ratings_user_podcast` on (user_id, podcast_id)
- INDEX: `idx_podcast_ratings_podcast_id` on (podcast_id)
- INDEX: `idx_podcast_ratings_user_id` on (user_id)
- INDEX: `idx_podcast_ratings_created_at` on (created_at)

**Constraints**:
- CHECK: `ck_podcast_ratings_rating_value` - rating_value BETWEEN 1 AND 5
- CHECK: `ck_podcast_ratings_review_length` - review_text IS NULL OR length(review_text) <= 2000

**Foreign Keys**:
- user_id → users(user_id) ON DELETE CASCADE
- podcast_id → podcasts(podcast_id) ON DELETE CASCADE

**Referenced By**: None

**Notes**:
- Business rule: 1 rating per user per podcast (enforced by unique constraint)
- Cascade deletes ensure GDPR compliance (delete user → delete ratings)
- review_text is optional (users can rate without review)
```

3. Update `podcasts` table section:
   - Add `avg_rating` and `rating_count` to fields table
   - Add `idx_podcasts_avg_rating` to indexes
   - Update "Referenced By" to include `podcast_ratings`

---

## Critical Reminders

### PodForger Coding Guidelines (from CLAUDE.md)

1. **TDD MANDATORY**: Tests BEFORE implementation (RED-GREEN-REFACTOR)
2. **No TODOs**: Complete implementations only
3. **No stubs**: No `raise NotImplementedError()` or placeholder functions
4. **80%+ coverage**: Test coverage MUST be ≥ 85%
5. **Type hints**: All functions must have type hints
6. **Docstrings**: All public functions must have docstrings
7. **snake_case**: Python naming convention (not camelCase)

### Pain Point Mitigations

**From AI Development Guideline** - you MUST address these:

1. **Database Changes Without Documentation** ⚠️ CRITICAL
   - ✅ Migration created
   - ✅ `docs/db_datamodel.md` updated with full table spec
   - ✅ Table count updated in header

2. **Tests Written After Implementation** ⚠️ CRITICAL
   - ✅ Write ALL tests BEFORE writing models
   - ✅ Verify tests fail initially (RED phase)
   - ✅ Tests pass after implementation (GREEN phase)

3. **Partial Implementations** ⚠️ CRITICAL
   - ❌ NO TODO comments in code
   - ❌ NO stub functions
   - ❌ NO incomplete features

---

## Definition of Done for Part 1

Before marking this task complete, verify:

- [ ] All tests written FIRST (RED phase completed)
- [ ] All tests pass (GREEN phase completed)
- [ ] Test coverage ≥ 85%
- [ ] Migration created with upgrade() and downgrade()
- [ ] Migration tested (upgrade + downgrade)
- [ ] PodcastRating model created with all fields
- [ ] Podcast model updated with avg_rating and rating_count
- [ ] User model updated with podcast_ratings relationship
- [ ] All relationships configured correctly
- [ ] All constraints working (unique, check, foreign key)
- [ ] Cascade deletes working
- [ ] `docs/db_datamodel.md` updated
- [ ] No TODO comments in code
- [ ] No stub functions
- [ ] Type hints on all functions
- [ ] Docstrings on all models and methods

---

## Implementation Report Template

When you complete implementation, create file: `docs/reports/F038-Part1-implementation-report.md`

```markdown
# Implementation Report: F038-Part1

**Implemented by**: AI Developer Agent
**Date**: YYYY-MM-DD
**Status**: Complete

## What Was Implemented

- Alembic migration: `backend/alembic/versions/YYYY_MM_DD_HHMM_f038_part1_ratings_schema.py`
- SQLAlchemy model: `backend/app/models/podcast_rating.py`
- Model updates: `backend/app/models/podcast.py`, `backend/app/models/user.py`
- Unit tests: `backend/tests/unit/models/test_podcast_rating.py` (20 tests)
- Integration tests: `backend/tests/integration/models/test_rating_constraints.py` (8 tests)

## Test Results

```bash
pytest backend/tests/unit/models/test_podcast_rating.py -v
# [paste test output]

pytest --cov=backend/app/models/podcast_rating --cov-report=term-missing
# [paste coverage report]
```

## Migration Verification

```bash
alembic upgrade head
# [paste output]

alembic downgrade -1
# [paste output]

alembic upgrade head
# [paste output - idempotency test]
```

## Documentation Updates

- Updated `docs/db_datamodel.md` (table count, podcast_ratings spec, podcasts updates)

## Challenges Encountered

[List any challenges and how they were resolved]

## Ready for Code Review

This implementation is ready for code review per F038-Part1-review-prompt.md
```

---

**END OF IMPLEMENTATION PROMPT**
