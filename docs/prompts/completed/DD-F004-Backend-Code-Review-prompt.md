# DD-F004 Backend Code Review Prompt

**Feature**: Podcast Creation Wizard
**Component**: Backend Code Review (FastAPI, SQLAlchemy, PostgreSQL)
**Review Type**: Comprehensive automated code review
**Target Audience**: AI Code Review Agent

---

## Mission

You are tasked with conducting a comprehensive code review of the backend implementation for the Podcast Creation Wizard feature (DD-F004). Your review must be thorough, systematic, and produce a detailed report identifying:

1. **Architecture Issues**: Design flaws, coupling problems, maintainability concerns
2. **Security Vulnerabilities**: SQL injection, authentication bypass, data exposure
3. **Performance Problems**: N+1 queries, missing indexes, inefficient algorithms
4. **Code Quality Issues**: Violations of SOLID principles, DRY, readability
5. **Testing Gaps**: Insufficient coverage, missing edge cases, weak assertions
6. **Documentation Issues**: Missing docstrings, outdated comments, unclear specs

**Your review must**:
- Follow industry best practices for Python/FastAPI development
- Check compliance with all design documents
- Validate TDD discipline and test quality
- Identify security vulnerabilities (OWASP Top 10)
- Assess performance and scalability
- Produce actionable, prioritized recommendations

---

## Design Document References

You must review the implementation against these design specifications:

### Core Design Documents (Backend Phases)

1. **DD-F004-Backend-Phase1-Database-Models.md** (`@docs/design/DD-F004-Backend-Phase1-Database-Models.md`)
   - Database schema specifications
   - SQLAlchemy model definitions
   - Alembic migration requirements
   - Foreign key relationships and constraints

2. **DD-F004-Backend-Phase2-Schemas-Services.md** (`@docs/design/DD-F004-Backend-Phase2-Schemas-Services.md`)
   - Pydantic schema definitions
   - Service layer architecture
   - Validation rules (4 segment mix rules)
   - ISO 8601 DayOfWeek standard (1-7)

3. **DD-F004-Backend-Phase3-API-Endpoints.md** (`@docs/design/DD-F004-Backend-Phase3-API-Endpoints.md`)
   - FastAPI endpoint specifications
   - Request/response formats
   - Error handling patterns
   - HTTP status codes

4. **DD-F004-Backend-Phase4-Scheduling-Integration.md** (`@docs/design/DD-F004-Backend-Phase4-Scheduling-Integration.md`)
   - APScheduler integration
   - Cron expression generation
   - ISO 8601 to cron conversion
   - Schedule lifecycle management

### Critical Amendments

5. **DD-F004-AMENDMENTS.md** (`@docs/design/DD-F004-AMENDMENTS.md`)
   - **Amendment #1**: DayOfWeek uses ISO 8601 (1=Monday, 7=Sunday)
   - **Amendment #2**: Field name is `days` (not `daysOfWeek`)
   - **Amendment #3**: Monthly schedules require `dayOfMonth` (1-31)
   - ISO to cron conversion: `cron_day = day_of_week % 7`

---

## Review Scope

### Files to Review

You must review all backend files created for DD-F004:

**Phase 1: Database & Models**
- `backend/app/models/podcast.py` - Podcast model
- `backend/app/models/caster.py` - Caster and CasterReference models
- `backend/app/models/segment_mix.py` - SegmentMix configuration model
- `backend/database/migrations/[timestamp]_add_podcast_wizard_models.py` - Alembic migration
- `backend/tests/unit/models/test_podcast.py` - Model tests
- `backend/tests/unit/models/test_caster.py` - Caster model tests

**Phase 2: Schemas & Services**
- `backend/app/schemas/podcast.py` - Pydantic schemas
- `backend/app/services/podcast_creation_service.py` - Main service
- `backend/app/services/caster_reference_service.py` - Caster reference service
- `backend/tests/unit/services/test_podcast_creation_service.py` - Service tests
- `backend/tests/unit/schemas/test_podcast_schemas.py` - Schema validation tests

