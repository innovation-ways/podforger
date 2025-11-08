# DD-F010: API User Endpoints - Implementation Prompt

## Task Overview

You are tasked with implementing comprehensive test coverage for **3 user-facing API endpoint modules** currently at **0% coverage**. This is a **CRITICAL** priority task that will improve overall project coverage from **55% to 60%** (+5%).

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F010-API-User-Endpoints-TDD.md`

---

## Task Scope

### Files Requiring Tests (3 files, 160 lines, 0% coverage → 80%+)

1. `app/api/v1/podcast_wizard.py` (65 lines) - Podcast creation wizard
2. `app/api/v1/rss_sources.py` (43 lines) - User RSS source management
3. `app/api/v1/user_profile.py` (52 lines) - User profile operations

### Test Files to Create (3 files, ~50 integration tests)

```
tests/integration/api/
├── test_podcast_wizard_api.py      (25-30 tests)
├── test_rss_sources_api.py         (15-20 tests)
└── test_user_profile_api.py        (10-15 tests)
```

---

## CRITICAL REQUIREMENTS

### ⚠️ COMPLETION MANDATE

**YOU MUST COMPLETE ALL TASKS BEFORE STOPPING**

This is not optional. You are required to:
1. ✅ Create ALL 3 test files
2. ✅ Write ALL ~50 integration tests
3. ✅ Test complete podcast creation workflow (critical user journey)
4. ✅ Test cover image upload and validation
5. ✅ Achieve ≥80% coverage for EACH of the 3 user endpoint files
6. ✅ Achieve ≥90% coverage for podcast_wizard.py (critical path)
7. ✅ Ensure ALL tests pass
8. ✅ Verify coverage with `pytest --cov` command

**DO NOT:**
- ❌ Stop after creating only some test files
- ❌ Skip podcast wizard workflow tests (critical user journey)
- ❌ Leave TODO comments in test code
- ❌ Skip file upload validation tests
- ❌ Mark task complete until ALL acceptance criteria are met

---

## Test Categories (MANDATORY)

### Podcast Wizard Tests (25-30 tests)

#### Content Areas
```python
async def test_list_content_areas_authenticated():
    """Test listing available content areas."""
    response = await client_user.get("/api/v1/podcasts/content-areas")
    assert response.status_code == 200
    assert "items" in response.json()
```

#### Caster References
```python
async def test_list_caster_references():
    """Test listing available caster templates."""
    response = await client_user.get("/api/v1/podcasts/casters/references")
    assert response.status_code == 200

async def test_get_caster_reference_avatar():
    """Test retrieving caster avatar image."""
    response = await client_user.get("/api/v1/podcasts/casters/references/1/avatar")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")
```

#### Cover Image Upload
```python
async def test_upload_cover_image_valid():
    """Test uploading valid cover image."""
    with open("test_image.jpg", "rb") as f:
        response = await client_user.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.jpg", f, "image/jpeg")}
        )
    assert response.status_code == 200
    assert "preview" in response.json()

async def test_upload_cover_image_invalid_type():
    """Test rejection of invalid image types."""
    with open("test.txt", "rb") as f:
        response = await client_user.post(
            "/api/v1/podcasts/upload-cover",
            files={"file": ("cover.txt", f, "text/plain")}
        )
    assert response.status_code == 422
```

#### Podcast Creation (Complete Workflow)
```python
async def test_create_podcast_complete_workflow():
    """Test complete podcast creation with all fields."""
    data = {
        "title": "Tech Daily",
        "description": "Daily tech news",
        "language": "en",
        "coverImageData": "data:image/jpeg;base64,...",
        "targetDurationMinutes": 15,
        "segmentMix": {
            "totalDurationMinutes": 15,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 10},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "daily",
        "publicationSchedule": {"timeOfDay": "09:00"},
        "hostCasterId": 1,
        "guestCasterIds": [2],
        "contentAreaIds": [1, 2]
    }
    response = await client_user.post("/api/v1/podcasts", json=data)
    assert response.status_code == 201
```

### RSS Sources Tests (15-20 tests)

```python
async def test_list_user_rss_sources():
    """Test listing RSS sources for authenticated user."""
    response = await client_user.get("/api/v1/rss-sources")
    assert response.status_code == 200

async def test_add_rss_source():
    """Test adding new RSS source."""
    data = {"url": "https://example.com/feed.xml", "name": "Tech News Feed"}
    response = await client_user.post("/api/v1/rss-sources", json=data)
    assert response.status_code == 201

