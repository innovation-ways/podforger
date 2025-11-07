# DD-F004: Backend Implementation Prompt

**Task**: Complete Backend Implementation for Podcast Creation Wizard
**Target**: AI Developer Agent
**Estimated Effort**: 8-10 hours (continuous implementation)
**Methodology**: Test-Driven Development (TDD) with Red-Green-Refactor

---

## Mission

You are tasked with implementing the complete backend for the Podcast Creation Wizard feature (DD-F004). This is a **continuous, sequential implementation** - you must complete all 4 phases without stopping until the entire backend is fully functional and tested.

**Your implementation must**:
1. Follow **strict TDD discipline** (write tests first, then implementation)
2. Achieve **≥80% test coverage** for all code
3. Complete **all 4 phases sequentially** without interruption
4. Produce **production-ready code** (no TODOs, no placeholders, no stubs)
5. Update **living documentation** as you progress

---

## Design Documents Reference

You MUST read and follow these design documents in order:

### Phase 1: Database & Models
📄 **docs/design/DD-F004-Backend-Podcast-Creation-Wizard.md** (5,900 lines)
- Database schema design with 3 new tables
- Alembic migrations
- SQLAlchemy models
- Seed data

### Phase 2: Schemas & Services
📄 **docs/design/DD-F004-Backend-Phase2-Schemas-Services.md** (2,500 lines)
- Pydantic schemas with camelCase aliases
- Service layer implementation
- Business logic validation
- Cover image management

### Phase 3: API Endpoints
📄 **docs/design/DD-F004-Backend-Phase3-API-Endpoints.md** (2,200 lines)
- 13 REST API endpoints
- Request/response handling
- Error handling
- File upload/streaming

### Phase 4: Scheduling Integration
📄 **docs/design/DD-F004-Backend-Phase4-Scheduling-Integration.md** (2,000 lines)
- APScheduler integration
- Cron expression generation
- Episode scheduling service

### Critical Amendments
📄 **docs/design/DD-F004-AMENDMENTS.md**
- **MUST READ FIRST**: Critical fixes for DayOfWeek numbering, field names, and dayOfMonth support
- All issues have been resolved in the design documents

### Validation Report
📄 **docs/design/DD-F004-VALIDATION-REPORT.md**
- Comprehensive validation analysis
- Issues identified and resolved
- Quality assessment

---

## Implementation Phases

You must complete these phases **sequentially** without stopping:

### Phase 1: Database & Models (Estimated: 2 hours)

**Objectives**:
1. Create 3 new database tables: `podforger_config`, `casters_ref`, update `podcasts`
2. Write and apply Alembic migrations
3. Create SQLAlchemy models
4. Add seed data for casters_ref and podforger_config

**TDD Workflow**:
```bash
# 1. RED: Write failing tests
# tests/unit/models/test_podcast_model.py
# tests/unit/models/test_caster_ref_model.py
# tests/integration/database/test_migrations.py

# 2. GREEN: Create migrations and models
alembic revision --autogenerate -m "Add podcast wizard tables"
alembic upgrade head

# 3. REFACTOR: Verify and clean up
pytest tests/unit/models/ --cov=app/models
pytest tests/integration/database/ --cov
```

**Key Deliverables**:
- [ ] Migration: `podforger_config` table with 7 seed values
- [ ] Migration: `casters_ref` table (master caster templates)
- [ ] Migration: Update `podcasts` table with 6 new fields
- [ ] SQLAlchemy models for all tables
- [ ] Model relationships configured
- [ ] Unit tests for model validation
- [ ] Integration tests for database operations
- [ ] Coverage ≥80% for models

**Critical Details**:
- `casters_ref.avatar` uses BYTEA (binary storage)
- `casters_ref.voice_sample` uses BYTEA
- `podcasts.segment_mix` uses JSONB with validation
- `podcasts.cover_image` uses BYTEA
- DayOfWeek uses ISO 8601 (1=Monday, 7=Sunday)

**File Locations**:
```
backend/alembic/versions/TIMESTAMP_add_podcast_wizard_tables.py
backend/app/models/podcast.py (UPDATE)
backend/app/models/caster_ref.py (NEW)
backend/app/models/podforger_config.py (NEW)
```

---

### Phase 2: Schemas & Services (Estimated: 3 hours)

**Objectives**:
1. Create Pydantic schemas with camelCase aliases
2. Implement service layer for business logic
3. Add validation for segment mix and publication schedule
4. Create cover image management service