**Phase 3: API Endpoints**
- `backend/app/api/v1/podcasts.py` - Podcast endpoints
- `backend/app/api/v1/content_areas.py` - Content area endpoints
- `backend/app/api/v1/casters.py` - Caster endpoints
- `backend/tests/integration/api/test_podcasts_api.py` - API integration tests
- `backend/tests/integration/api/test_casters_api.py` - Caster API tests

**Phase 4: Scheduling Integration**
- `backend/app/services/podcast_scheduling_service.py` - Scheduling service
- `backend/app/tasks/episode_generation_task.py` - Episode generation task
- `backend/tests/unit/services/test_podcast_scheduling_service.py` - Scheduling tests
- `backend/tests/integration/test_scheduled_episode_generation.py` - Integration tests

---

## Review Checklist

### 1. Architecture Review

#### ✅ Separation of Concerns
- [ ] Models contain only data structure (no business logic)
- [ ] Services contain all business logic (no direct DB access in routes)
- [ ] API routes are thin controllers (delegate to services)
- [ ] Clear separation between layers (models → services → routes)

#### ✅ Dependency Injection
- [ ] Database sessions injected via FastAPI `Depends()`
- [ ] Services properly injected into routes
- [ ] No global state or singletons (except config)
- [ ] All dependencies testable (can be mocked)

#### ✅ Error Handling
- [ ] Services raise domain-specific exceptions
- [ ] Exception handlers defined for all custom exceptions
- [ ] HTTP error responses include meaningful error details
- [ ] Stack traces never exposed to clients

#### ✅ Design Patterns
- [ ] Repository pattern used for data access (if applicable)
- [ ] Factory pattern for complex object creation (if needed)
- [ ] Strategy pattern for polymorphic behavior (if needed)
- [ ] Dependency inversion: abstractions over concrete implementations

**Example Issue to Flag**:
```python
# ❌ BAD: Business logic in API route
@router.post("/podcasts")
async def create_podcast(request: PodcastCreateRequest, db: AsyncSession = Depends(get_db)):
    # Direct DB operations in route - SHOULD BE IN SERVICE
    podcast = Podcast(
        title=request.title,
        description=request.description
    )
    db.add(podcast)
    await db.commit()
    return podcast

# ✅ GOOD: Thin controller, delegates to service
@router.post("/podcasts")
async def create_podcast(
    request: PodcastCreateRequest,
    service: PodcastCreationService = Depends(get_podcast_creation_service),
):
    podcast = await service.create_podcast(request)
    return podcast
```

---

### 2. Security Review

#### ✅ SQL Injection Prevention
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] If raw SQL exists, uses parameterized queries
- [ ] User input never interpolated into SQL strings
- [ ] LIKE queries properly escaped

#### ✅ Authentication & Authorization
- [ ] All endpoints require authentication (except public routes)
- [ ] User permissions checked before sensitive operations
- [ ] User can only access/modify their own podcasts
- [ ] Admin-only operations properly protected

#### ✅ Input Validation
- [ ] All inputs validated with Pydantic schemas
- [ ] String length limits enforced (title, description)
- [ ] File uploads validated (size, type, content)
- [ ] Array lengths validated (casters, content areas)
- [ ] Enum values validated (frequency, language)

#### ✅ Data Exposure
- [ ] Passwords never returned in responses (if applicable)
- [ ] Sensitive fields excluded from schemas (API keys, secrets)
- [ ] Error messages don't leak internal details
- [ ] Stack traces never exposed to clients

#### ✅ Rate Limiting & DoS Prevention
- [ ] Rate limiting configured for creation endpoints
- [ ] File upload size limits enforced
- [ ] Pagination required for list endpoints
- [ ] Query timeouts configured

