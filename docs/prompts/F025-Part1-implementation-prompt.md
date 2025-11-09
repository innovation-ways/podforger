# Implementation Prompt: F025-Part1 - Episode Publishing Control (Database Schema & Models)

**For**: AI Developer Agent
**Feature**: F025-Part1 - Database Schema & Models
**Design Document**: `docs/design/F025-Part1-Database-Schema-Models.md`
**Implementation Time Estimate**: 2-3 hours
**Test Coverage Requirement**: 85%+

---

## 1. Your Role

You are an AI Developer Agent implementing F025-Part1 (Database Schema & Models) for PodForger.

**Your primary objectives**:
1. Follow strict **TDD** (RED-GREEN-REFACTOR)
2. Write tests BEFORE implementation
3. Achieve 85%+ test coverage
4. Complete implementations (no TODOs, no placeholders)
5. Update documentation

---

## 2. What You're Implementing

Add database fields for episode visibility and user subscription tiers:

**Database Changes**:
- Add `is_public` boolean to `episodes` table (default: false)
- Add `subscription_tier` enum to `users` table (default: 'free')
- Create indexes for query performance
- Add CHECK constraint on subscription_tier

**Model Changes**:
- Update `Episode` model with `is_public` field
- Update `User` model with `subscription_tier` field
- Add helper properties (`user.is_pro`, `episode.visibility_status`)

---

## 3. Design Document

**CRITICAL**: Read the complete design document first:
- **File**: `docs/design/F025-Part1-Database-Schema-Models.md`
- **Sections to focus on**:
  - Section 2: Database Changes
  - Section 3: Model Changes
  - Section 4: Test Requirements

---

## 4. TDD Workflow (MANDATORY)

### 4.1 RED-GREEN-REFACTOR Discipline

**You MUST follow this exact sequence**:

```
1. 🔴 RED: Write failing test
2. 🟢 GREEN: Write minimal code to pass
3. 🔵 REFACTOR: Clean up code
4. ✅ VERIFY: Run all tests
```

**Example TDD Flow**:

```python
# 🔴 RED: Write failing test FIRST
def test_episode_is_public_defaults_to_false(db_session):
    """Episode should default to private (is_public=false)"""
    # Arrange
    episode = Episode(
        podcast_id=1,
        episode_number=1,
        title="Test Episode"
    )

    # Act
    db_session.add(episode)
    db_session.commit()
    db_session.refresh(episode)

    # Assert
    assert episode.is_public is False  # Test will FAIL (field doesn't exist yet)

# 🟢 GREEN: Add field to model
class Episode(Base):
    # ... existing fields ...
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)

# ✅ VERIFY: Test now PASSES
# pytest backend/tests/unit/models/test_episode_model.py::test_episode_is_public_defaults_to_false
```

### 4.2 Test-First Checklist

Before writing ANY implementation code:

- [ ] Migration tests written (5+ tests)
- [ ] Episode model tests written (7+ tests)
- [ ] User model tests written (8+ tests)
- [ ] All tests run and FAIL (proves they test something)

**Only then** write implementation code.

---

## 5. Implementation Tasks

### Task 1: Create Alembic Migration (TDD)

**Step 1: Write migration tests FIRST** 🔴

File: `backend/tests/migrations/test_f025_part1_migration.py`