**TDD Workflow**:
```bash
# 1. RED: Write failing tests
# tests/unit/schemas/test_podcast_wizard_schemas.py
# tests/unit/services/test_cover_image_service.py
# tests/unit/services/test_podcast_creation_service.py

# 2. GREEN: Implement schemas and services
# backend/app/schemas/podcast_wizard.py
# backend/app/services/cover_image_service.py
# backend/app/services/podcast_creation_service.py

# 3. REFACTOR: Clean up and optimize
pytest tests/unit/schemas/ --cov=app/schemas
pytest tests/unit/services/ --cov=app/services
```

**Key Deliverables**:
- [ ] Pydantic schemas: `PodcastCreateRequest`, `PodcastResponse`, `PodcastUpdateRequest`
- [ ] Nested schemas: `SegmentMix`, `SegmentConfig`, `PublicationSchedule`
- [ ] Schema validation with 4 segment mix rules
- [ ] Schema validation for frequency-based schedules
- [ ] CoverImageService with upload/download/validation
- [ ] PodcastCreationService with business logic
- [ ] CasterReferenceService with content area filtering
- [ ] ConfigService for system configuration
- [ ] Unit tests for all schemas and services
- [ ] Coverage ≥80%

**Critical Details**:
- Use `Field(alias="camelCase")` for all fields
- Enable `populate_by_name = True` in model_config
- Serialize responses with `by_alias=True`
- DayOfWeek validation: 1-7 (ISO 8601)
- Field name: `days` (not `daysOfWeek`)
- Monthly schedules require `dayOfMonth`
- Segment mix overhead: 3 minutes fixed
- Cover image max size: 4MB (from podforger_config)

**File Locations**:
```
backend/app/schemas/podcast_wizard.py
backend/app/services/cover_image_service.py
backend/app/services/podcast_creation_service.py
backend/app/services/caster_reference_service.py
backend/app/services/config_service.py
```

---

### Phase 3: API Endpoints (Estimated: 2-3 hours)

**Objectives**:
1. Implement 13 REST API endpoints
2. Add request validation and error handling
3. Implement file upload/streaming
4. Add authentication and authorization

**TDD Workflow**:
```bash
# 1. RED: Write failing integration tests
# tests/integration/api/test_podcast_wizard_api.py

# 2. GREEN: Implement API endpoints
# backend/app/api/v1/podcasts.py (UPDATE)
# backend/app/api/v1/casters.py (NEW)
# backend/app/api/v1/content_areas.py (NEW)

# 3. REFACTOR: Clean up and optimize
pytest tests/integration/api/ --cov=app/api
```

**Key Deliverables**:
- [ ] POST /api/v1/podcasts/upload-cover
- [ ] GET /api/v1/podcasts/{id}/cover
- [ ] GET /api/v1/podcasts/placeholder-cover
- [ ] POST /api/v1/podcasts
- [ ] GET /api/v1/podcasts/{id}
- [ ] PATCH /api/v1/podcasts/{id}
- [ ] DELETE /api/v1/podcasts/{id}
- [ ] POST /api/v1/podcasts/{id}/publish
- [ ] POST /api/v1/podcasts/{id}/archive
- [ ] GET /api/v1/content-areas
- [ ] GET /api/v1/casters/references
- [ ] GET /api/v1/casters/references/{id}/avatar
- [ ] GET /api/v1/casters/references/{id}/voice-sample
- [ ] Error handling for all endpoints
- [ ] Authentication with JWT
- [ ] Authorization checks (user owns podcast)
- [ ] Integration tests for all endpoints
- [ ] Coverage ≥80%

**Critical Details**:
- Use `UploadFile` for file uploads
- Return `Response` with binary data for streaming
- Set `Cache-Control` headers for images
- Return base64 data URLs for preview
- Validate file types and sizes
- Handle 400, 401, 403, 404, 422, 500 errors
- Use Pydantic for request validation
- Serialize responses with `by_alias=True`

**File Locations**:
```
backend/app/api/v1/podcasts.py (UPDATE)
backend/app/api/v1/casters.py (NEW)
backend/app/api/v1/content_areas.py (NEW)
```

---

### Phase 4: Scheduling Integration (Estimated: 2 hours)

**Objectives**:
1. Create episode scheduling service
2. Generate cron expressions for all frequencies
3. Integrate with existing APScheduler system
4. Handle schedule updates and deletions

**TDD Workflow**:
```bash
# 1. RED: Write failing tests
# tests/unit/services/test_episode_scheduling_service.py
# tests/integration/scheduling/test_schedule_creation.py

# 2. GREEN: Implement scheduling service
# backend/app/services/episode_scheduling_service.py

# 3. REFACTOR: Clean up and optimize
pytest tests/unit/services/test_episode_scheduling_service.py --cov
pytest tests/integration/scheduling/ --cov
```

