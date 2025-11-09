# Implementation Prompt: F036-Part2 - RSS Feed Generation Service & API Endpoints

**Feature ID**: F036-Part2
**Design Document**: `docs/design/F036-Part2-RSS-Generation-API.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: RSS Feed Generation per Podcast - Part 2: RSS Generation Service & API Endpoints
**Design Document**: `docs/design/F036-Part2-RSS-Generation-API.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F036-Part2-RSS-Generation-API.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/api-design.md` (API design reference)
- [ ] Part 1 documentation: `docs/design/F036-Part1-Database-RSS-Metadata.md`

**Verify Understanding**:
- What service needs to be implemented?
- What API endpoints need to be created?
- What RSS 2.0 and iTunes fields are required?
- How should ETag caching work?

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementing service
@pytest.mark.asyncio
async def test_generate_rss_feed_with_complete_metadata(db_session):
    """Test RSS feed generation with all iTunes metadata"""
    service = RSSFeedGenerationService(db_session)

    podcast = create_test_podcast(id=1, title='Tech News')
    rss_config = create_test_rss_config(
        podcast_id=1,
        itunes_category='Technology',
        itunes_author='John Doe'
    )

    xml = await service.generate_rss_feed(podcast_id=1)

    assert '<?xml version="1.0" encoding="UTF-8"?>' in xml
    assert '<rss version="2.0"' in xml
    assert '<title>Tech News</title>' in xml
    # Test fails - service doesn't exist yet
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/unit/services/test_rss_feed_generation_service.py -v`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
class RSSFeedGenerationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_rss_feed(self, podcast_id: int) -> str:
        return '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Tech News</title></channel></rss>'
        # Test passes with minimal XML
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/unit/services/test_rss_feed_generation_service.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with full RSS generation
class RSSFeedGenerationService:
    """Service for generating RSS 2.0 podcast feeds"""

    ITUNES_NS = 'http://www.itunes.com/dtds/podcast-1.0.dtd'

    async def generate_rss_feed(self, podcast_id: int) -> str:
        # Load podcast with optimized query
        # Build RSS XML with all iTunes fields
        # Return complete RSS 2.0 XML
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Add documentation (docstrings)

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 API Endpoints Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create 4 API endpoints:
  - GET /api/v1/public/podcasts/{podcast_id}/feed (public)
  - GET /api/v1/podcasts/{podcast_id}/rss-config (authenticated)
  - PATCH /api/v1/podcasts/{podcast_id}/rss-config (authenticated)
  - POST /api/v1/podcasts/{podcast_id}/rss-config/validate (authenticated)
- [ ] Update `docs/api-design.md`:
  - Add all 4 endpoints with full documentation
  - Include request/response examples
  - Document authentication requirements
  - Document authorization rules

**VERIFICATION**:
```bash
# Test all endpoints work
curl http://localhost:8000/api/v1/public/podcasts/1/feed
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/podcasts/1/rss-config

# Verify docs updated
git diff docs/api-design.md
```

---

#### 3.2 RSS Feed Generation Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Generate valid RSS 2.0 XML with iTunes namespace
- [ ] Include all required RSS 2.0 elements (title, link, description, language)
- [ ] Include all iTunes metadata fields from `podcast_rss_config`
- [ ] Include episode items sorted by publication date (newest first)
- [ ] Escape XML special characters (`<`, `>`, `&`, `"`, `'`)
- [ ] Generate ETag from content hash
- [ ] Support conditional GET (304 Not Modified)

**VERIFICATION**:
```bash
# Validate RSS XML
curl http://localhost:8000/api/v1/public/podcasts/1/feed | xmllint --format -

# Test ETag caching
etag=$(curl -I http://localhost:8000/api/v1/public/podcasts/1/feed | grep -i etag | cut -d' ' -f2)
curl -H "If-None-Match: $etag" http://localhost:8000/api/v1/public/podcasts/1/feed
# Should return 304 Not Modified
```

---