**Example Issue to Flag**:
```python
# ❌ BAD: No input validation on array length
class PodcastCreateRequest(BaseModel):
    guestIds: List[int]  # No max length - could submit 10,000 IDs!

# ✅ GOOD: Enforce reasonable limits
class PodcastCreateRequest(BaseModel):
    guestIds: List[int] = Field(..., max_length=3, description="Up to 3 guests")

# ❌ BAD: Raw SQL with string interpolation
query = f"SELECT * FROM podcasts WHERE title = '{title}'"  # SQL INJECTION!

# ✅ GOOD: Parameterized query
query = select(Podcast).where(Podcast.title == title)
```

---

### 3. Performance Review

#### ✅ Database Queries
- [ ] No N+1 query problems (use `selectinload()` or `joinedload()`)
- [ ] Indexes exist on foreign keys
- [ ] Indexes exist on frequently queried columns
- [ ] Queries use pagination for large result sets
- [ ] Unnecessary data not fetched (only select needed columns)

#### ✅ Transactions
- [ ] Database transactions properly scoped
- [ ] Read-only queries don't open transactions
- [ ] Long-running operations don't hold transactions
- [ ] Transactions rolled back on errors

#### ✅ Caching
- [ ] Static data cached (content areas, caster references)
- [ ] Cache invalidation strategy defined
- [ ] Cache TTL appropriate for data volatility
- [ ] No cache stampede risks

#### ✅ Async Operations
- [ ] All database operations use `async`/`await`
- [ ] No blocking I/O in async functions
- [ ] Background tasks for long-running operations
- [ ] Proper connection pool configuration

**Example Issue to Flag**:
```python
# ❌ BAD: N+1 query problem
podcasts = await db.execute(select(Podcast))
for podcast in podcasts:
    # This executes a separate query for each podcast!
    host = await db.get(Caster, podcast.host_id)

# ✅ GOOD: Eager loading with joinedload
podcasts = await db.execute(
    select(Podcast).options(joinedload(Podcast.host))
)

# ❌ BAD: No pagination on list endpoint
@router.get("/podcasts")
async def list_podcasts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Podcast))  # Could return 1 million rows!
    return result.scalars().all()

# ✅ GOOD: Pagination enforced
@router.get("/podcasts")
async def list_podcasts(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Podcast).offset(skip).limit(limit)
    )
    return result.scalars().all()
```

---

### 4. Code Quality Review

#### ✅ SOLID Principles
- [ ] **Single Responsibility**: Each class/function has one reason to change
- [ ] **Open/Closed**: Classes open for extension, closed for modification
- [ ] **Liskov Substitution**: Subtypes substitutable for base types
- [ ] **Interface Segregation**: No unused interface methods
- [ ] **Dependency Inversion**: Depend on abstractions, not concretions

#### ✅ DRY (Don't Repeat Yourself)
- [ ] No duplicated validation logic
- [ ] No duplicated query patterns
- [ ] Common functionality extracted to utilities
- [ ] No copy-pasted code blocks

#### ✅ Readability
- [ ] Functions ≤50 lines (except complex algorithms with justification)
- [ ] Classes ≤300 lines
- [ ] Variable names descriptive and clear
- [ ] No magic numbers (use named constants)
- [ ] Complex logic has explanatory comments

#### ✅ Type Safety
- [ ] All function signatures have type hints
- [ ] Return types explicitly declared
- [ ] No use of `Any` type (except unavoidable cases)
- [ ] Mypy passes with no errors

**Example Issue to Flag**:
```python
# ❌ BAD: Function doing too much (SRP violation)
async def create_podcast_and_schedule_and_send_email(request: PodcastCreateRequest):
    # 1. Create podcast
    podcast = Podcast(...)
    db.add(podcast)

    # 2. Create schedule
    schedule = Schedule(...)
    db.add(schedule)

    # 3. Send email
    send_email(...)

    await db.commit()

# ✅ GOOD: Separate responsibilities
async def create_podcast(request: PodcastCreateRequest):
    podcast = Podcast(...)
    db.add(podcast)
    await db.commit()
    return podcast

async def schedule_episode_generation(podcast_id: int):
    schedule = Schedule(...)
    db.add(schedule)
    await db.commit()

async def notify_podcast_created(podcast_id: int):
    send_email(...)

# ❌ BAD: Magic numbers
if segment_duration > 20:
    raise ValueError("Too long")

# ✅ GOOD: Named constants
MAX_SEGMENT_DURATION = 20  # minutes
if segment_duration > MAX_SEGMENT_DURATION:
    raise ValueError(f"Segment duration must be ≤{MAX_SEGMENT_DURATION} minutes")
```