**Key Deliverables**:
- [ ] EpisodeSchedulingService class
- [ ] Cron expression generation for daily, weekly, weekly_custom, monthly
- [ ] Pre-launch timing (30 minutes before scheduled time)
- [ ] ISO 8601 to cron conversion (day 1-7 → cron 0-6)
- [ ] Schedule creation on podcast creation
- [ ] Schedule update on podcast update
- [ ] Schedule deletion on podcast deletion
- [ ] Integration with existing TaskScheduler
- [ ] Unit tests for cron generation
- [ ] Integration tests for schedule lifecycle
- [ ] Coverage ≥80%

**Critical Details**:
- Fetch `episode_launch_minutes_before` from podforger_config (default: 30)
- Subtract launch minutes from scheduled time for cron
- Convert ISO 8601 day (1-7) to cron day (0-6): `cron_day = day_of_week % 7`
- For weekly_custom, create multiple scheduled tasks (one per day)
- For monthly, use specified dayOfMonth in cron expression
- Handle months where dayOfMonth doesn't exist (cron skips automatically)
- Payload template includes podcast_id and scheduled_time
- Task type: "episode_generation"

**File Locations**:
```
backend/app/services/episode_scheduling_service.py
```

---

## Test-Driven Development (TDD) Requirements

### Red-Green-Refactor Discipline

You MUST follow this workflow for every feature:

**🔴 RED Phase**: Write failing tests first
```python
# tests/unit/schemas/test_podcast_wizard_schemas.py
def test_podcast_create_request_validates_segment_mix():
    """Should reject segment mix exceeding total duration"""
    request = PodcastCreateRequest(
        title="Test",
        description="Test",
        language="en",
        targetDurationMinutes=10,
        segmentMix={
            "totalDurationMinutes": 10,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 15}  # Exceeds total
            }
        },
        episodeFrequency="daily",
        hostCasterId=1,
        guestCasterIds=[],
        contentAreaIds=[1]
    )
    # This should raise ValidationError
```

Run test: `pytest tests/unit/schemas/test_podcast_wizard_schemas.py::test_podcast_create_request_validates_segment_mix`

