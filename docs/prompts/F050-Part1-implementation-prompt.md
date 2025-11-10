# Implementation Prompt: F050-Part1 - Database Schema & Backend Models

**Feature ID**: F050-Part1
**Design Document**: `docs/design/F050-Part1-Database-Schema.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Playlist Functionality - Part 1: Database Schema & Backend Models
**Design Document**: `docs/design/F050-Part1-Database-Schema.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F050-Part1-Database-Schema.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `docs/db_datamodel.md` (current database schema)

**Verify Understanding**:
- What is the feature trying to achieve?
  - **Answer**: Enable users to create custom playlists mixing episodes from different podcasts
- What modules are affected (Backend, Frontend, Database)?
  - **Answer**: Database and Backend Models only (Part 1)
- What are the acceptance criteria?
  - **Answer**: Two new tables (`playlists`, `playlist_episodes`), Alembic migration, SQLAlchemy models, 90%+ test coverage
- What are the critical verification points?
  - **Answer**: Migration works (upgrade/downgrade), models have correct relationships, foreign key cascades work, unique constraints prevent duplicates

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**Before writing ANY implementation code**, create test files and write failing tests:

```python
# tests/unit/models/test_playlist.py
import pytest
from sqlalchemy.exc import IntegrityError
from app.models.playlist import Playlist
from app.models.playlist_episode import PlaylistEpisode

@pytest.mark.asyncio
async def test_create_playlist_with_valid_data(test_db, test_user):
    """Test creating a playlist with valid data"""
    playlist = Playlist(
        user_id=test_user.user_id,
        title="My Tech News",
        description="Best tech episodes",
        is_public=False
    )

    test_db.add(playlist)
    await test_db.commit()
    await test_db.refresh(playlist)

    assert playlist.playlist_id is not None
    assert playlist.title == "My Tech News"
    assert playlist.is_public is False
    assert playlist.created_at is not None
    assert playlist.updated_at is not None

@pytest.mark.asyncio
async def test_playlist_title_required(test_db, test_user):
    """Test that playlist title is required"""
    playlist = Playlist(
        user_id=test_user.user_id,
        title=None,
        is_public=False
    )

    test_db.add(playlist)
    with pytest.raises(IntegrityError):
        await test_db.commit()

@pytest.mark.asyncio
async def test_playlist_cascade_delete_on_user_delete(test_db, test_user):
    """Test that playlists are deleted when user is deleted"""
    playlist = Playlist(
        user_id=test_user.user_id,
        title="Test Playlist",
        is_public=False
    )

    test_db.add(playlist)
    await test_db.commit()
    playlist_id = playlist.playlist_id

    # Delete user
    await test_db.delete(test_user)
    await test_db.commit()

    # Verify playlist was deleted
    result = await test_db.get(Playlist, playlist_id)
    assert result is None
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/models/test_playlist.py -v`
- Verify test fails with expected error (e.g., ImportError, table doesn't exist)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**Step 1: Create Alembic Migration**

```bash
# Generate migration file
alembic revision -m "F050-Part1: Add playlist tables"
```

Edit the generated migration file:

```python
# alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py
"""F050-Part1: Add playlist tables

Revision ID: <generated_id>
Revises: <previous_revision>
Create Date: 2025-11-10 14:00:00
"""
from alembic import op
import sqlalchemy as sa

def upgrade() -> None:
    # Create playlists table
    op.create_table(
        'playlists',
        sa.Column('playlist_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('playlist_id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE')
    )

    # Create indexes for playlists
    op.create_index('ix_playlists_playlist_id', 'playlists', ['playlist_id'])
    op.create_index('ix_playlists_user_id', 'playlists', ['user_id'])
    op.create_index('ix_playlists_is_public', 'playlists', ['is_public'], postgresql_where=sa.text('is_public = true'))

    # Create playlist_episodes table
    op.create_table(
        'playlist_episodes',
        sa.Column('playlist_episode_id', sa.Integer(), nullable=False),
        sa.Column('playlist_id', sa.Integer(), nullable=False),
        sa.Column('episode_id', sa.Integer(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('added_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('playlist_episode_id'),
        sa.ForeignKeyConstraint(['playlist_id'], ['playlists.playlist_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['episode_id'], ['episodes.episode_id'], ondelete='CASCADE'),
        sa.UniqueConstraint('playlist_id', 'episode_id', name='uq_playlist_episode'),
        sa.UniqueConstraint('playlist_id', 'position', name='uq_playlist_position')
    )

    # Create indexes for playlist_episodes
    op.create_index('ix_playlist_episodes_playlist_episode_id', 'playlist_episodes', ['playlist_episode_id'])
    op.create_index('ix_playlist_episodes_playlist_id', 'playlist_episodes', ['playlist_id'])
    op.create_index('ix_playlist_episodes_episode_id', 'playlist_episodes', ['episode_id'])
    op.create_index('ix_playlist_episodes_playlist_position', 'playlist_episodes', ['playlist_id', 'position'])

    # Create trigger for auto-updating updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_playlists_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER trigger_update_playlists_updated_at
        BEFORE UPDATE ON playlists
        FOR EACH ROW
        EXECUTE FUNCTION update_playlists_updated_at();
    """)

def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trigger_update_playlists_updated_at ON playlists")
    op.execute("DROP FUNCTION IF EXISTS update_playlists_updated_at()")
    op.drop_index('ix_playlist_episodes_playlist_position', 'playlist_episodes')
    op.drop_index('ix_playlist_episodes_episode_id', 'playlist_episodes')
    op.drop_index('ix_playlist_episodes_playlist_id', 'playlist_episodes')
    op.drop_index('ix_playlist_episodes_playlist_episode_id', 'playlist_episodes')
    op.drop_table('playlist_episodes')
    op.drop_index('ix_playlists_is_public', 'playlists')
    op.drop_index('ix_playlists_user_id', 'playlists')
    op.drop_index('ix_playlists_playlist_id', 'playlists')
    op.drop_table('playlists')
```

**Test migration**:
```bash
alembic upgrade head
alembic current
alembic downgrade -1
alembic upgrade head
```

**Step 2: Create SQLAlchemy Models**

Create `backend/app/models/playlist.py`:

```python
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Playlist(Base):
    """User-created playlist for curated episode listening experiences."""
    __tablename__ = "playlists"

    playlist_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    is_public = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="playlists")
    playlist_episodes = relationship(
        "PlaylistEpisode",
        back_populates="playlist",
        cascade="all, delete-orphan",
        order_by="PlaylistEpisode.position"
    )
```

Create `backend/app/models/playlist_episode.py`:

```python
from sqlalchemy import Column, Integer, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class PlaylistEpisode(Base):
    """Junction table linking episodes to playlists with ordering."""
    __tablename__ = "playlist_episodes"

    playlist_episode_id = Column(Integer, primary_key=True, index=True)
    playlist_id = Column(Integer, ForeignKey("playlists.playlist_id", ondelete="CASCADE"), nullable=False, index=True)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False)
    added_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    playlist = relationship("Playlist", back_populates="playlist_episodes")
    episode = relationship("Episode")

    # Constraints
    __table_args__ = (
        UniqueConstraint('playlist_id', 'episode_id', name='uq_playlist_episode'),
        UniqueConstraint('playlist_id', 'position', name='uq_playlist_position'),
    )
```

**Update User model** to add relationship:

```python
# In backend/app/models/user.py
# Add to User class:
playlists = relationship("Playlist", back_populates="user", cascade="all, delete-orphan")
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/models/ -v`
- Verify tests pass

---

#### 🔵 REFACTOR Phase: Improve Code Quality

After tests pass, refactor for quality:

**Add Model Methods** (if beneficial):

```python
# In Playlist model
class Playlist(Base):
    # ... existing code ...

    def get_episode_count(self) -> int:
        """Get the count of episodes in this playlist."""
        return len(self.playlist_episodes)

    def get_total_duration_minutes(self) -> int:
        """Calculate total duration of all episodes in minutes."""
        return sum(pe.episode.duration_minutes for pe in self.playlist_episodes)
```

**Add Docstrings**:

```python
class Playlist(Base):
    """
    User-created playlist for curated episode listening experiences.

    A playlist allows users to organize episodes from any podcast into
    custom collections. Playlists can be private or public, and maintain
    episode ordering via position numbers.

    Attributes:
        playlist_id: Primary key, auto-incremented
        user_id: Foreign key to users table (CASCADE delete)
        title: Playlist name (max 200 chars, required)
        description: Optional detailed description
        is_public: Visibility flag (False=private, True=public)
        created_at: Timestamp of playlist creation
        updated_at: Auto-updated timestamp on any change

    Relationships:
        user: Owner of the playlist
        playlist_episodes: Ordered collection of episodes in playlist

    Constraints:
        - Foreign key to users with CASCADE delete
        - Indexed on user_id for efficient user playlist queries
        - Partial index on is_public for public discovery
        - Trigger auto-updates updated_at on modifications
    """
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add comprehensive documentation

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create Alembic migration: `alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py`
  - Complete `upgrade()` function with table creation, indexes, constraints, triggers
  - Complete `downgrade()` function for complete rollback
- [ ] Test migration: `alembic upgrade head`
- [ ] Test rollback: `alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md`:
  - Update table count in header (42 → 44 tables)
  - Document `playlists` table with all columns, indexes, constraints
  - Document `playlist_episodes` table with all columns, indexes, constraints
  - Document foreign keys and cascade behavior
  - Document the updated_at trigger
- [ ] Update test database:
  - Verify `backend/tests/conftest.py` includes new models
  - Run migrations against test database
  - Verify tests run against new schema
- [ ] No seed data required for Part 1 (tables only)

**VERIFICATION**:
```bash
# Test migration
alembic upgrade head
alembic current
# Should show F050-Part1 migration as current

# Test rollback
alembic downgrade -1
alembic current
# Should show previous migration

# Test re-upgrade
alembic upgrade head

# Verify docs updated
git diff docs/db_datamodel.md
# Should show:
# - Table count 42 → 44
# - New playlists table documentation
# - New playlist_episodes table documentation
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**NOT APPLICABLE FOR PART 1** - No API endpoints in this part.

API endpoints will be implemented in Part 2.

---

#### 3.3 Seed Data Checklist ⚠️

**NOT APPLICABLE FOR PART 1** - No seed data required.

Part 1 only creates database tables and models. No configuration or reference data is needed.

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 90% test coverage for models
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (missing required fields, foreign key violations)
- [ ] Test edge cases (boundary values, null description, cascade deletes)
- [ ] Test unique constraints (duplicate episodes, duplicate positions)
- [ ] Test relationships (user → playlists, playlist → episodes)
- [ ] No skipped tests (unless explicitly justified)

**Test Categories**:

1. **Playlist Model Tests** (8 tests minimum):
   - `test_create_playlist_with_valid_data` - Basic creation
   - `test_create_playlist_without_title` - Required field validation
   - `test_create_playlist_with_long_title` - Length constraint (200 chars)
   - `test_playlist_default_is_public_false` - Default value
   - `test_playlist_cascade_delete_on_user_delete` - Foreign key cascade
   - `test_playlist_updated_at_auto_updates` - Trigger behavior
   - `test_playlist_relationship_to_user` - Relationship loading
   - `test_playlist_relationship_to_episodes` - Episode collection

2. **PlaylistEpisode Model Tests** (7 tests minimum):
   - `test_create_playlist_episode_with_valid_data` - Basic creation
   - `test_playlist_episode_unique_constraint_episode` - Duplicate episode prevention
   - `test_playlist_episode_unique_constraint_position` - Duplicate position prevention
   - `test_playlist_episode_cascade_delete_on_playlist_delete` - Playlist cascade
   - `test_playlist_episode_cascade_delete_on_episode_delete` - Episode cascade
   - `test_playlist_episode_ordering_by_position` - Order by position
   - `test_playlist_episode_relationship_to_episode` - Episode data access

3. **Integration Tests** (3 tests minimum):
   - `test_create_playlist_with_episodes` - Full playlist creation workflow
   - `test_reorder_playlist_episodes` - Position updates
   - `test_query_user_playlists_with_episode_counts` - Query optimization

**VERIFICATION**:
```bash
# Run tests with coverage
pytest tests/unit/models/test_playlist.py tests/unit/models/test_playlist_episode.py \
  --cov=app.models.playlist \
  --cov=app.models.playlist_episode \
  --cov-report=term-missing \
  --cov-report=html

# Check coverage percentage
# Must be ≥ 90%
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (SQLAlchemy ORM handles this automatically)
- [ ] Validate title length (max 200 chars via model constraint)
- [ ] Validate position is positive integer (add validation in Part 2 service layer)
- [ ] Foreign key constraints prevent orphaned records
- [ ] Cascade deletes prevent dangling references
- [ ] No SQL injection possible (using ORM, not raw SQL)
- [ ] No hardcoded secrets (N/A for models)

**Security Considerations for Part 1**:
1. **Foreign Key Cascades**: User deletion automatically removes playlists
2. **Unique Constraints**: Prevent duplicate episodes and position conflicts
3. **Type Safety**: Integer IDs prevent injection attacks
4. **Length Limits**: Title capped at 200 chars to prevent DoS

**Example Secure Code**:
```python
# GOOD: SQLAlchemy ORM (parameterized automatically)
playlist = await session.get(Playlist, playlist_id)

# GOOD: Foreign key constraint prevents invalid user_id
playlist = Playlist(user_id=999999, title="Test")  # Will fail if user doesn't exist

# GOOD: Unique constraint prevents duplicates
pe1 = PlaylistEpisode(playlist_id=1, episode_id=5, position=1)
pe2 = PlaylistEpisode(playlist_id=1, episode_id=5, position=2)  # Will fail due to uq_playlist_episode
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Feature Branch Already Created
```bash
# Verify you're on the correct branch
git branch --show-current
# Should show: claude/f050-playlist-documentation-011CUyt3RFfcF7AZdnoxkn1M
```

#### Step 2: Write Tests (RED Phase)
```bash
# Create test files
mkdir -p backend/tests/unit/models
touch backend/tests/unit/models/test_playlist.py
touch backend/tests/unit/models/test_playlist_episode.py

# Write all tests following the examples in Section 2 (RED Phase)
# Aim for 15+ tests total (8 for Playlist, 7 for PlaylistEpisode)

# Run tests - they should FAIL
pytest tests/unit/models/test_playlist.py tests/unit/models/test_playlist_episode.py -v
```

#### Step 3: Create Migration (GREEN Phase - Step 1)
```bash
# Generate migration
alembic revision -m "F050-Part1: Add playlist tables"

# Edit migration file with complete upgrade() and downgrade()
# Use code from Section 2 (GREEN Phase - Step 1)

# Run migration
alembic upgrade head

# Verify tables created
psql -d podforger -c "\dt playlists"
psql -d podforger -c "\dt playlist_episodes"
psql -d podforger -c "\d playlists"
psql -d podforger -c "\d playlist_episodes"

# Test rollback
alembic downgrade -1
alembic upgrade head
```

#### Step 4: Create Models (GREEN Phase - Step 2)
```bash
# Create model files
touch backend/app/models/playlist.py
touch backend/app/models/playlist_episode.py

# Write models using code from Section 2 (GREEN Phase - Step 2)

# Update User model to add playlists relationship

# Update models/__init__.py to export new models
echo "from app.models.playlist import Playlist" >> backend/app/models/__init__.py
echo "from app.models.playlist_episode import PlaylistEpisode" >> backend/app/models/__init__.py

# Run tests - they should PASS
pytest tests/unit/models/test_playlist.py tests/unit/models/test_playlist_episode.py -v
```

#### Step 5: Refactor (BLUE Phase)
```bash
# Add model methods, docstrings, type hints
# Use code from Section 2 (BLUE Phase)

# Run tests again - must STILL PASS
pytest tests/unit/models/test_playlist.py tests/unit/models/test_playlist_episode.py -v
```

#### Step 6: Verify Coverage
```bash
pytest tests/unit/models/test_playlist.py tests/unit/models/test_playlist_episode.py \
  --cov=app.models.playlist \
  --cov=app.models.playlist_episode \
  --cov-report=term-missing \
  --cov-report=html

# Must show ≥ 90% coverage
```

#### Step 7: Run Linting & Type Checking
```bash
# Run ruff
ruff check backend/app/models/playlist.py
ruff check backend/app/models/playlist_episode.py

# Run mypy
mypy backend/app/models/playlist.py
mypy backend/app/models/playlist_episode.py

# Fix any issues
```

#### Step 8: Run Security Scan
```bash
bandit -r backend/app/models/playlist.py backend/app/models/playlist_episode.py
# Must show no HIGH or CRITICAL issues
```

#### Step 9: Update Documentation
```bash
# Update docs/db_datamodel.md
# - Change table count from 42 to 44
# - Add playlists table documentation
# - Add playlist_episodes table documentation
# - Document indexes, constraints, foreign keys, triggers

# Verify changes
git diff docs/db_datamodel.md
```

#### Step 10: Commit Code
```bash
git add backend/app/models/playlist.py
git add backend/app/models/playlist_episode.py
git add backend/app/models/user.py
git add backend/tests/unit/models/test_playlist.py
git add backend/tests/unit/models/test_playlist_episode.py
git add alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py
git add docs/db_datamodel.md

git commit -m "Implement F050-Part1: Database Schema & Backend Models

- Add playlists table with user relationship
- Add playlist_episodes junction table with ordering
- Add foreign key cascades (user → playlist, playlist → episodes)
- Add unique constraints (no duplicate episodes, no duplicate positions)
- Add indexes for query performance
- Add auto-updating updated_at trigger
- Add SQLAlchemy models with relationships
- Update User model with playlists relationship
- Add 15+ unit tests with 90%+ coverage
- Update db_datamodel.md (42 → 44 tables)

Migration: 2025_11_10_1400_f050_part1_add_playlist_tables
Test Coverage: 90%+
TDD: RED-GREEN-REFACTOR cycle followed"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations (N/A for models, but tests may need async)
- **Error handling**: Foreign keys and constraints handle validation
- **Logging**: Not applicable for models (no business logic)
- **Naming**: snake_case for columns/tables, PascalCase for model classes
- **Docstrings**: Google-style docstrings for all model classes

**Example**:
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Playlist(Base):
    """
    User-created playlist for curated episode listening experiences.

    A playlist allows users to organize episodes from any podcast into
    custom collections. Playlists can be private or public, and maintain
    episode ordering via position numbers.

    Attributes:
        playlist_id: Primary key, auto-incremented
        user_id: Foreign key to users table (CASCADE delete)
        title: Playlist name (max 200 chars, required)
        description: Optional detailed description
        is_public: Visibility flag (False=private, True=public)
        created_at: Timestamp of playlist creation
        updated_at: Auto-updated timestamp on any change

    Relationships:
        user: Owner of the playlist
        playlist_episodes: Ordered collection of episodes in playlist

    Example:
        >>> playlist = Playlist(
        ...     user_id=1,
        ...     title="My Tech News",
        ...     description="Best episodes about technology",
        ...     is_public=True
        ... )
        >>> session.add(playlist)
        >>> await session.commit()
    """
    __tablename__ = "playlists"

    playlist_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    is_public = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="playlists")
    playlist_episodes = relationship(
        "PlaylistEpisode",
        back_populates="playlist",
        cascade="all, delete-orphan",
        order_by="PlaylistEpisode.position"
    )

    def get_episode_count(self) -> int:
        """Get the count of episodes in this playlist."""
        return len(self.playlist_episodes)

    def get_total_duration_minutes(self) -> int:
        """
        Calculate total duration of all episodes in minutes.

        Returns:
            Total duration in minutes
        """
        return sum(pe.episode.duration_minutes for pe in self.playlist_episodes)
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Skip database migration for schema changes
- Modify database without updating `docs/db_datamodel.md`
- Create models without foreign key constraints
- Forget to update table count in db_datamodel.md
- Skip migration testing (upgrade/downgrade)
- Use raw SQL instead of SQLAlchemy ORM
- Hardcode values that should be in models

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F050-Part1-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (2 tables, 2 models, 15+ tests)
- Files created/modified (list all files)
- Database changes made (playlists, playlist_episodes tables)
- Migration file created (with upgrade/downgrade tested)
- Test coverage achieved (must be ≥ 90%)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/models/playlist.py` - Playlist model
   - `backend/app/models/playlist_episode.py` - PlaylistEpisode model
   - `backend/app/models/user.py` - Updated with playlists relationship
   - `backend/tests/unit/models/test_playlist.py` - 8+ tests
   - `backend/tests/unit/models/test_playlist_episode.py` - 7+ tests
   - `alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py` - Migration

2. **Documentation Updates**:
   - Updated `docs/db_datamodel.md` (42 → 44 tables, new table docs)

3. **Implementation Report**:
   - File: `docs/reports/F050-Part1-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output showing ≥ 90%
   - Linting results: `ruff check` output (clean)
   - Type checking: `mypy` output (clean)
   - Security scan: `bandit` output (clean)
   - Migration test results: `alembic upgrade/downgrade` output (successful)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (15+ tests, 100% pass rate)
✅ **Test coverage ≥ 90%** for both models
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Database migration works** (upgrade and downgrade tested)
✅ **Documentation updated** (db_datamodel.md with correct table count)
✅ **No TODOs or placeholders** in code
✅ **All foreign keys have CASCADE deletes**
✅ **All unique constraints tested**
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

**Common Issues**:
- Migration fails: Check syntax, verify table names match, check foreign key references
- Tests fail: Verify test database has migrations applied, check fixture setup
- Relationship errors: Verify back_populates names match on both sides
- Cascade delete not working: Check ondelete="CASCADE" in ForeignKey definitions

---

## Summary

**Your Task**: Implement F050-Part1 (Database Schema & Backend Models) following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 90%+ test coverage
- ✅ Database migration + docs (table count update mandatory)
- ✅ Foreign key cascades
- ✅ Unique constraints
- ✅ Auto-updating trigger
- ✅ Model relationships
- ✅ Implementation report

**Deliverables**:
- 2 model files (playlist.py, playlist_episode.py)
- 1 updated model (user.py)
- 2 test files (15+ tests total)
- 1 migration file (with upgrade/downgrade)
- 1 documentation update (db_datamodel.md)
- 1 implementation report

**Success = All tests pass + 90%+ coverage + Migration works + Docs updated**

Good luck! 🚀

---

**Prompt End**