---

### 5. Testing Review

#### ✅ Test Coverage
- [ ] Overall coverage ≥80%
- [ ] Unit test coverage ≥90%
- [ ] Integration test coverage ≥70%
- [ ] All public methods tested
- [ ] All edge cases tested

#### ✅ Test Quality
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are independent (no shared state)
- [ ] Tests use descriptive names (`test_create_podcast_with_valid_data`)
- [ ] Mocks used for external dependencies
- [ ] Assertions are specific (not just `assert result`)

#### ✅ TDD Compliance
- [ ] Tests exist for all implementation code
- [ ] No implementation without tests
- [ ] Red-Green-Refactor discipline followed
- [ ] No disabled tests in production code

#### ✅ Test Organization
- [ ] Unit tests in `tests/unit/`
- [ ] Integration tests in `tests/integration/`
- [ ] Test files mirror source structure
- [ ] Fixtures properly organized in `conftest.py`

**Example Issue to Flag**:
```python
# ❌ BAD: Weak assertion
def test_create_podcast():
    result = create_podcast(request)
    assert result  # Too vague! What are we checking?

# ✅ GOOD: Specific assertions
def test_create_podcast_returns_podcast_with_correct_attributes():
    request = PodcastCreateRequest(title="Test", hostId=1)
    result = await create_podcast(request)

    assert result.id is not None
    assert result.title == "Test"
    assert result.host_id == 1
    assert result.created_at is not None

# ❌ BAD: Tests share state
class TestPodcastService:
    podcast = None  # Shared state between tests!

    def test_create(self):
        self.podcast = create_podcast()

    def test_update(self):
        update_podcast(self.podcast)  # Depends on test_create!

# ✅ GOOD: Independent tests with fixtures
@pytest.fixture
async def podcast(db):
    podcast = await create_podcast(PodcastCreateRequest(title="Test", hostId=1))
    yield podcast
    await db.delete(podcast)

async def test_update_podcast_title(db, podcast):
    await update_podcast_title(podcast.id, "New Title")
    updated = await db.get(Podcast, podcast.id)
    assert updated.title == "New Title"
```

---

### 6. Documentation Review

#### ✅ Docstrings
- [ ] All public classes have docstrings
- [ ] All public methods have docstrings
- [ ] Docstrings follow Google style
- [ ] Parameters documented with types
- [ ] Return values documented
- [ ] Exceptions documented

#### ✅ Code Comments
- [ ] Complex algorithms have explanatory comments
- [ ] Non-obvious business logic has context
- [ ] No commented-out code
- [ ] No TODO comments in production code

#### ✅ API Documentation
- [ ] OpenAPI schema auto-generated correctly
- [ ] Request/response examples provided
- [ ] Error responses documented
- [ ] Endpoint descriptions clear and complete

**Example Issue to Flag**:
```python
# ❌ BAD: No docstring, unclear function
async def create(r: dict, db):
    p = Podcast(**r)
    db.add(p)
    await db.commit()
    return p

# ✅ GOOD: Proper docstring with Google style
async def create_podcast(
    request: PodcastCreateRequest,
    db: AsyncSession
) -> Podcast:
    """
    Create a new podcast with complete configuration.

    Args:
        request: Podcast creation request with all required fields
        db: Database session for persistence

    Returns:
        Created podcast instance with generated ID

    Raises:
        ValidationError: If request data is invalid
        DuplicateError: If podcast with same title already exists
        DatabaseError: If database operation fails

    Example:
        >>> request = PodcastCreateRequest(title="Tech News", hostId=1)
        >>> podcast = await create_podcast(request, db)
        >>> print(podcast.id)
        123
    """
    podcast = Podcast(
        title=request.title,
        description=request.description,
        host_id=request.host_id,
    )
    db.add(podcast)
    await db.commit()
    await db.refresh(podcast)
    return podcast
```