#### 3.3 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, exceptions)
- [ ] Test edge cases (boundary values, null, empty)
- [ ] Test XML escaping (special characters)
- [ ] Test authorization (ownership checks)
- [ ] Test conditional GET (ETag matching)
- [ ] No skipped tests (unless explicitly justified)

**Test Files Required**:
- `backend/tests/unit/services/test_rss_feed_generation_service.py` (25+ tests)
- `backend/tests/unit/api/test_rss_api.py` (20+ tests)
- `backend/tests/integration/test_rss_feed_integration.py` (8+ tests)

**VERIFICATION**:
```bash
# Run tests with coverage
pytest --cov=backend/app/services/rss_feed_generation_service \
       --cov=backend/app/api/v1/rss_feeds \
       --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.4 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] XML escape all user input (use ET built-in escaping)
- [ ] Verify podcast ownership for authenticated endpoints
- [ ] Validate all input via Pydantic schemas
- [ ] No SQL injection (use SQLAlchemy ORM)
- [ ] No hardcoded secrets
- [ ] Run security scan: `bandit -r backend/app/`

**Example Secure Code**:
```python
# GOOD: XML escaping via ElementTree
import xml.etree.ElementTree as ET

elem = ET.Element('title')
elem.text = user_input  # ET automatically escapes <, >, &, etc.

# GOOD: Authorization check
async def update_rss_config(podcast_id: int, current_user: User):
    if not await verify_podcast_ownership(podcast_id, current_user, db):
        raise HTTPException(status_code=403, detail="Not authorized")
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout main
git pull origin main
git checkout -b feature/F036-part2-rss-generation-api
```

#### Step 2: Write Service Tests (RED Phase)
- Create test file: `backend/tests/unit/services/test_rss_feed_generation_service.py`
- Write 25+ test cases (see design doc Section 5.2)
- Run tests: `pytest tests/unit/services/test_rss_feed_generation_service.py -v`
- Verify tests FAIL (service doesn't exist yet)

#### Step 3: Create RSSFeedGenerationService (GREEN Phase)
- Create file: `backend/app/services/rss_feed_generation_service.py`
- Implement RSS XML generation (see design doc Section 8.1)
- Run tests: `pytest tests/unit/services/test_rss_feed_generation_service.py -v`
- Verify tests PASS

#### Step 4: Write API Endpoint Tests (RED Phase)
- Create test file: `backend/tests/unit/api/test_rss_api.py`
- Write 20+ test cases (see design doc Section 5.2)
- Run tests: `pytest tests/unit/api/test_rss_api.py -v`
- Verify tests FAIL (endpoints don't exist yet)

#### Step 5: Create API Endpoints (GREEN Phase)
- Create file: `backend/app/api/v1/rss_feeds.py`
- Implement 4 endpoints (see design doc Section 8.1)
- Create schema file: `backend/app/schemas/rss_feed.py`
- Run tests: `pytest tests/unit/api/test_rss_api.py -v`
- Verify tests PASS

#### Step 6: Write Integration Tests (RED Phase)
- Create test file: `backend/tests/integration/test_rss_feed_integration.py`
- Write 8+ integration test cases (see design doc Section 5.3)
- Run tests: `pytest tests/integration/test_rss_feed_integration.py -v`
- Verify tests FAIL initially, then PASS after implementation

#### Step 7: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add comprehensive docstrings
- Optimize database queries (use joinedload to avoid N+1)
- Run all tests: `pytest -v`
- Verify all tests still PASS

#### Step 8: Verify Coverage
```bash
pytest --cov=backend/app/services/rss_feed_generation_service \
       --cov=backend/app/api/v1/rss_feeds \
       --cov-report=term-missing

