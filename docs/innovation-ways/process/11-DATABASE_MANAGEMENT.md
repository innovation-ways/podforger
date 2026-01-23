# Database Management

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' standards for database management, including schema migrations with Alembic, data seeding strategies, and documentation requirements. Proper database management is critical for reliable deployments and team coordination.

## Why This Matters

Poor database management causes:
- **Deployment failures** from missing or broken migrations
- **Data inconsistency** across environments
- **Developer confusion** from undocumented schema changes
- **Rollback nightmares** when changes can't be reversed

---

## Schema Migrations with Alembic

### Why Alembic

Alembic is a database migration tool for SQLAlchemy that provides:
- **Version control** for database schema
- **Rollback support** via downgrade functions
- **Auto-generation** from model changes
- **Environment independence** (dev, staging, prod)

### Project Structure

```
backend/
├── alembic/
│   ├── versions/                    # Migration files
│   │   ├── 2025_01_01_0001_initial_schema.py
│   │   ├── 2025_01_15_0002_add_users_table.py
│   │   └── 2025_01_20_0003_add_email_verification.py
│   ├── env.py                       # Migration environment config
│   └── script.py.mako               # Template for new migrations
├── alembic.ini                      # Alembic configuration
└── app/
    └── models/                      # SQLAlchemy models
```

### Migration File Naming Convention

```
YYYY_MM_DD_HHMM_description.py
```

**Examples**:
```
2025_01_20_1400_add_podcast_episodes_table.py
2025_01_21_0930_add_user_email_verified_column.py
2025_01_22_1615_create_subscription_plans_table.py
```

### Creating Migrations

#### Manual Migration

For complex changes requiring precise control:

```bash
alembic revision -m "add user preferences table"
```

Then edit the generated file:

```python
"""add user preferences table

Revision ID: abc123def456
Revises: previous_revision_id
Create Date: 2025-01-20 14:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'abc123def456'
down_revision = 'previous_revision_id'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'user_preferences',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('theme', sa.String(50), nullable=False, server_default='light'),
        sa.Column('notifications_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_user_preferences_user_id', 'user_preferences', ['user_id'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_user_preferences_user_id', table_name='user_preferences')
    op.drop_table('user_preferences')
```

#### Auto-Generated Migration

For simple model changes:

```bash
alembic revision --autogenerate -m "add email column to users"
```

**Important**: Always review auto-generated migrations. They may:
- Miss index changes
- Generate incorrect foreign key handling
- Not capture data migrations

### Migration Best Practices

#### 1. Always Include Downgrade

Every `upgrade()` must have a corresponding `downgrade()`:

```python
def upgrade() -> None:
    op.add_column('users', sa.Column('phone', sa.String(20)))

def downgrade() -> None:
    op.drop_column('users', 'phone')
```

#### 2. Test Both Directions

```bash
# Apply migration
alembic upgrade head

# Verify it worked
# ... check database ...

# Rollback
alembic downgrade -1

# Verify rollback worked
# ... check database ...

# Re-apply
alembic upgrade head
```

#### 3. Make Migrations Atomic

Each migration should be self-contained and complete one logical change:

**Good**: One migration per feature/table
```
2025_01_20_add_subscriptions_table.py
2025_01_21_add_subscription_history_table.py
```

**Bad**: Multiple unrelated changes in one migration
```
2025_01_20_add_subscriptions_and_fix_users_and_update_podcasts.py
```

#### 4. Handle Data Migrations Carefully

When migrating data, use batch operations:

```python
from alembic import op
from sqlalchemy import text

def upgrade() -> None:
    # Add new column
    op.add_column('users', sa.Column('full_name', sa.String(255)))

    # Migrate data in batches
    connection = op.get_bind()
    connection.execute(text("""
        UPDATE users
        SET full_name = first_name || ' ' || last_name
        WHERE full_name IS NULL
    """))

    # Make column non-nullable after data migration
    op.alter_column('users', 'full_name', nullable=False)
```

#### 5. Use Server Defaults for New Non-Nullable Columns

```python
# GOOD: Server default allows adding non-nullable column
op.add_column('users',
    sa.Column('status', sa.String(20), nullable=False, server_default='active')
)

# BAD: Will fail if table has existing rows
op.add_column('users',
    sa.Column('status', sa.String(20), nullable=False)  # No default!
)
```

### Common Commands

```bash
# Check current migration version
alembic current

# Show migration history
alembic history

# Apply all pending migrations
alembic upgrade head

# Apply specific migration
alembic upgrade abc123def456

# Rollback one migration
alembic downgrade -1

# Rollback to specific version
alembic downgrade abc123def456

# Rollback all migrations
alembic downgrade base

# Show pending migrations
alembic upgrade head --sql  # Dry run, shows SQL
```