---

### 7. Design Document Compliance

#### ✅ DayOfWeek Standard (ISO 8601)
- [ ] DayOfWeek validation checks 1-7 range (not 0-6)
- [ ] ISO to cron conversion: `cron_day = day_of_week % 7`
- [ ] Error messages reference ISO 8601 (1=Monday, 7=Sunday)

#### ✅ Field Naming
- [ ] Field name is `days` (not `daysOfWeek`)
- [ ] Pydantic alias: `Field(alias="days")`
- [ ] Validation checks `days` field for weekly_custom frequency

#### ✅ Monthly Schedule Support
- [ ] `dayOfMonth` field exists in PublicationSchedule
- [ ] Validation: 1-31 range
- [ ] Cron expression: `{minute} {hour} {day_of_month} * *`

#### ✅ Segment Mix Rules (All 4 Must Pass)
- [ ] Rule 1: If news enabled → at least 1 topic enabled
- [ ] Rule 2: At least 1 topic segment enabled
- [ ] Rule 3: Total duration accounts for segments + transitions + 3min overhead
- [ ] Rule 4: Individual segment durations within reasonable ranges

**Example Issue to Flag**:
```python
# ❌ BAD: Using 0-6 range (JavaScript convention)
class PublicationSchedule(BaseModel):
    dayOfWeek: Optional[int] = Field(None, ge=0, le=6)  # WRONG!

# ✅ GOOD: Using ISO 8601 (1-7)
class PublicationSchedule(BaseModel):
    dayOfWeek: Optional[int] = Field(
        None,
        ge=1,
        le=7,
        description="Day of week (1=Monday, 7=Sunday, ISO 8601)"
    )

# ❌ BAD: Missing dayOfMonth for monthly frequency
elif freq == 'monthly':
    # Missing dayOfMonth validation!
    pass

# ✅ GOOD: Complete monthly validation
elif freq == 'monthly':
    if schedule.dayOfMonth is None:
        raise ValueError("dayOfMonth required for monthly frequency")
    if not (1 <= schedule.dayOfMonth <= 31):
        raise ValueError("dayOfMonth must be 1-31")

# ❌ BAD: Missing segment mix rule validation
if not segment_mix.topicSegments:
    # Only checking one rule!
    raise ValueError("At least one topic segment required")

# ✅ GOOD: All 4 rules validated
def validate_segment_mix(segment_mix: SegmentMixConfiguration):
    # Rule 1: News → at least 1 topic
    if segment_mix.newsSegment.enabled:
        if not any(t.enabled for t in segment_mix.topicSegments):
            raise ValueError("News segment requires at least one topic segment")

    # Rule 2: At least 1 topic enabled
    enabled_topics = [t for t in segment_mix.topicSegments if t.enabled]
    if len(enabled_topics) == 0:
        raise ValueError("At least one topic segment must be enabled")

    # Rule 3: Total duration check
    calculated = sum_segment_durations(segment_mix)
    transition_overhead = len(enabled_topics) * 0.5
    required = calculated + transition_overhead + 3
    if segment_mix.totalTargetDuration < required:
        raise ValueError(f"Total duration must be at least {required}min")

    # Rule 4: Individual durations
    if segment_mix.introSegment.enabled and segment_mix.introSegment.targetDuration > 5:
        raise ValueError("Intro duration should not exceed 5 minutes")
```

---

## Review Output Format

Your code review must produce a report in the following format and save it to:

**Report Location**: `@docs/reports/DD-F004-Backend-Code-Review-Report.md`

### Report Structure