```python
import pytest
from sqlalchemy import inspect, text
from alembic.config import Config
from alembic import command

class TestF025Part1Migration:
    """Test F025-Part1 migration adds episode visibility and user subscription tier"""

    def test_upgrade_adds_episodes_is_public_column(self, db_session):
        """Migration should add is_public column to episodes table"""
        # This will FAIL until migration is created
        inspector = inspect(db_session.bind)
        columns = [col['name'] for col in inspector.get_columns('episodes')]
        assert 'is_public' in columns

    def test_upgrade_adds_users_subscription_tier_column(self, db_session):
        """Migration should add subscription_tier column to users table"""
        inspector = inspect(db_session.bind)
        columns = [col['name'] for col in inspector.get_columns('users')]
        assert 'subscription_tier' in columns

    def test_episodes_is_public_has_default_false(self, db_session):
        """is_public should have server default of false"""
        result = db_session.execute(
            text("SELECT column_default FROM information_schema.columns WHERE table_name='episodes' AND column_name='is_public'")
        ).scalar()
        assert result == 'false'

    def test_users_subscription_tier_has_check_constraint(self, db_session):
        """subscription_tier should have CHECK constraint"""
        inspector = inspect(db_session.bind)
        constraints = inspector.get_check_constraints('users')
        constraint_names = [c['name'] for c in constraints]
        assert 'ck_users_subscription_tier' in constraint_names

    def test_migration_creates_indexes(self, db_session):
        """Migration should create indexes on is_public and subscription_tier"""
        inspector = inspect(db_session.bind)

        # Check episodes index
        episodes_indexes = inspector.get_indexes('episodes')
        episodes_index_names = [idx['name'] for idx in episodes_indexes]
        assert 'idx_episodes_is_public' in episodes_index_names

        # Check users index
        users_indexes = inspector.get_indexes('users')
        users_index_names = [idx['name'] for idx in users_indexes]
        assert 'idx_users_subscription_tier' in users_index_names
```

**Step 2: Create migration** 🟢

```bash
# Generate migration file
cd backend
alembic revision -m "f025_part1_episode_visibility"
```

File: `backend/alembic/versions/YYYY_MM_DD_HHMM_f025_part1_episode_visibility.py`

```python
"""F025-Part1: Add episode visibility and user subscription tier

Revision ID: <generated>
Revises: <previous_revision>
Create Date: <generated>

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '<generated>'
down_revision = '<previous_revision>'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add is_public to episodes and subscription_tier to users"""

    # Add subscription_tier to users
    op.add_column(
        'users',
        sa.Column(
            'subscription_tier',
            sa.String(20),
            nullable=False,
            server_default='free',
            comment='User subscription tier: free, pro, enterprise'
        )
    )

    # Add CHECK constraint for subscription_tier
    op.create_check_constraint(
        'ck_users_subscription_tier',
        'users',
        "subscription_tier IN ('free', 'pro', 'enterprise')"
    )

    # Add index on subscription_tier
    op.create_index(
        'idx_users_subscription_tier',
        'users',
        ['subscription_tier']
    )

    # Add is_public to episodes
    op.add_column(
        'episodes',
        sa.Column(
            'is_public',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('false'),
            comment='Whether episode is visible in community library'
        )
    )

    # Add index on is_public
    op.create_index(
        'idx_episodes_is_public',
        'episodes',
        ['is_public']
    )


def downgrade() -> None:
    """Remove is_public and subscription_tier"""

    # Drop episodes columns and indexes
    op.drop_index('idx_episodes_is_public', table_name='episodes')
    op.drop_column('episodes', 'is_public')

    # Drop users columns, constraints, and indexes
    op.drop_index('idx_users_subscription_tier', table_name='users')
    op.drop_constraint('ck_users_subscription_tier', 'users', type_='check')
    op.drop_column('users', 'subscription_tier')
```

**Step 3: Test migration** ✅

```bash
# Run migration
alembic upgrade head

# Verify columns added
psql -U postgres -d podforger -c "\d episodes"
psql -U postgres -d podforger -c "\d users"

# Run migration tests
pytest backend/tests/migrations/test_f025_part1_migration.py -v

# Test downgrade
alembic downgrade -1

# Test idempotency (upgrade again)
alembic upgrade head
```

---

### Task 2: Update Episode Model (TDD)

**Step 1: Write model tests FIRST** 🔴

File: `backend/tests/unit/models/test_episode_model.py`

Add these tests (they will FAIL initially):