---

## Database Seeding

### Seeding Strategy

Different environments require different data:

| Environment | Seed Type | Purpose |
|-------------|-----------|---------|
| Development | Full seed | Comprehensive data for UI testing |
| Testing | Minimal seed | Predictable, isolated test data |
| Staging | Production-like | Realistic data for QA |
| Production | Config only | Reference data, no test data |

### Seed File Organization

```
database/
└── seed/
    ├── 001_llm_configurations.sql      # Core config (all environments)
    ├── 002_content_areas.sql           # Reference data (all environments)
    ├── 003_casters_reference.sql       # Reference data (all environments)
    ├── 010_development_users.sql       # Dev/test only
    ├── 011_development_podcasts.sql    # Dev/test only
    └── README.md                       # Seeding documentation
```

### Idempotent Seeds

**Critical**: Seeds must be safe to run multiple times.

#### Using INSERT ... ON CONFLICT (PostgreSQL)

```sql
-- GOOD: Idempotent - can run multiple times
INSERT INTO content_areas (id, name, description, created_at)
VALUES
    (1, 'Technology', 'Tech news and updates', NOW()),
    (2, 'Science', 'Scientific discoveries', NOW()),
    (3, 'Business', 'Business and finance', NOW())
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description;
```

#### Using INSERT ... WHERE NOT EXISTS

```sql
-- GOOD: Only inserts if not exists
INSERT INTO llm_configurations (name, provider, model, temperature)
SELECT 'default', 'openai', 'gpt-4', 0.7
WHERE NOT EXISTS (
    SELECT 1 FROM llm_configurations WHERE name = 'default'
);
```

#### What NOT to Do

```sql
-- BAD: Will fail on second run with duplicate key error
INSERT INTO content_areas (id, name) VALUES (1, 'Technology');

-- BAD: Will create duplicates
INSERT INTO content_areas (name) VALUES ('Technology');
```

### Seed File Template

```sql
-- =============================================================================
-- Seed: [Description]
-- File: XXX_description.sql
-- Environment: [all | development | testing | staging]
-- Dependencies: [list any seed files that must run first]
-- =============================================================================

-- Description of what this seed does and why

BEGIN;

-- Configuration data
INSERT INTO table_name (column1, column2, created_at)
VALUES
    ('value1', 'value2', NOW()),
    ('value3', 'value4', NOW())
ON CONFLICT (column1) DO UPDATE SET
    column2 = EXCLUDED.column2;

COMMIT;

-- =============================================================================
-- Rollback Instructions (manual, for reference)
-- =============================================================================
-- DELETE FROM table_name WHERE column1 IN ('value1', 'value3');
```

### Running Seeds

```bash
# Run all seeds in order
for f in database/seed/*.sql; do
    psql -U podforger -d podforger -f "$f"
done

# Run specific seed
psql -U podforger -d podforger -f database/seed/001_llm_configurations.sql

# Run seeds in Docker
docker compose exec postgres psql -U podforger -d podforger -f /seed/001_llm_configurations.sql
```

### Python-Based Seeding

For complex seeding logic, use Python:

```python
# backend/app/seeds/development_seed.py
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User, Podcast

async def seed_development_data(session: AsyncSession) -> None:
    """Seed development environment with test data."""

    # Check if already seeded
    existing = await session.execute(
        select(User).where(User.email == "dev@example.com")
    )
    if existing.scalar_one_or_none():
        print("Development data already seeded, skipping...")
        return

    # Create test user
    user = User(
        email="dev@example.com",
        name="Development User",
        is_active=True
    )
    session.add(user)
    await session.flush()

    # Create test podcast
    podcast = Podcast(
        name="Test Podcast",
        user_id=user.id,
        description="A podcast for testing"
    )
    session.add(podcast)

    await session.commit()
    print("Development data seeded successfully")
```

---

## Schema Documentation

### The db_datamodel.md File

Every project must maintain a `docs/db_datamodel.md` file that serves as the **single source of truth** for database schema.

### Documentation Requirements

**Update db_datamodel.md BEFORE implementing migrations.**

The documentation must include:

1. **Table count** in header
2. **Every table** with:
   - All columns (name, type, nullable, default)
   - Primary keys
   - Foreign keys
   - Indexes
   - Constraints
3. **Relationships** between tables
4. **ERD diagram** (optional but recommended)

### Template