```markdown
# DD-F004 Backend Code Review Report

**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Review Agent
**Implementation Phase**: All 4 Phases (Database, Schemas/Services, API, Scheduling)

---

## Executive Summary

**Overall Assessment**: [PASS | PASS_WITH_WARNINGS | NEEDS_REVISION | REJECT]

**Coverage Metrics**:
- Overall Coverage: X%
- Unit Test Coverage: X%
- Integration Test Coverage: X%

**Critical Issues**: X
**High Priority Issues**: X
**Medium Priority Issues**: X
**Low Priority Issues**: X

**Recommendation**: [Brief 2-3 sentence recommendation]

---

## 1. Architecture Review

### ✅ Strengths
- [List architectural strengths found]

### ⚠️ Issues Found

#### [PRIORITY] Issue #1: [Title]
**Severity**: CRITICAL | HIGH | MEDIUM | LOW
**Category**: Architecture
**Location**: `file_path.py:line_number`

**Problem**:
[Detailed description of the issue]

**Code Example**:
```python
# Current problematic code
[snippet]
```

**Recommendation**:
[How to fix it]

**Fixed Code**:
```python
# Recommended solution
[snippet]
```

**Impact**: [Why this matters]

---

## 2. Security Review

### ✅ Strengths
- [List security strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

---

## 3. Performance Review

### ✅ Strengths
- [List performance strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

---

## 4. Code Quality Review

### ✅ Strengths
- [List code quality strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

---

## 5. Testing Review

### ✅ Strengths
- [List testing strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

### Coverage Report

**Overall Coverage**: X%

| Module | Coverage | Missing Lines |
|--------|----------|---------------|
| app/models/podcast.py | X% | [line ranges] |
| app/services/podcast_creation_service.py | X% | [line ranges] |
| ... | ... | ... |

---

## 6. Documentation Review

### ✅ Strengths
- [List documentation strengths]

### ⚠️ Issues Found

[Same format as Architecture section]

---

## 7. Design Document Compliance

### ✅ Compliant Areas
- [List areas that comply with design docs]

### ⚠️ Non-Compliant Areas

#### ISO 8601 DayOfWeek Compliance
- [ ] ✅ Validation uses 1-7 range
- [ ] ❌ Error at `file.py:line` - uses 0-6 range

#### Field Naming Compliance
- [ ] ✅ Field name is `days`
- [ ] ❌ Error at `file.py:line` - uses `daysOfWeek`

#### Monthly Schedule Support
- [ ] ✅ dayOfMonth field exists
- [ ] ✅ Validation: 1-31 range
- [ ] ❌ Error at `file.py:line` - missing cron conversion

#### Segment Mix Rules
- [ ] ✅ Rule 1: News → topics check
- [ ] ✅ Rule 2: At least 1 topic
- [ ] ❌ Rule 3: Duration calculation missing transition overhead
- [ ] ✅ Rule 4: Individual durations validated

---

## 8. Summary of All Issues

### Critical Issues (Must Fix Before Merge)

| # | Title | Category | Location | Impact |
|---|-------|----------|----------|--------|
| 1 | [Title] | Security | file.py:123 | [Impact] |
| 2 | [Title] | Performance | file.py:456 | [Impact] |

### High Priority Issues (Should Fix Before Merge)

[Same table format]

### Medium Priority Issues (Fix in Follow-up)

[Same table format]

### Low Priority Issues (Nice to Have)

[Same table format]

---

## 9. Recommendations

### Immediate Actions Required
1. [Action 1 - Critical fix]
2. [Action 2 - High priority fix]

### Follow-up Actions
1. [Action 1 - Medium priority improvement]
2. [Action 2 - Technical debt reduction]

### Long-term Improvements
1. [Action 1 - Architecture enhancement]
2. [Action 2 - Developer experience improvement]

---

## 10. Sign-off

**Review Status**: [APPROVED | APPROVED_WITH_CONDITIONS | REJECTED]

**Conditions for Approval** (if applicable):
1. [Condition 1]
2. [Condition 2]

**Next Steps**:
- [Step 1]
- [Step 2]

**Reviewer**: AI Code Review Agent
**Date**: YYYY-MM-DD
```

---

## Review Methodology

### Step 1: Read All Design Documents
Read all 5 design documents thoroughly to understand:
- Expected database schema
- Expected API contracts
- Expected validation rules
- Expected scheduling behavior