```python
class TestEpisodeVisibility:
    """Test episode is_public field"""

    def test_episode_is_public_defaults_to_false(self, db_session):
        """New episodes should default to private"""
        episode = Episode(
            podcast_id=1,
            episode_number=1,
            title="Test Episode"
        )
        db_session.add(episode)
        db_session.commit()
        db_session.refresh(episode)

        assert episode.is_public is False

    def test_episode_can_be_created_as_public(self, db_session):
        """Episodes can be explicitly created as public"""
        episode = Episode(
            podcast_id=1,
            episode_number=1,
            title="Public Episode",
            is_public=True
        )
        db_session.add(episode)
        db_session.commit()
        db_session.refresh(episode)

        assert episode.is_public is True

    def test_episode_can_be_created_as_private(self, db_session):
        """Episodes can be explicitly created as private"""
        episode = Episode(
            podcast_id=1,
            episode_number=1,
            title="Private Episode",
            is_public=False
        )
        db_session.add(episode)
        db_session.commit()
        db_session.refresh(episode)

        assert episode.is_public is False

    def test_episode_is_public_can_be_updated(self, db_session):
        """Episode visibility can be toggled"""
        episode = Episode(
            podcast_id=1,
            episode_number=1,
            title="Test Episode"
        )
        db_session.add(episode)
        db_session.commit()

        # Change to public
        episode.is_public = True
        db_session.commit()
        db_session.refresh(episode)
        assert episode.is_public is True

        # Change back to private
        episode.is_public = False
        db_session.commit()
        db_session.refresh(episode)
        assert episode.is_public is False

    def test_episode_is_public_cannot_be_null(self, db_session):
        """is_public must be boolean (not null)"""
        # This should raise IntegrityError
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            db_session.execute(
                text("INSERT INTO episodes (podcast_id, episode_number, title, is_public) VALUES (1, 1, 'Test', NULL)")
            )
            db_session.commit()

    def test_episode_visibility_status_returns_public(self, db_session):
        """visibility_status property should return 'Public' for public episodes"""
        episode = Episode(
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            is_public=True
        )
        assert episode.visibility_status == "Public"

    def test_episode_visibility_status_returns_private(self, db_session):
        """visibility_status property should return 'Private' for private episodes"""
        episode = Episode(
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            is_public=False
        )
        assert episode.visibility_status == "Private"
```

**Step 2: Update Episode model** 🟢

File: `backend/app/models/episode.py`

```python
from sqlalchemy import Boolean, text
from sqlalchemy.orm import Mapped, mapped_column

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

    # Helper property
    @property
    def visibility_status(self) -> str:
        """Return human-readable visibility status"""
        return "Public" if self.is_public else "Private"
```

**Step 3: Run tests** ✅

```bash
pytest backend/tests/unit/models/test_episode_model.py::TestEpisodeVisibility -v
```

---

### Task 3: Update User Model (TDD)

**Step 1: Write model tests FIRST** 🔴

File: `backend/tests/unit/models/test_user_model.py`

Add these tests:

```python
class TestUserSubscriptionTier:
    """Test user subscription_tier field"""

    def test_user_subscription_tier_defaults_to_free(self, db_session):
        """New users should default to free tier"""
        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        assert user.subscription_tier == "free"

    def test_user_can_be_created_with_pro_tier(self, db_session):
        """Users can be created with pro tier"""
        user = User(
            email="pro@example.com",
            hashed_password="hashed",
            first_name="Pro",
            last_name="User",
            subscription_tier="pro"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        assert user.subscription_tier == "pro"

    def test_user_can_be_created_with_enterprise_tier(self, db_session):
        """Users can be created with enterprise tier"""
        user = User(
            email="enterprise@example.com",
            hashed_password="hashed",
            first_name="Enterprise",
            last_name="User",
            subscription_tier="enterprise"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        assert user.subscription_tier == "enterprise"

    def test_user_subscription_tier_can_be_updated(self, db_session):
        """User subscription tier can be upgraded/downgraded"""
        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User"
        )
        db_session.add(user)
        db_session.commit()

        # Upgrade to pro
        user.subscription_tier = "pro"
        db_session.commit()
        db_session.refresh(user)
        assert user.subscription_tier == "pro"

        # Upgrade to enterprise
        user.subscription_tier = "enterprise"
        db_session.commit()
        db_session.refresh(user)
        assert user.subscription_tier == "enterprise"

    def test_user_subscription_tier_cannot_be_null(self, db_session):
        """subscription_tier must not be null"""
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            db_session.execute(
                text("INSERT INTO users (email, hashed_password, subscription_tier) VALUES ('test@example.com', 'hashed', NULL)")
            )
            db_session.commit()

    def test_user_subscription_tier_invalid_value_raises_error(self, db_session):
        """Invalid subscription tier should raise constraint error"""
        from sqlalchemy.exc import IntegrityError

        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User",
            subscription_tier="platinum"  # Invalid tier
        )

        with pytest.raises(IntegrityError):
            db_session.add(user)
            db_session.commit()

    # Helper property tests
    def test_user_is_free_returns_true_for_free_tier(self, db_session):
        """is_free should return True for free tier users"""
        user = User(
            email="free@example.com",
            hashed_password="hashed",
            subscription_tier="free"
        )
        assert user.is_free is True

    def test_user_is_free_returns_false_for_pro_tier(self, db_session):
        """is_free should return False for pro tier users"""
        user = User(
            email="pro@example.com",
            hashed_password="hashed",
            subscription_tier="pro"
        )
        assert user.is_free is False

    def test_user_is_pro_returns_true_for_pro_tier(self, db_session):
        """is_pro should return True for pro tier users"""
        user = User(
            email="pro@example.com",
            hashed_password="hashed",
            subscription_tier="pro"
        )
        assert user.is_pro is True

    def test_user_is_pro_returns_true_for_enterprise_tier(self, db_session):
        """is_pro should return True for enterprise tier users (pro or higher)"""
        user = User(
            email="enterprise@example.com",
            hashed_password="hashed",
            subscription_tier="enterprise"
        )
        assert user.is_pro is True

    def test_user_is_pro_returns_false_for_free_tier(self, db_session):
        """is_pro should return False for free tier users"""
        user = User(
            email="free@example.com",
            hashed_password="hashed",
            subscription_tier="free"
        )
        assert user.is_pro is False

    def test_user_is_enterprise_returns_true_for_enterprise_tier(self, db_session):
        """is_enterprise should return True for enterprise tier users"""
        user = User(
            email="enterprise@example.com",
            hashed_password="hashed",
            subscription_tier="enterprise"
        )
        assert user.is_enterprise is True

    def test_user_is_enterprise_returns_false_for_pro_tier(self, db_session):
        """is_enterprise should return False for pro tier users"""
        user = User(
            email="pro@example.com",
            hashed_password="hashed",
            subscription_tier="pro"
        )
        assert user.is_enterprise is False
```

**Step 2: Update User model** 🟢

File: `backend/app/models/user.py`