Expected: **FAIL** (function doesn't exist yet)

**🟢 GREEN Phase**: Write minimal code to pass
```python
# backend/app/schemas/podcast_wizard.py
@model_validator(mode='after')
def validate_segment_mix(self):
    """Validate segment duration logic"""
    total = self.segmentMix.totalDurationMinutes
    content_duration = sum(
        seg.estimatedMinutes or seg.targetMinutes or 0
        for seg in self.segmentMix.segments.values()
        if seg.included
    )
    overhead = 3  # Fixed overhead

    if content_duration + overhead > total:
        raise ValueError("Content duration exceeds total duration")

    return self
```

Run test: `pytest tests/unit/schemas/test_podcast_wizard_schemas.py::test_podcast_create_request_validates_segment_mix`

Expected: **PASS**

**🔵 REFACTOR Phase**: Improve code quality
- Extract magic numbers to constants
- Add docstrings
- Improve variable names
- Ensure tests still pass

### Coverage Requirements

- **Minimum**: 80% overall coverage
- **Target**: 90%+ coverage for critical paths
- **Unit Tests**: 90%+ coverage
- **Integration Tests**: Critical paths covered

Run coverage: `pytest --cov=app --cov-report=html --cov-report=term-missing`

### Test Organization

```
tests/
├── unit/
│   ├── models/
│   │   ├── test_podcast_model.py
│   │   ├── test_caster_ref_model.py
│   │   └── test_podforger_config_model.py
│   ├── schemas/
│   │   └── test_podcast_wizard_schemas.py
│   └── services/
│       ├── test_cover_image_service.py
│       ├── test_podcast_creation_service.py
│       ├── test_caster_reference_service.py
│       └── test_episode_scheduling_service.py
├── integration/
│   ├── api/
│   │   ├── test_podcast_wizard_api.py
│   │   ├── test_caster_references_api.py
│   │   └── test_content_areas_api.py
│   ├── database/
│   │   └── test_migrations.py
│   └── scheduling/
│       └── test_schedule_creation.py
└── conftest.py (shared fixtures)
```

---

## Critical Implementation Details

### DayOfWeek: ISO 8601 Convention

**IMPORTANT**: Use ISO 8601 standard (1=Monday, 7=Sunday)

```python
# Pydantic validation
@field_validator('dayOfWeek')
@classmethod
def validate_day_of_week(cls, v):
    """Validate ISO weekday: 1 (Monday) to 7 (Sunday)"""
    if v is not None and not (1 <= v <= 7):
        raise ValueError("dayOfWeek must be 1-7 (Monday-Sunday, ISO 8601)")
    return v

# Cron conversion (cron uses 0=Sunday, 6=Saturday)
def iso_to_cron_day(iso_day: int) -> int:
    """Convert ISO 8601 day (1-7) to cron day (0-6)"""
    return iso_day % 7  # 1->1, 2->2, ..., 6->6, 7->0
```

### Field Names: Use "days" not "daysOfWeek"

```python
# CORRECT
class PublicationSchedule(BaseModel):
    days: Optional[List[int]] = Field(None, alias="days")

# WRONG
class PublicationSchedule(BaseModel):
    daysOfWeek: Optional[List[int]] = Field(None, alias="daysOfWeek")  # ❌
```

### Monthly Schedules: dayOfMonth Required

```python
class PublicationSchedule(BaseModel):
    dayOfMonth: Optional[int] = Field(
        None,
        alias="dayOfMonth",
        ge=1,
        le=31,
        description="Day of month (1-31) - for monthly frequency"
    )

# Validation in PodcastCreateRequest
if freq == 'monthly':
    if schedule.dayOfMonth is None:
        raise ValueError("dayOfMonth required for monthly frequency")
```

### CamelCase Conversion

```python
# ALWAYS use Field aliases
class PodcastCreateRequest(BaseModel):
    targetDurationMinutes: int = Field(..., alias="targetDurationMinutes")
    segmentMix: SegmentMix = Field(..., alias="segmentMix")
    episodeFrequency: str = Field(..., alias="episodeFrequency")

    model_config = {
        "populate_by_name": True  # Accept both snake_case and camelCase
    }

# ALWAYS serialize with by_alias=True
@router.post("/podcasts", response_model=PodcastResponse)
async def create_podcast(request: PodcastCreateRequest):
    # ... business logic ...
    return podcast.model_dump(by_alias=True)  # Returns camelCase
```

### Segment Mix Validation Rules

Implement all 4 rules:

```python
@model_validator(mode='after')
def validate_segment_mix(self):
    """
    Validate segment duration logic and constraints.

    Rules:
    1. Intro and outro are mandatory
    2. At least one of news OR topics must be included
    3. Intermission only if BOTH news and topics included
    4. Duration validation: content + overhead ≤ total
    """
    segments = self.segments

    # Rule 1
    if not segments.get('intro', {}).get('included'):
        raise ValueError("Intro segment is mandatory")
    if not segments.get('outro', {}).get('included'):
        raise ValueError("Outro segment is mandatory")

    # Rule 2
    news_included = segments.get('news', {}).get('included', False)
    topics_included = segments.get('topic', {}).get('included', False)
    if not (news_included or topics_included):
        raise ValueError("At least one of news or topics must be included")

    # Rule 3
    intermission_included = segments.get('main_transition', {}).get('included', False)
    if intermission_included and not (news_included and topics_included):
        raise ValueError("Intermission only allowed if both news and topics are included")

    # Rule 4
    content_duration = sum(
        seg.estimatedMinutes or seg.targetMinutes or 0
        for seg in segments.values()
        if seg.included
    )
    overhead = 3  # Fixed: intro + intermission + outro overhead
    if content_duration + overhead > self.totalDurationMinutes:
        raise ValueError(f"Content duration ({content_duration}) + overhead ({overhead}) exceeds total ({self.totalDurationMinutes})")

    return self
```

---

## Quality Standards

### Code Quality Checklist

Before marking any phase complete:

- [ ] All tests pass: `pytest`
- [ ] Coverage ≥80%: `pytest --cov=app --cov-report=term-missing`
- [ ] No linting errors: `ruff check .`
- [ ] Type checking passes: `mypy app`
- [ ] No security issues: `bandit -r app`
- [ ] All functions have docstrings
- [ ] No TODO comments in code
- [ ] No placeholder implementations
- [ ] No disabled tests

### Performance Standards

- [ ] API response time < 500ms (non-file operations)
- [ ] File upload handles up to 4MB images
- [ ] Database queries use proper indexes
- [ ] N+1 queries avoided (use joins/eager loading)
- [ ] Transactions used for multi-table operations

### Security Standards

- [ ] SQL injection prevented (use SQLAlchemy ORM)
- [ ] File upload validation (type, size)
- [ ] Authentication required for protected endpoints
- [ ] Authorization checks (user owns resource)
- [ ] Sensitive data not logged
- [ ] CORS configured properly
- [ ] Rate limiting considered

---

## Living Documentation Updates

As you implement, update these files:

### During Implementation

**docs/db_datamodel.md**:
- [ ] Add `podforger_config` table documentation
- [ ] Add `casters_ref` table documentation
- [ ] Update `podcasts` table with new fields
- [ ] Update table count in header

**CLAUDE.md**:
- [ ] Note podcast creation wizard implementation complete
- [ ] Document any deviations from design (if necessary)

### After Implementation

Create implementation summary:
**docs/reports/DD-F004-Backend-Implementation-Summary.md**
- Implementation timeline
- Test coverage achieved
- Deviations from design (if any)
- Known issues or limitations
- Next steps

---

## Continuous Implementation Protocol

This is a **continuous implementation task**. You must:

1. **DO NOT STOP** between phases unless blocked by a critical error
2. **WORK SEQUENTIALLY**: Phase 1 → Phase 2 → Phase 3 → Phase 4
3. **VERIFY CONTINUOUSLY**: Run tests after each feature
4. **COMMUNICATE PROGRESS**: Report phase completion clearly
5. **ASK FOR HELP** if you encounter ambiguity or blocking issues

### Progress Reporting Format

After each phase, report:

```markdown
## Phase X Complete ✅

**Duration**: X hours
**Tests**: XX passed, 0 failed
**Coverage**: XX%

**Deliverables**:
- [x] Item 1
- [x] Item 2
- ...

**Files Created/Modified**:
- backend/app/models/podcast.py (MODIFIED)
- backend/app/models/caster_ref.py (NEW)
- ...

**Next Phase**: Phase X+1
```

---

## Error Handling

If you encounter issues:

### Ambiguity in Design
- Check **DD-F004-AMENDMENTS.md** first
- Check **DD-F004-VALIDATION-REPORT.md**
- Ask for clarification with specific line references

### Technical Blockers
- Document the blocker clearly
- Propose solutions
- Continue with other independent work if possible

### Test Failures
- Debug systematically
- Check design document specifications
- Verify test expectations are correct

---

## Final Checklist

Before declaring implementation complete:

### Phase 1: Database & Models
- [ ] 3 migrations created and applied
- [ ] All models created with relationships
- [ ] Seed data inserted
- [ ] Unit tests pass with ≥80% coverage
- [ ] Integration tests pass

### Phase 2: Schemas & Services
- [ ] All Pydantic schemas created
- [ ] CamelCase aliases configured
- [ ] All 4 segment mix validation rules implemented
- [ ] All services created and tested
- [ ] Unit tests pass with ≥80% coverage

### Phase 3: API Endpoints
- [ ] All 13 endpoints implemented
- [ ] File upload/streaming working
- [ ] Authentication and authorization working
- [ ] Error handling comprehensive
- [ ] Integration tests pass with ≥80% coverage

### Phase 4: Scheduling Integration
- [ ] EpisodeSchedulingService created
- [ ] Cron generation for all frequencies
- [ ] ISO 8601 conversion correct
- [ ] Integration with APScheduler working
- [ ] Unit and integration tests pass with ≥80% coverage

### Overall
- [ ] All tests pass: `pytest`
- [ ] Coverage ≥80%: `pytest --cov=app --cov-report=html`
- [ ] No linting errors: `ruff check .`
- [ ] Type checking passes: `mypy app`
- [ ] No security issues: `bandit -r app`
- [ ] Living documentation updated
- [ ] Implementation summary created

---

## Success Criteria

Implementation is complete when:

1. ✅ All 4 phases implemented following TDD
2. ✅ All tests pass (unit + integration)
3. ✅ Coverage ≥80% overall
4. ✅ All 13 API endpoints functional
5. ✅ Episode scheduling integrated with APScheduler
6. ✅ No TODO comments or placeholder code
7. ✅ Living documentation updated
8. ✅ Code ready for code review

---

## Start Implementation

**Your first action**: Read all design documents in order:
1. DD-F004-AMENDMENTS.md (critical fixes)
2. DD-F004-Backend-Podcast-Creation-Wizard.md (Phase 1)
3. DD-F004-Backend-Phase2-Schemas-Services.md (Phase 2)
4. DD-F004-Backend-Phase3-API-Endpoints.md (Phase 3)
5. DD-F004-Backend-Phase4-Scheduling-Integration.md (Phase 4)

**Then begin Phase 1**: Database & Models

**Remember**: TDD discipline, ≥80% coverage, continuous implementation, production-ready code.

Good luck! 🚀
