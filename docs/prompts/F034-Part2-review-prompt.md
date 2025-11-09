# Code Review Prompt: F034-Part2 - Backend API Endpoints & Middleware

**Feature ID**: F034-Part2
**Design Document**: `docs/design/F034-Part2-API-Endpoints-Middleware.md`
**Implementation Report**: `docs/reports/F034-Part2-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

Review F034-Part2: Backend API Endpoints & Middleware implementation.

**Required Reading**:
- [ ] Design document: `docs/design/F034-Part2-API-Endpoints-Middleware.md`
- [ ] Implementation report: `docs/reports/F034-Part2-implementation-report.md`
- [ ] Review prompt: `docs/prompts/F034-Part2-review-prompt.md`

---

## Review Stages

### Stage 1: Database Changes ⚠️ CRITICAL

**Verify Migration**:
```bash
# Check migration exists
ls -la backend/alembic/versions/ | grep f034_part2

# Test migration
alembic upgrade head
psql -d podforger -c "\d search_history"

# Verify columns
psql -d podforger -c "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='search_history';"

# Test rollback
alembic downgrade -1
alembic upgrade head
```

**Checklist**:
- [ ] Migration file exists
- [ ] search_history table created with all required columns
- [ ] Indexes created (user_id, query, search_type, created_at)
- [ ] Foreign key to users table
- [ ] CHECK constraint for search_type
- [ ] Migration rollback works
- [ ] docs/db_datamodel.md updated

**CRITICAL Issues**:
- ❌ Migration missing or fails
- ❌ Table not created
- ❌ docs/db_datamodel.md not updated

---

### Stage 2: API Endpoints ⚠️ CRITICAL

**Verify Endpoints Exist**:
```bash
# Check router file
cat backend/app/api/v1/search.py | grep "@router"

# Test endpoints
curl "http://localhost:8000/api/v1/search?q=test"
curl "http://localhost:8000/api/v1/search/suggestions?q=te"
curl -H "Authorization: Bearer <token>" "http://localhost:8000/api/v1/search/history"
```

**Checklist**:
- [ ] GET /api/v1/search implemented
- [ ] GET /api/v1/search/suggestions implemented
- [ ] GET /api/v1/search/history implemented
- [ ] Query parameter validation works
- [ ] Response schemas match design doc
- [ ] docs/api-design.md updated with all 3 endpoints

**CRITICAL Issues**:
- ❌ Endpoint missing
- ❌ Endpoint returns wrong status code
- ❌ docs/api-design.md not updated

---

### Stage 3: TDD Compliance ⚠️ CRITICAL

**Run Tests**:
```bash
# Unit tests
pytest tests/unit/api/test_search_api.py -v

# Integration tests
pytest tests/integration/test_search_api_integration.py -v

# Coverage
pytest --cov=app.api.v1.search --cov=app.services.search_highlighting_service --cov-report=term-missing
```

**Checklist**:
- [ ] All tests pass (100%)
- [ ] At least 25 unit tests
- [ ] At least 10 integration tests
- [ ] Coverage ≥ 85%
- [ ] Tests cover all 3 endpoints
- [ ] Tests cover error cases

**CRITICAL Issues**:
- ❌ Tests failing
- ❌ Coverage < 85%
- ❌ Endpoints not tested

---

### Stage 4: Feature Verification ⚠️ HIGH

**Test Caching**:
```bash
# First request (cache miss)
curl "http://localhost:8000/api/v1/search?q=test" | jq '.cached'
# Should return false

# Second request (cache hit)
curl "http://localhost:8000/api/v1/search?q=test" | jq '.cached'
# Should return true
```

**Test Highlighting**:
```bash
curl "http://localhost:8000/api/v1/search?q=technology" | jq '.results[0].highlightedTitle'
# Should contain <mark>technology</mark>
```

**Test Search History**:
```bash
# Perform search
curl "http://localhost:8000/api/v1/search?q=test"

# Check history logged
psql -d podforger -c "SELECT * FROM search_history ORDER BY created_at DESC LIMIT 1;"
```

**Test Rate Limiting**:
```bash
# Make 61 requests rapidly
for i in {1..61}; do curl "http://localhost:8000/api/v1/search?q=test"; done

# Last request should return 429
```

**Checklist**:
- [ ] Caching works (cached flag changes)
- [ ] Highlighting works (<mark> tags in results)
- [ ] Search history logged to database
- [ ] Rate limiting blocks excessive requests (429 after limit)

**HIGH Issues**:
- 🟠 Caching not working
- 🟠 Highlighting not working
- 🟠 Search history not logged
- 🟠 Rate limiting not enforced

---

### Stage 5: Security Review ⚠️ HIGH

**Check Input Validation**:
```bash
# Test XSS prevention
curl "http://localhost:8000/api/v1/search?q=<script>alert('xss')</script>"
# Should sanitize input (remove <script> tags)

# Test query length validation
curl "http://localhost:8000/api/v1/search?q=$(python3 -c 'print("a"*600)')"
# Should return 400 (query too long)

# Test limit validation
curl "http://localhost:8000/api/v1/search?q=test&limit=1000"
# Should return 400 (limit > 100)
```

**Run Security Scan**:
```bash
bandit -r backend/app/api/v1/search.py -ll
bandit -r backend/app/services/search_highlighting_service.py -ll
```

**Checklist**:
- [ ] Query sanitized (no XSS)
- [ ] Highlight output escaped (no XSS)
- [ ] Limit/offset validated
- [ ] Authentication required for /history
- [ ] Bandit scan clean (no HIGH/CRITICAL)

**CRITICAL Issues**:
- ❌ XSS vulnerability
- ❌ SQL injection vulnerability
- ❌ /history accessible without auth

---

### Stage 6: Performance Review 📊 MEDIUM

**Test Response Times**:
```bash
# Measure search endpoint
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/api/v1/search?q=test"

# curl-format.txt:
# time_total: %{time_total}\n
```

**Checklist**:
- [ ] Search endpoint < 200ms (p95)
- [ ] Suggestions endpoint < 50ms
- [ ] Caching reduces response time
- [ ] Search history logging non-blocking

**MEDIUM Issues**:
- 🟡 Response time > 500ms

---

## PASS/FAIL Criteria

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Output

Generate: `docs/reports/F034-Part2-code-review-report.md`

Include:
- Review summary (all stages)
- Issues by severity
- PASS/FAIL decision
- Test coverage %
- Performance metrics
- Next steps

---

**Review Prompt End**
