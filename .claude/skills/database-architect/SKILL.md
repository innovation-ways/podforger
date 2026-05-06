---
name: database-design
description: Design data layer architectures including technology selection, schema modeling, and scalable database patterns. Use when asked to design databases, select database technology, model data schemas, or plan migrations (e.g., "design the database for X", "what database should we use?", "model the schema for Y", "plan data architecture").
---

# Database Architecture

Design scalable, maintainable data layer architectures with appropriate technology selection and schema modeling.

## Technology Selection

### Decision Matrix

| Criteria | PostgreSQL | MongoDB | Redis | TimescaleDB |
|----------|------------|---------|-------|-------------|
| **ACID transactions** | ✅ Full | ⚠️ Limited | ❌ No | ✅ Full |
| **Complex queries** | ✅ Excellent | ⚠️ Limited | ❌ Poor | ✅ Good |
| **Schema flexibility** | ⚠️ Rigid | ✅ Flexible | ✅ Schemaless | ⚠️ Rigid |
| **Write performance** | ⚠️ Good | ✅ Excellent | ✅ Excellent | ⚠️ Good |
| **Read performance** | ✅ Excellent | ✅ Good | ✅ Excellent | ✅ Good |
| **Time series** | ⚠️ Adequate | ⚠️ Poor | ⚠️ Limited | ✅ Excellent |
| **Full-text search** | ✅ Good | ✅ Good | ❌ No | ⚠️ Limited |

### Selection Guidelines

| Use Case | Recommended | Rationale |
|----------|-------------|-----------|
| General CRUD app | PostgreSQL | ACID, JSON support, mature |
| Document storage | MongoDB | Flexible schema, nested docs |
| Caching/sessions | Redis | In-memory, sub-ms latency |
| Time series/IoT | TimescaleDB | Compression, continuous aggregates |
| Search | Elasticsearch | Full-text, faceted search |
| Graph relations | Neo4j | Native graph traversal |

## Schema Design Principles

### Normalization Levels

```
1NF: Atomic values, no repeating groups
2NF: 1NF + no partial dependencies
3NF: 2NF + no transitive dependencies

Recommendation: Start at 3NF, denormalize for performance
```

### PostgreSQL Schema Example

```sql
-- Users table (normalized)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ
);

-- Podcasts table (owned by user)
CREATE TABLE podcasts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT podcasts_user_title_unique UNIQUE (user_id, title)
);

-- Episodes (owned by podcast)
CREATE TABLE episodes (
    id SERIAL PRIMARY KEY,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'draft',
    published_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_episodes_podcast_id ON episodes(podcast_id);
CREATE INDEX idx_episodes_status ON episodes(status);
CREATE INDEX idx_episodes_published_at ON episodes(published_at DESC);
```

### Relationship Patterns

```
One-to-One:   User → Profile (separate table for rarely accessed data)
One-to-Many:  Podcast → Episodes (foreign key on many side)
Many-to-Many: Users → Podcasts (junction table: subscriptions)

-- Junction table example
CREATE TABLE subscriptions (
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    podcast_id INTEGER REFERENCES podcasts(id) ON DELETE CASCADE,
    subscribed_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, podcast_id)
);
```

## Index Strategy

### Index Types

| Type | Use Case | Example |
|------|----------|---------|
| B-tree | Equality, range | `WHERE id = 1` |
| Hash | Equality only | `WHERE status = 'active'` |
| GIN | Arrays, JSONB | `WHERE tags @> '{news}'` |
| GiST | Geometric, text | Full-text search |

### Index Guidelines

```sql
-- DO: Index foreign keys
CREATE INDEX idx_episodes_podcast_id ON episodes(podcast_id);

-- DO: Index frequently filtered columns
CREATE INDEX idx_episodes_status ON episodes(status);

-- DO: Composite index for multi-column queries
CREATE INDEX idx_episodes_podcast_status ON episodes(podcast_id, status);

-- DON'T: Index low-cardinality columns alone
-- BAD: CREATE INDEX idx_users_is_active ON users(is_active);

-- DO: Partial indexes for specific queries
CREATE INDEX idx_episodes_pending ON episodes(created_at)
WHERE status = 'pending';
```

## Migration Strategy

### Alembic Migration Pattern

```python
"""Add episodes table

Revision ID: abc123
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table(
        'episodes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.id'],
                                ondelete='CASCADE'),
    )
    op.create_index('idx_episodes_podcast_id', 'episodes', ['podcast_id'])

def downgrade():
    op.drop_index('idx_episodes_podcast_id')
    op.drop_table('episodes')
```

### Safe Migration Practices

1. **Always include downgrade**: Every migration reversible
2. **Small, focused changes**: One table or index per migration
3. **Test rollback**: Run downgrade before merging
4. **Non-blocking operations**: Use CONCURRENTLY for indexes
5. **Data migrations separate**: Schema then data

## Output Format

```markdown
## Database Design: [Feature Name]

### Technology Selection
**Chosen**: PostgreSQL
**Rationale**: ACID compliance, complex queries, JSONB support

### Schema
```sql
-- Table definitions with constraints and indexes
```

### Relationships
- User (1) → (*) Podcast: Ownership
- Podcast (1) → (*) Episode: Contains

### Migration Plan
1. Create base tables
2. Add indexes
3. Migrate existing data (if any)
4. Add constraints

### Index Strategy
| Index | Columns | Reason |
|-------|---------|--------|
```

## Anti-Patterns

- **Don't skip migrations**: Manual schema changes are dangerous
- **Don't over-index**: Indexes slow writes
- **Don't store computed values**: Unless for performance
- **Don't use soft deletes by default**: Complicates queries