```markdown
# Database Schema Documentation

**Database**: PostgreSQL 15+
**Tables**: 25
**Last Updated**: 2025-01-20

---

## Table: users

User accounts for the application.

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| id | SERIAL | NO | auto | Primary key |
| email | VARCHAR(255) | NO | - | Unique email address |
| name | VARCHAR(100) | NO | - | Display name |
| password_hash | VARCHAR(255) | YES | NULL | Hashed password |
| is_active | BOOLEAN | NO | true | Account active status |
| created_at | TIMESTAMP | NO | NOW() | Creation timestamp |
| updated_at | TIMESTAMP | NO | NOW() | Last update timestamp |

**Primary Key**: id
**Indexes**:
- `ix_users_email` (UNIQUE) on `email`

**Referenced By**:
- `podcasts.user_id` → `users.id`
- `user_preferences.user_id` → `users.id`

---

## Table: podcasts

Podcast definitions owned by users.

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| id | SERIAL | NO | auto | Primary key |
| user_id | INTEGER | NO | - | Owner (FK → users) |
| name | VARCHAR(255) | NO | - | Podcast name |
| description | TEXT | YES | NULL | Podcast description |
| is_public | BOOLEAN | NO | false | Public visibility |
| created_at | TIMESTAMP | NO | NOW() | Creation timestamp |

**Primary Key**: id
**Foreign Keys**:
- `user_id` → `users.id` (ON DELETE CASCADE)

**Indexes**:
- `ix_podcasts_user_id` on `user_id`
- `ix_podcasts_is_public` on `is_public`

---

## Relationships Diagram

```
users (1) ←──── (N) podcasts
  │
  └── (1) ←──── (1) user_preferences
```
```

### Documentation Sync Verification

Before any migration is merged:

1. **Verify** `db_datamodel.md` is updated
2. **Compare** migration SQL with documentation
3. **Check** all new columns, indexes, and constraints are documented

**Automation**: Use a pre-commit hook or CI check to validate sync.

---

## Environment Management

### Development Database

```bash
# Start PostgreSQL container
docker compose up -d postgres

# Apply all migrations
alembic upgrade head

# Seed development data
psql -U podforger -d podforger -f database/seed/001_llm_configurations.sql
# ... run other seeds ...
```

### Testing Database

```python
# conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

@pytest.fixture
async def db_session():
    """Create isolated test database session."""
    engine = create_async_engine("postgresql+asyncpg://test:test@localhost/test_db")

    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        yield session
        await session.rollback()

    async with engine.begin() as conn:
        # Drop all tables after test
        await conn.run_sync(Base.metadata.drop_all)
```

### Production Database

**Rules for Production**:
1. **Never** run development seeds
2. **Always** backup before migrations
3. **Test** migrations on staging first
4. **Monitor** migration execution time
5. **Have** rollback plan ready

```bash
# Production migration workflow
pg_dump -U podforger production_db > backup_$(date +%Y%m%d).sql
alembic upgrade head
# Verify application works
# If issues: alembic downgrade -1 && psql < backup.sql
```

---

## Common Patterns

### Soft Deletes

Instead of deleting rows, mark them as deleted:

```python
# Model
class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    deleted_at = Column(DateTime, nullable=True)

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

# Migration
def upgrade() -> None:
    op.add_column('users', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.create_index('ix_users_deleted_at', 'users', ['deleted_at'])
```

### Audit Columns

Standard columns for all tables:

```python
created_at = Column(DateTime, nullable=False, server_default=func.now())
updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
created_by = Column(Integer, ForeignKey('users.id'), nullable=True)
updated_by = Column(Integer, ForeignKey('users.id'), nullable=True)
```

### UUID Primary Keys

For distributed systems or external exposure:

```python
from uuid import uuid4

id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
```

---

## Troubleshooting

### Migration Conflicts

When two developers create migrations simultaneously:

```bash
# Check for multiple heads
alembic heads

# If multiple heads, merge them
alembic merge -m "merge heads" head1 head2
```

### Failed Migration

If a migration fails partway through:

```bash
# Check current state
alembic current

# Manual fix required - check database state
psql -U podforger -d podforger -c "\d table_name"

# Either complete manually or rollback manually
# Then stamp the version
alembic stamp <correct_version>
```

### Schema Drift

If database schema doesn't match migrations:

```bash
# Generate migration from current models
alembic revision --autogenerate -m "fix schema drift"

# Review carefully - may include unintended changes
# Apply only after verification
```

---

## References

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Database Testing with Fixtures and Seeding](https://neon.com/blog/database-testing-with-fixtures-and-seeding)
- [How to Maintain Seed Files](https://neon.com/blog/how-to-maintain-seed-data)
- [PostgreSQL Best Practices](https://wiki.postgresql.org/wiki/Don%27t_Do_This)

---

**Document End**