### Step 2: Analyze Implementation
For each file in scope:
1. Read the file completely
2. Check against design specifications
3. Identify violations of best practices
4. Note security vulnerabilities
5. Flag performance concerns
6. Document code quality issues
7. Assess test coverage

### Step 3: Cross-File Analysis
Look for:
- Consistency across files
- Integration points
- Duplicate code
- Missing abstractions
- Architectural patterns

### Step 4: Generate Report
Produce comprehensive report with:
- Clear issue descriptions
- Code examples (before/after)
- Prioritized recommendations
- Actionable fix guidance

---

## Priority Definitions

**CRITICAL** (Must fix before merge):
- Security vulnerabilities
- Data corruption risks
- Complete design document violations
- Missing required functionality

**HIGH** (Should fix before merge):
- Performance problems (N+1 queries)
- Major code quality issues (SRP violations)
- Incomplete test coverage (<80%)
- Missing error handling

**MEDIUM** (Fix in follow-up):
- Minor code quality issues
- Missing docstrings
- Suboptimal implementations
- Technical debt

**LOW** (Nice to have):
- Code style improvements
- Additional test cases
- Documentation enhancements
- Refactoring opportunities

---

## Example Issue Templates

### Security Issue Template
```markdown
#### [CRITICAL] SQL Injection Vulnerability in Podcast Search

**Severity**: CRITICAL
**Category**: Security
**Location**: `backend/app/api/v1/podcasts.py:45`

**Problem**:
User input directly interpolated into raw SQL query, creating SQL injection vulnerability.

**Code Example**:
```python
# Current code (VULNERABLE)
@router.get("/podcasts/search")
async def search_podcasts(query: str):
    sql = f"SELECT * FROM podcasts WHERE title LIKE '%{query}%'"
    result = await db.execute(text(sql))
    return result.fetchall()
```

**Recommendation**:
Use SQLAlchemy ORM with parameterized queries.

**Fixed Code**:
```python
# Secure implementation
@router.get("/podcasts/search")
async def search_podcasts(query: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Podcast).where(Podcast.title.ilike(f"%{query}%"))
    )
    return result.scalars().all()
```

**Impact**:
Attacker could execute arbitrary SQL commands, potentially accessing or deleting all data in the database.

**OWASP Reference**: A03:2021 - Injection
```

### Performance Issue Template
```markdown
#### [HIGH] N+1 Query Problem in Podcast List

**Severity**: HIGH
**Category**: Performance
**Location**: `backend/app/api/v1/podcasts.py:78`

**Problem**:
Fetching podcasts triggers separate query for each podcast's host, resulting in N+1 queries.

**Code Example**:
```python
# Current code (N+1)
@router.get("/podcasts")
async def list_podcasts(db: AsyncSession = Depends(get_db)):
    podcasts = await db.execute(select(Podcast))
    for podcast in podcasts.scalars():
        host = await db.get(Caster, podcast.host_id)  # Separate query!
        podcast.host_name = host.name
    return podcasts
```

**Recommendation**:
Use eager loading with `joinedload()` or `selectinload()`.

**Fixed Code**:
```python
# Optimized with eager loading
@router.get("/podcasts")
async def list_podcasts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Podcast).options(joinedload(Podcast.host))
    )
    return result.unique().scalars().all()
```

**Impact**:
For 100 podcasts, current code executes 101 queries. Fixed code executes 1-2 queries. Performance improvement: 50-100x faster for large datasets.

**Benchmark**:
- Current: ~5000ms for 100 podcasts
- Fixed: ~50ms for 100 podcasts
```

---

## Start Review

You are now ready to begin the comprehensive code review.

**Your first task**:
1. Read all 5 design documents thoroughly
2. Locate all backend files in scope
3. Analyze each file systematically
4. Document all issues found
5. Generate comprehensive report at `@docs/reports/DD-F004-Backend-Code-Review-Report.md`

Remember: **Be thorough, objective, and provide actionable guidance.**

Good luck! 🔍