# Must show ≥ 85% coverage
```

#### Step 9: Run Linting & Type Checking
```bash
ruff check backend/app/services/rss_feed_generation_service.py
ruff check backend/app/api/v1/rss_feeds.py
ruff check backend/app/schemas/rss_feed.py
mypy backend/app/services/rss_feed_generation_service.py
mypy backend/app/api/v1/rss_feeds.py
mypy backend/app/schemas/rss_feed.py
```

#### Step 10: Run Security Scan
```bash
bandit -r backend/app/services/rss_feed_generation_service.py
bandit -r backend/app/api/v1/rss_feeds.py
# Must show no HIGH or CRITICAL issues
```

#### Step 11: Update Documentation
- [ ] Update `docs/api-design.md` (add 4 new endpoints)
- [ ] Add complete endpoint documentation with examples
- [ ] Document authentication/authorization requirements
- [ ] Document request/response schemas

#### Step 12: Manual Testing
```bash
# Start server
uvicorn app.main:app --reload

# Test public feed endpoint
curl http://localhost:8000/api/v1/public/podcasts/1/feed | xmllint --format -

# Test conditional GET
etag=$(curl -I http://localhost:8000/api/v1/public/podcasts/1/feed | grep -i etag | cut -d' ' -f2)
curl -H "If-None-Match: $etag" http://localhost:8000/api/v1/public/podcasts/1/feed
# Should return 304

# Test authenticated endpoints
token="your-test-token"
curl -H "Authorization: Bearer $token" http://localhost:8000/api/v1/podcasts/1/rss-config

curl -X PATCH \
     -H "Authorization: Bearer $token" \
     -H "Content-Type: application/json" \
     -d '{"itunesAuthor": "Updated Author"}' \
     http://localhost:8000/api/v1/podcasts/1/rss-config

curl -X POST \
     -H "Authorization: Bearer $token" \
     http://localhost:8000/api/v1/podcasts/1/rss-config/validate
```

#### Step 13: Commit Code
```bash
git add .
git commit -m "Implement F036-Part2: RSS Feed Generation Service & API Endpoints

- Add RSSFeedGenerationService with RSS 2.0 XML generation
- Add 4 API endpoints (public feed, get/update config, validate)
- Add ETag-based conditional GET (304 Not Modified)
- Add feed validation against RSS 2.0 and Apple Podcasts requirements
- Add 53+ tests with 85%+ coverage
- Update docs/api-design.md with new endpoints
- All tests passing, no linting errors"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for database I/O
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
async def generate_rss_feed(self, podcast_id: int) -> str:
    """
    Generate RSS 2.0 XML feed for podcast.

    Args:
        podcast_id: ID of the podcast

    Returns:
        RSS 2.0 XML as string

    Raises:
        ValueError: If podcast or RSS config not found
    """
    # Implementation...
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Skip API documentation in docs/api-design.md
- Use string concatenation for XML (use ElementTree)
- Forget to escape XML special characters
- Skip authorization checks on authenticated endpoints

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F036-Part2-implementation-report.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- API endpoints created (4 endpoints)
- Test coverage achieved
- Any decisions made during implementation
- Any challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/services/rss_feed_generation_service.py`
   - `backend/app/api/v1/rss_feeds.py`
   - `backend/app/schemas/rss_feed.py`
   - All test files (53+ tests)

2. **Documentation Updates**:
   - Updated `docs/api-design.md`

3. **Implementation Report**:
   - File: `docs/reports/F036-Part2-implementation-report.md`

4. **Verification Results**:
   - Test results: `pytest --cov` output (≥85% coverage)
   - Linting results: `ruff check` output (no errors)
   - Security scan: `bandit` output (no HIGH/CRITICAL)
   - Manual test results (feed validation, ETag caching)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 53+ tests)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **4 API endpoints work correctly**
✅ **RSS feed validates with xmllint**
✅ **ETag conditional GET returns 304**
✅ **docs/api-design.md updated**
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F036-Part2 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (53+ tests)
- ✅ 4 API endpoints + docs/api-design.md update
- ✅ RSS 2.0 XML generation with iTunes namespace
- ✅ ETag caching for performance
- ✅ Security best practices (XML escaping, authorization)
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