async def test_rss_source_ownership():
    """Test users can only access their own RSS sources."""
    source = await create_rss_source(user_a)
    response = await client_user_b.get(f"/api/v1/rss-sources/{source.id}")
    assert response.status_code == 403
```

### User Profile Tests (10-15 tests)

```python
async def test_get_current_user_profile():
    """Test retrieving current user profile."""
    response = await client_user.get("/api/v1/users/me/profile")
    assert response.status_code == 200
    assert "email" in response.json()

async def test_update_user_profile():
    """Test updating user profile."""
    data = {"first_name": "John", "last_name": "Doe"}
    response = await client_user.patch("/api/v1/users/me/profile", json=data)
    assert response.status_code == 200
```

---

## Implementation Workflow

### Phase 1: Setup (30 minutes)
1. Create test image files for upload tests
2. Update fixtures in `tests/conftest.py`
3. Verify file upload handling works

### Phase 2: Podcast Wizard Tests (3-4 hours)
1. Create `test_podcast_wizard_api.py`
2. Implement content areas tests
3. Implement caster references tests
4. Implement cover image upload tests (critical)
5. Implement podcast CRUD tests
6. **Implement complete workflow test (MANDATORY)**
7. Run tests and verify ≥90% coverage for podcast_wizard.py

### Phase 3: RSS Sources Tests (1-2 hours)
1. Create `test_rss_sources_api.py`
2. Implement CRUD tests
3. Implement ownership tests
4. Run tests and verify ≥80% coverage

### Phase 4: User Profile Tests (1 hour)
1. Create `test_user_profile_api.py`
2. Implement profile CRUD tests
3. Implement preferences tests
4. Run tests and verify ≥80% coverage

### Phase 5: Verification (30 minutes)
```bash
pytest tests/integration/api/test_podcast_wizard_api.py -v
pytest tests/integration/api/test_rss_sources_api.py -v
pytest tests/integration/api/test_user_profile_api.py -v
pytest tests/integration/api/ --cov=app/api/v1 --cov-report=term-missing
```

---

## Acceptance Criteria (MUST ALL BE TRUE)

### Per-File Requirements
- [ ] ≥90% coverage for podcast_wizard.py (critical user journey)
- [ ] ≥80% coverage for rss_sources.py
- [ ] ≥80% coverage for user_profile.py
- [ ] All HTTP methods tested
- [ ] Authentication tests (401 when not authenticated)
- [ ] Authorization tests (users can only access their own data)
- [ ] Input validation tests
- [ ] File upload tests (podcast wizard)
- [ ] Image validation tests (type, size, dimensions)

### Module-Wide Requirements
- [ ] ALL 3 test files created
- [ ] ~50 integration tests implemented
- [ ] Complete podcast creation workflow tested end-to-end
- [ ] Cover image upload validation tested thoroughly
- [ ] ALL tests pass
- [ ] ZERO failing tests
- [ ] User data properly isolated (users can't see others' data)

---

## Verification Commands

```bash
# Run user API tests
pytest tests/integration/api/test_podcast_wizard_api.py -v
pytest tests/integration/api/test_rss_sources_api.py -v
pytest tests/integration/api/test_user_profile_api.py -v

# Check coverage
pytest tests/integration/api/ \
  --cov=app/api/v1/podcast_wizard \
  --cov=app/api/v1/rss_sources \
  --cov=app/api/v1/user_profile \
  --cov-report=term-missing

# Expected:
# app/api/v1/podcast_wizard.py    65     6   90.77%  ✅
# app/api/v1/rss_sources.py       43     8   81.40%  ✅
# app/api/v1/user_profile.py      52     9   82.69%  ✅
```

---

## References

- **Design Document:** `docs/design/DD-F010-API-User-Endpoints-TDD.md` (MUST READ)
- **Source Code:** `backend/app/api/v1/podcast_wizard.py`, `rss_sources.py`, `user_profile.py`
- **Podcast Wizard Spec:** `docs/design/DD-F004-Podcast-Wizard.md`
- **Cover Image Service:** `backend/app/services/cover_image_service.py`

---

## Success Criteria

**Task is ONLY complete when:**
1. ✅ All 3 test files exist
2. ✅ ~50 integration tests implemented
3. ✅ Coverage ≥90% for podcast_wizard.py
4. ✅ Coverage ≥80% for rss_sources.py and user_profile.py
5. ✅ Complete podcast workflow test passes
6. ✅ All file upload validation tests pass
7. ✅ ALL tests pass

**DO NOT mark this task as complete until ALL criteria above are met.**

---

**Estimated Time:** 5-7 hours
**Priority:** CRITICAL
**Impact:** 55% → 60% overall coverage (+5%)