```python
from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column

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

    # Helper properties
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

**Step 3: Run tests** ✅

```bash
pytest backend/tests/unit/models/test_user_model.py::TestUserSubscriptionTier -v
```

---

### Task 4: Update Documentation

**File**: `docs/db_datamodel.md`

**Update episodes table** (around line 300):

Add after existing fields:
```markdown
| is_public               | BOOLEAN                  | NO       | false             | Public visibility for community library |
```

Add to indexes section:
```markdown
- INDEX: `idx_episodes_is_public` on (is_public)
```

**Update users table** (around line 995):

Add after existing fields:
```markdown
| subscription_tier       | VARCHAR(20)              | NO       | 'free'            | Subscription tier: free/pro/enterprise  |
```

Add to constraints section:
```markdown
- CHECK: `ck_users_subscription_tier` - subscription_tier IN ('free', 'pro', 'enterprise')
```

Add to indexes section:
```markdown
- INDEX: `idx_users_subscription_tier` on (subscription_tier)
```

**Update header** (line 8):
- Table count remains: 42 tables (no new tables added)

---

## 6. Verification Checklist

### Before Submitting

- [ ] All tests written BEFORE implementation (TDD followed)
- [ ] Migration upgrade/downgrade tested
- [ ] All tests passing (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (ruff check backend/)
- [ ] No type errors (mypy backend/app/models/)
- [ ] `docs/db_datamodel.md` updated
- [ ] Migration is idempotent (tested)

### Run These Commands

```bash
# 1. Run all tests
pytest backend/tests/unit/models/test_episode_model.py::TestEpisodeVisibility -v
pytest backend/tests/unit/models/test_user_model.py::TestUserSubscriptionTier -v
pytest backend/tests/migrations/test_f025_part1_migration.py -v

# 2. Check coverage
pytest --cov=backend/app/models --cov-report=term-missing

# 3. Lint
ruff check backend/app/models/

# 4. Type check
mypy backend/app/models/

# 5. Test migration
alembic upgrade head
alembic downgrade -1
alembic upgrade head  # Test idempotency
```

---

## 7. Pain Points to Avoid

**CRITICAL - Review these common mistakes**:

### ❌ Pitfall 1: Forgetting Server Defaults

**Wrong**:
```python
is_public: Mapped[bool] = mapped_column(Boolean, default=False)
```

**Right**:
```python
is_public: Mapped[bool] = mapped_column(
    Boolean,
    default=False,         # Python default
    server_default=text("false")  # Database default
)
```

### ❌ Pitfall 2: Migration Not Idempotent

**Wrong**:
```python
def upgrade():
    op.add_column('episodes', sa.Column('is_public', sa.Boolean()))
```

**Right**:
```python
def upgrade():
    # Check if column exists first (for idempotency)
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [col['name'] for col in inspector.get_columns('episodes')]

    if 'is_public' not in columns:
        op.add_column('episodes', sa.Column('is_public', sa.Boolean()))
```

**Better**: Use `IF NOT EXISTS` in raw SQL or accept that Alembic tracks revisions.

### ❌ Pitfall 3: Tests Not Following TDD

**Wrong Order**:
1. Write migration
2. Write models
3. Write tests

**Right Order (TDD)**:
1. Write tests (they FAIL)
2. Write migration
3. Write models
4. Tests now PASS

### ❌ Pitfall 4: Forgetting Downgrade

**Wrong**:
```python
def downgrade():
    pass  # TODO: implement later
```

**Right**:
```python
def downgrade():
    op.drop_index('idx_episodes_is_public', table_name='episodes')
    op.drop_column('episodes', 'is_public')
    # ... drop all changes
```

---

## 8. Final Deliverables

When you're done, you should have:

1. ✅ Alembic migration file (upgrade + downgrade)
2. ✅ Updated Episode model
3. ✅ Updated User model
4. ✅ 20+ unit tests (all passing)
5. ✅ 5+ migration tests (all passing)
6. ✅ Updated `docs/db_datamodel.md`
7. ✅ Implementation report

---

## 9. Implementation Report

After completing implementation, create:

**File**: `docs/reports/F025-Part1-implementation-report.md`

**Contents**:
1. What was implemented
2. Test coverage achieved
3. Any deviations from design
4. Issues encountered and resolutions
5. Migration commands executed
6. Files changed

---

## 10. Getting Help

If you encounter blockers:

1. **Migration fails**: Check existing database schema, verify column doesn't already exist
2. **Tests fail**: Verify test database is clean, check migration ran
3. **Type errors**: Verify SQLAlchemy 2.0 syntax, check imports
4. **Coverage low**: Add more edge case tests, test error conditions

---

**Good luck! Follow TDD strictly and you'll succeed.** 🚀
