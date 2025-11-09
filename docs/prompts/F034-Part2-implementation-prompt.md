# Implementation Prompt: F034-Part2 - Backend API Endpoints & Middleware

**Feature ID**: F034-Part2
**Design Document**: `docs/design/F034-Part2-API-Endpoints-Middleware.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing F034-Part2: Backend API Endpoints & Middleware.

**Feature**: Expose SearchService (from Part 1) via REST API endpoints with rate limiting, caching, and result highlighting.

**Design Document**: `docs/design/F034-Part2-API-Endpoints-Middleware.md`

---

## Prerequisites

**BEFORE STARTING**:
- [ ] Verify F034-Part1 is complete (SearchService exists and works)
- [ ] Run: `pytest tests/unit/services/test_search_service.py -v` (must pass)
- [ ] Verify SearchService can be imported: `from app.services.search_service import SearchService`

---

## Instructions

### 1. Read and Understand

**Required Reading**:
- [ ] Design document: `docs/design/F034-Part2-API-Endpoints-Middleware.md`
- [ ] Part 1 design: `docs/design/F034-Part1-Database-Search-Service.md`
- [ ] `CLAUDE.md`, `docs/AI_DEVELOPMENT_GUIDELINE.md`
- [ ] `docs/api-design.md` (will be updated)

---

### 2. TDD Workflow

Follow strict **RED-GREEN-REFACTOR**:

**Step 1: RED (Write Tests)**
```python
@pytest.mark.asyncio
async def test_search_endpoint_returns_200_with_results(client, test_db):
    """Test /api/v1/search returns results"""
    podcast = await create_test_podcast(title="Test Podcast")

    response = await client.get("/api/v1/search?q=Test")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    assert len(data["results"]) > 0
