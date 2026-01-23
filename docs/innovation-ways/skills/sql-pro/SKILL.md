---
name: sql-optimization
description: Master SQL with query optimization, OLTP/OLAP patterns, and advanced performance tuning. Use when asked to optimize queries, fix slow database operations, analyze execution plans, or write complex SQL (e.g., "optimize this query", "why is this query slow?", "write SQL for X", "improve database performance").
---

# SQL Optimization

Optimize SQL queries for performance with proper indexing, query rewriting, and execution plan analysis.

## Query Analysis Process

### 1. Get Execution Plan
```sql
-- PostgreSQL
EXPLAIN ANALYZE
SELECT * FROM episodes
WHERE podcast_id = 1 AND status = 'published'
ORDER BY published_at DESC
LIMIT 20;
```

### 2. Identify Bottlenecks

| Issue | Indicator | Solution |
|-------|-----------|----------|
| Seq Scan | `Seq Scan on table` | Add index |
| Nested Loop | High row count in loop | Consider JOIN order |
| Sort | `Sort Method: external` | Add index or increase work_mem |
| Hash Join | Large `Memory Usage` | Increase work_mem |

### 3. Optimize

```sql
-- Before (Seq Scan)
SELECT * FROM episodes WHERE status = 'published';

-- After (Index Scan)
CREATE INDEX idx_episodes_status ON episodes(status);
SELECT * FROM episodes WHERE status = 'published';
```

## Common Optimization Patterns

### N+1 Query Problem

```sql
-- BAD: N+1 queries
SELECT * FROM podcasts WHERE user_id = 1;
-- Then for each podcast:
SELECT * FROM episodes WHERE podcast_id = ?;

-- GOOD: Single query with JOIN
SELECT p.*, e.*
FROM podcasts p
LEFT JOIN episodes e ON e.podcast_id = p.id
WHERE p.user_id = 1;

-- OR using subquery for aggregates
SELECT p.*,
       (SELECT COUNT(*) FROM episodes e WHERE e.podcast_id = p.id) as episode_count
FROM podcasts p
WHERE p.user_id = 1;
```

### Pagination Optimization

```sql
-- BAD: OFFSET for large pages (scans all rows)
SELECT * FROM episodes ORDER BY id LIMIT 20 OFFSET 10000;

-- GOOD: Keyset pagination (uses index)
SELECT * FROM episodes
WHERE id > 10000
ORDER BY id
LIMIT 20;

-- For complex ordering
SELECT * FROM episodes
WHERE (published_at, id) < ('2024-01-01', 5000)
ORDER BY published_at DESC, id DESC
LIMIT 20;
```

### Index-Only Scans

```sql
-- Covering index for common query
CREATE INDEX idx_episodes_covering
ON episodes(podcast_id, status)
INCLUDE (title, published_at);

-- Query can be satisfied from index alone
SELECT title, published_at
FROM episodes
WHERE podcast_id = 1 AND status = 'published';
```

## Index Design

### Composite Index Order

```sql
-- Index columns in order of selectivity and query pattern
-- WHERE equality columns first, then range/sort columns

-- Query: WHERE user_id = 1 AND status = 'active' ORDER BY created_at DESC
CREATE INDEX idx_items_user_status_created
ON items(user_id, status, created_at DESC);

-- Column order matters!
-- (user_id, status, created_at) works for:
--   WHERE user_id = 1
--   WHERE user_id = 1 AND status = 'x'
--   WHERE user_id = 1 AND status = 'x' ORDER BY created_at
-- Does NOT work efficiently for:
--   WHERE status = 'x' (can't use leftmost prefix)
```

### Partial Indexes

```sql
-- Index only rows that match condition
CREATE INDEX idx_episodes_pending
ON episodes(created_at)
WHERE status = 'pending';

-- Much smaller index, faster lookups
SELECT * FROM episodes
WHERE status = 'pending'
ORDER BY created_at;
```

## Advanced Patterns

### Window Functions

```sql
-- Rank episodes within each podcast
SELECT
    podcast_id,
    title,
    published_at,
    ROW_NUMBER() OVER (
        PARTITION BY podcast_id
        ORDER BY published_at DESC
    ) as episode_rank
FROM episodes
WHERE status = 'published';

-- Running total
SELECT
    date,
    amount,
    SUM(amount) OVER (ORDER BY date) as running_total
FROM transactions;
```

### CTEs for Readability

```sql
-- Complex query broken into steps
WITH active_podcasts AS (
    SELECT id, title, user_id
    FROM podcasts
    WHERE status = 'active'
),
episode_counts AS (
    SELECT podcast_id, COUNT(*) as episode_count
    FROM episodes
    WHERE status = 'published'
    GROUP BY podcast_id
)
SELECT
    p.title,
    COALESCE(ec.episode_count, 0) as episodes
FROM active_podcasts p
LEFT JOIN episode_counts ec ON ec.podcast_id = p.id
ORDER BY ec.episode_count DESC NULLS LAST;
```

### Recursive CTE

```sql
-- Hierarchical data (categories with parent_id)
WITH RECURSIVE category_tree AS (
    -- Base case
    SELECT id, name, parent_id, 1 as level
    FROM categories
    WHERE parent_id IS NULL

    UNION ALL

    -- Recursive case
    SELECT c.id, c.name, c.parent_id, ct.level + 1
    FROM categories c
    JOIN category_tree ct ON c.parent_id = ct.id
)
SELECT * FROM category_tree ORDER BY level, name;
```

## Performance Checklist

### Before Query
- [ ] Index exists for WHERE columns
- [ ] Index exists for JOIN columns
- [ ] Index exists for ORDER BY columns
- [ ] Statistics are up to date (`ANALYZE`)

### Query Patterns
- [ ] SELECT only needed columns (not `SELECT *`)
- [ ] LIMIT results when possible
- [ ] Use EXISTS instead of COUNT for existence
- [ ] Avoid functions on indexed columns in WHERE

### After Query
- [ ] EXPLAIN ANALYZE shows expected plan
- [ ] No sequential scans on large tables
- [ ] Execution time acceptable
- [ ] Resource usage reasonable

## Output Requirements

1. **Show EXPLAIN ANALYZE**: Before and after
2. **Identify specific issue**: Seq Scan, Sort, etc.
3. **Provide solution**: Index or query rewrite
4. **Measure improvement**: Timing comparison

## Anti-Patterns

- **Don't `SELECT *`**: Specify columns needed
- **Don't use `OR` in WHERE**: Use UNION instead
- **Don't apply functions to indexed columns**: `WHERE LOWER(email)` won't use index
- **Don't ignore NULL handling**: Use COALESCE appropriately