```

**Step 2: GREEN (Implementation)**
```python
@router.get("/api/v1/search")
async def search(
    q: str = Query(...),
    type: SearchType = Query(default=SearchType.ALL),
    limit: int = Query(default=20),
    offset: int = Query(default=0),
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    search_service = SearchService(db)
    results = await search_service.search_all(q, user, limit, offset)

    return {
        "query": q,
        "total": len(results),
        "results": results
    }
```

**Step 3: REFACTOR (Add features)**
- Add caching, rate limiting, highlighting, search history logging

---

### 3. Critical Requirements

#### 3.1 Database Migration ⚠️

**REQUIRED**:
- [ ] Create migration: `2025_11_09_HHMM_f034_part2_add_search_history.py`
- [ ] Add `search_history` table (see Design Doc Section 2.1)
- [ ] Test: `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`
- [ ] Update `docs/db_datamodel.md` with search_history table

---

#### 3.2 API Endpoints ⚠️

**REQUIRED (3 endpoints)**:
1. `GET /api/v1/search` - Main search
   - Query params: q, type, podcast_id, limit, offset, sort
   - Returns: paginated results with highlighting
   - Rate limit: 60/min unauth, 300/min auth
   - Cache: 5 minutes

2. `GET /api/v1/search/suggestions` - Autocomplete
   - Query params: q, limit
   - Returns: popular query suggestions
   - Cache: 10 minutes

3. `GET /api/v1/search/history` - User history
   - Requires authentication
   - Returns: user's search history
   - Pagination: limit, offset

**VERIFICATION**:
```bash
# Test endpoints exist
curl "http://localhost:8000/api/v1/search?q=test"
curl "http://localhost:8000/api/v1/search/suggestions?q=te"
curl -H "Authorization: Bearer <token>" "http://localhost:8000/api/v1/search/history"
```

---

#### 3.3 Result Highlighting ⚠️

**REQUIRED**:
- [ ] Implement `SearchHighlightingService`
- [ ] Wrap matching keywords in `<mark>` tags
- [ ] Escape HTML to prevent XSS
- [ ] Test highlighting with special characters

**Example**:
```python
# Input: title="AI Technology", query="AI"
# Output: highlightedTitle="<mark>AI</mark> Technology"
```

---

#### 3.4 Caching ⚠️

**REQUIRED**:
- [ ] Use Redis for caching
- [ ] Cache key: `search:{type}:{query}:{filters}`
- [ ] TTL: 5 minutes (search), 10 minutes (suggestions)
- [ ] Return `"cached": true/false` in response

---

#### 3.5 Search History Logging ⚠️

**REQUIRED**:
- [ ] Log all searches to `search_history` table
- [ ] Include: user_id, query, result_count, search_type, filters
- [ ] Non-blocking (async task, don't delay API response)

---

#### 3.6 Test Coverage ⚠️

**REQUIRED (35+ tests total)**:
- [ ] 25+ unit tests (`tests/unit/api/test_search_api.py`)
  - 10 tests for /api/v1/search
  - 8 tests for /api/v1/search/suggestions
  - 7 tests for /api/v1/search/history
- [ ] 10+ integration tests (`tests/integration/test_search_api_integration.py`)
- [ ] Coverage ≥ 85%

---

### 4. Implementation Workflow

```bash
# Step 1: Create branch
git checkout -b feature/F034-part2-api-endpoints-middleware

# Step 2: Create migration
alembic revision -m "F034-Part2: Add search history table"
# Edit migration file with SQL from Design Doc Section 2.1

# Step 3: Test migration
alembic upgrade head
psql -d podforger -c "\d search_history"
alembic downgrade -1
alembic upgrade head

# Step 4: Write tests (RED)
touch backend/tests/unit/api/test_search_api.py
# Write 25+ test cases

# Step 5: Implement endpoints (GREEN)
touch backend/app/api/v1/search.py
touch backend/app/services/search_highlighting_service.py
touch backend/app/models/search_history.py

# Step 6: Run tests
pytest tests/unit/api/test_search_api.py -v
pytest tests/integration/test_search_api_integration.py -v

# Step 7: Verify coverage
pytest --cov=app.api.v1.search --cov=app.services.search_highlighting_service --cov-report=term-missing

# Step 8: Update documentation
# Update docs/api-design.md with 3 new endpoints

# Step 9: Commit
git add .
git commit -m "Implement F034-Part2: Backend API Endpoints & Middleware

- Add search_history table for tracking queries
- Implement 3 API endpoints: /search, /suggestions, /history
- Add SearchHighlightingService for result highlighting
- Add Redis caching (5min for search, 10min for suggestions)
- Add search history logging (async, non-blocking)
- Add 35+ tests with 85%+ coverage
- Update docs/api-design.md with endpoint documentation

Tests: 35+ tests, 100% pass, 87% coverage
Migration: Tested (upgrade + downgrade)
"
```

---

### 5. Files to Create

**Backend**:
- `backend/app/api/v1/search.py` - API router with 3 endpoints
- `backend/app/services/search_highlighting_service.py` - Result highlighting
- `backend/app/models/search_history.py` - SearchHistory model
- `backend/app/schemas/search.py` - Update with request/response schemas
- `backend/alembic/versions/*_f034_part2_add_search_history.py` - Migration

**Tests**:
- `backend/tests/unit/api/test_search_api.py` - 25+ unit tests
- `backend/tests/integration/test_search_api_integration.py` - 10+ integration tests

**Documentation**:
- Update `docs/api-design.md` with 3 endpoints
- Update `docs/db_datamodel.md` with search_history table
- Create `docs/reports/F034-Part2-implementation-report.md`

---

### 6. Security Checklist

- [ ] Query parameter validation (q, type, limit, offset)
- [ ] Sanitize query to prevent XSS (remove HTML tags)
- [ ] Escape highlight output (prevent XSS in <mark> tags)
- [ ] Rate limiting applied (60/min unauth, 300/min auth)
- [ ] Authentication required for /search/history
- [ ] Privacy filtering (public/private podcasts)
- [ ] No SQL injection (uses SearchService from Part 1)

---

### 7. Success Criteria

✅ All 35+ tests pass (100% pass rate)
✅ Test coverage ≥ 85%
✅ Migration works (upgrade + downgrade)
✅ All 3 endpoints work:
  - GET /api/v1/search
  - GET /api/v1/search/suggestions
  - GET /api/v1/search/history
✅ Caching works (verify with "cached": true in response)
✅ Rate limiting works (429 after limit exceeded)
✅ Search history logged
✅ Result highlighting works
✅ docs/api-design.md updated
✅ docs/db_datamodel.md updated
✅ No linting/security errors

---

**Prompt End**
