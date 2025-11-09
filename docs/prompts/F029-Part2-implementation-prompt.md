# Implementation Prompt: F029-Part2 - Direct Share Links (Public Episode API & Player Metadata)

**Feature ID**: F029-Part2
**Design Document**: `docs/design/F029-Part2-Public-API-Metadata.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Direct Share Links for Episodes - Part 2: Public Episode API & Player Metadata
**Design Document**: `docs/design/F029-Part2-Public-API-Metadata.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F029-Part2-Public-API-Metadata.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/design/F029-Part1-Share-Links-Database.md` (Part 1 dependency)
- [ ] `docs/api-design.md` (existing public endpoints)

**Verify Understanding**:
- What is Part 2 trying to achieve?
  - Create public API endpoints for unauthenticated access to shared episodes
  - Generate Open Graph and Twitter Card metadata for social media rich previews
  - Stream episode audio files with range request support
  - Configure CORS for iframe embedding
- What modules are affected?
  - Backend (Services, API, CORS configuration)
- What are the acceptance criteria?
  - Public can access shared episodes by token (no authentication)
  - Metadata endpoint returns OG and Twitter Card tags
  - Audio streaming supports seeking (range requests)
  - Disabled shares return 404
  - 85%+ test coverage
- What are the critical verification points?
  - Part 1 MUST be complete (share_token field exists)
  - API endpoints are public (no authentication)
  - Share view count increments atomically
  - Metadata requests do NOT increment view count
  - docs/api-design.md updated

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```python
# Example: Write test BEFORE implementation
async def test_get_shared_episode_success(test_client, sample_episode_with_share):
    """Test getting shared episode by token without authentication"""
    # Arrange
    share_token = sample_episode_with_share.share_token
    sample_episode_with_share.share_enabled = True

    # Act
    response = await test_client.get(f"/api/v1/public/episodes/share/{share_token}")

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["episode_id"] == sample_episode_with_share.episode_id
    assert data["title"] == sample_episode_with_share.title
    assert "podcast" in data
    assert "casters" in data
    assert data["share_view_count"] > 0  # Incremented
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tests/integration/api/test_public_episode_sharing_api.py -v`
- Verify test fails with expected error (e.g., 404 Not Found)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```python
# Minimal implementation to make test pass
@router.get("/public/episodes/share/{share_token}")
async def get_shared_episode(
    share_token: str,
    db: AsyncSession = Depends(get_db)
):
    service = ShareLinkService(db)
    episode = await service.get_episode_by_share_token(share_token)

    if not episode or not episode.share_enabled:
        raise HTTPException(404, "Shared episode not found or sharing has been disabled")

    # Increment view count
    await service.track_share_view(share_token)

    # Return episode data
    return {
        "episode_id": episode.episode_id,
        "title": episode.title,
        "description": episode.description,
        "podcast": {
            "podcast_id": episode.podcast.podcast_id,
            "title": episode.podcast.title,
            "description": episode.podcast.description,
            "cover_image_url": f"https://podforger.com/api/v1/podcasts/{episode.podcast.podcast_id}/cover"
        },
        "audio_file_url": f"https://podforger.com/api/v1/public/episodes/share/{share_token}/audio",
        "duration_seconds": episode.duration_seconds,
        "published_at": episode.published_at,
        "casters": [...],
        "share_view_count": episode.share_view_count
    }
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tests/integration/api/test_public_episode_sharing_api.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```python
# Refactored implementation with validation, error handling, logging
import structlog
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/api/v1", tags=["public_episodes"])

@router.get("/public/episodes/share/{share_token}", response_model=PublicEpisodeResponse)
async def get_shared_episode(
    share_token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get shared episode details by share token (public access, no authentication).

    Increments share view count atomically on each access.
    Returns 404 if episode not found or sharing disabled.

    Args:
        share_token: Unique share token (UUID4 format)
        db: Database session

    Returns:
        PublicEpisodeResponse with episode, podcast, and casters

    Raises:
        HTTPException(404): Token invalid, episode not found, or sharing disabled
    """
    # Validate token format
    validate_share_token(share_token)

    logger.info("Public episode access", share_token=share_token)

    # Get episode via ShareLinkService (from Part 1)
    service = ShareLinkService(db)
    episode = await service.get_episode_by_share_token(share_token)

    if not episode or not episode.share_enabled:
        logger.warning("Shared episode not found or disabled", share_token=share_token)
        raise HTTPException(
            status_code=404,
            detail="Shared episode not found or sharing has been disabled"
        )

    # Track view atomically
    await service.track_share_view(share_token)

    # Build response with eager-loaded data
    return _build_public_episode_response(episode, share_token)
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract helper functions, reduce duplication
- Add documentation and logging

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

**NOT APPLICABLE** - Part 2 uses the database schema from Part 1 (no new migrations).

**VERIFICATION**:
- [ ] Verify Part 1 migration already applied: `alembic current`
- [ ] Verify episodes table has share_token field: `psql -c "\d episodes"`

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Document endpoints in `docs/api-design.md` BEFORE coding
- [ ] Ensure Backend URL exactly matches frontend URL patterns
  - Backend: `/api/v1/public/episodes/share/{share_token}`
  - Frontend (Part 3): `/api/v1/public/episodes/share/{share_token}`
- [ ] Use consistent path parameters: `{share_token}` (string, UUID4)
- [ ] Document request/response schemas
- [ ] Document NO authentication required (public endpoints)
- [ ] Add examples of requests/responses

**Endpoints to Document**:
1. `GET /api/v1/public/episodes/share/{share_token}` - Get shared episode
2. `GET /api/v1/public/episodes/share/{share_token}/metadata` - Get OG/Twitter metadata
3. `GET /api/v1/public/episodes/share/{share_token}/audio` - Stream audio file

**VERIFICATION**:
```bash
# Verify endpoints exist in backend
rg "@router\.get.*public.*episodes.*share" backend/app/api/

# Verify documentation updated
git diff docs/api-design.md
```

---

#### 3.3 Service Implementation Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create OpenGraphService: `backend/app/services/opengraph_service.py`
- [ ] Implement `generate_og_tags(episode, share_url) -> dict[str, str]`
- [ ] Implement `generate_twitter_card_tags(episode, share_url) -> dict[str, str]`
- [ ] Implement `_escape_html_entities(text) -> str` (XSS prevention)
- [ ] Implement `_truncate_description(desc, max_len) -> str`
- [ ] Use ShareLinkService from Part 1 (get_episode_by_share_token, track_share_view)

**OpenGraphService Template**:
```python
class OpenGraphService:
    """Generate Open Graph and Twitter Card metadata for episodes"""

    def generate_og_tags(self, episode: Episode, share_url: str) -> dict[str, str]:
        """Generate Open Graph meta tags"""
        return {
            "og:type": "music.song",
            "og:title": self._escape_html_entities(episode.title),
            "og:description": self._truncate_description(episode.description, 300),
            "og:url": share_url,
            "og:image": f"https://podforger.com/api/v1/podcasts/{episode.podcast.podcast_id}/cover",
            "og:image:width": "1200",
            "og:image:height": "630",
            "og:site_name": "PodForger",
            "og:audio": f"https://podforger.com/api/v1/public/episodes/share/{episode.share_token}/audio",
            "og:audio:type": "audio/mpeg"
        }
```

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Write 8+ unit tests for OpenGraphService
- [ ] Write 15+ integration tests for public API endpoints
- [ ] Test happy path (valid token, episode returned)
- [ ] Test error cases (invalid token, disabled share)
- [ ] Test edge cases (metadata doesn't increment views, concurrent access)
- [ ] Test NO authentication required (public access)
- [ ] No skipped tests

**VERIFICATION**:
```bash
# Run tests with coverage
cd backend
pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term-missing --cov-report=html

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Use parameterized queries (SQLAlchemy ORM, no raw SQL)
- [ ] Validate share_token is valid UUID4 format
- [ ] Escape HTML entities in metadata (XSS prevention)
- [ ] Disabled shares (share_enabled=FALSE) return 404 (not 403)
- [ ] Invalid tokens return 404 (not detailed error)
- [ ] No SQL injection (all queries via ShareLinkService ORM)
- [ ] No hardcoded secrets or URLs (use config)
- [ ] Run security scan: `bandit -r backend/app/services/opengraph_service.py backend/app/api/v1/public/`

**Example Secure Code**:
```python
import re
from html import escape

# GOOD: UUID4 validation
UUID4_PATTERN = re.compile(
    r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$',
    re.IGNORECASE
)

def validate_share_token(share_token: str) -> str:
    if not UUID4_PATTERN.match(share_token):
        raise HTTPException(404, "Invalid share token format")
    return share_token

# GOOD: HTML entity escaping (XSS prevention)
def _escape_html_entities(text: str) -> str:
    return escape(text, quote=True)
```

---

#### 3.6 CORS Configuration Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Update `backend/app/core/cors.py` to allow iframe embedding
- [ ] Add `/api/v1/public/episodes/share/*` to CORS whitelist
- [ ] Allow GET requests from all origins for public endpoints
- [ ] Set appropriate headers: `Access-Control-Allow-Origin: *`

**CORS Configuration Example**:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for public endpoints
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Verify Part 1 Complete
```bash
# Check Part 1 migration applied
cd backend
alembic current

# Check episodes table has share_token field
psql -U postgres -d podforger -c "\d episodes"
# Should see: share_token, share_enabled, share_created_at, share_view_count, share_last_accessed_at
```

#### Step 2: Create Feature Branch
```bash
git checkout main
git pull origin main
git checkout -b feature/F029-Part2-public-api-metadata
```

#### Step 3: Create Pydantic Schemas
```bash
# Create backend/app/schemas/public_episode_sharing.py

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class PublicPodcastInfo(BaseModel):
    """Podcast info in public episode response"""
    podcast_id: int
    title: str
    description: str
    cover_image_url: str

class PublicCasterInfo(BaseModel):
    """Caster info in public episode response"""
    caster_id: int
    name: str
    role: str  # "host" or "guest"
    avatar_url: Optional[str]

class PublicEpisodeResponse(BaseModel):
    """Response schema for public shared episode"""
    episode_id: int
    title: str
    description: str
    podcast: PublicPodcastInfo
    audio_file_url: str
    duration_seconds: int
    published_at: datetime
    casters: List[PublicCasterInfo]
    share_view_count: int
    share_created_at: datetime

class ShareMetadataResponse(BaseModel):
    """Response schema for share metadata"""
    open_graph: dict[str, str]
    twitter_card: dict[str, str]
    canonical_url: str
```

#### Step 4: Write Unit Tests (RED Phase)
```bash
# Create test file: backend/tests/unit/services/test_opengraph_service.py
# Write 8+ test cases (see design doc Section 5.1)
# Run tests: pytest tests/unit/services/test_opengraph_service.py -v
# Verify tests FAIL (service doesn't exist yet)
```

#### Step 5: Write OpenGraphService (GREEN Phase)
```bash
# Create backend/app/services/opengraph_service.py
# Implement all methods (see design doc Section 8.1)
# Run tests: pytest tests/unit/services/test_opengraph_service.py -v
# Verify tests PASS
```

#### Step 6: Write Integration Tests (RED Phase)
```bash
# Create test file: backend/tests/integration/api/test_public_episode_sharing_api.py
# Write 15+ test cases (see design doc Section 5.2)
# Run tests: pytest tests/integration/api/test_public_episode_sharing_api.py -v
# Verify tests FAIL (endpoints don't exist yet)
```

#### Step 7: Add Public API Endpoints (GREEN Phase)
```bash
# Create backend/app/api/v1/public/episodes.py
# Add 3 new endpoints:
#   - GET /api/v1/public/episodes/share/{share_token}
#   - GET /api/v1/public/episodes/share/{share_token}/metadata
#   - GET /api/v1/public/episodes/share/{share_token}/audio
# Run tests: pytest tests/integration/api/test_public_episode_sharing_api.py -v
# Verify tests PASS
```

#### Step 8: Update CORS Configuration
```bash
# Edit backend/app/core/cors.py
# Add CORS support for public endpoints
# Allow iframe embedding
```

#### Step 9: Refactor (BLUE Phase)
- Improve code structure
- Add error handling
- Add logging (structlog)
- Extract helper functions
- Add documentation (docstrings)
- Run tests again: `pytest -v`
- Verify tests still PASS

#### Step 10: Verify Coverage
```bash
pytest --cov=app/services/opengraph_service --cov=app/api/v1/public --cov-report=term-missing
# Must show ≥ 85% coverage
```

#### Step 11: Run Linting & Type Checking
```bash
ruff check backend/app/services/opengraph_service.py backend/app/api/v1/public/
mypy backend/app/services/opengraph_service.py backend/app/api/v1/public/
```

#### Step 12: Run Security Scan
```bash
bandit -r backend/app/services/opengraph_service.py backend/app/api/v1/public/
# Must show no HIGH or CRITICAL issues
```

#### Step 13: Update Documentation
- [ ] Update `docs/api-design.md` (add 3 new public endpoints with full documentation)
- [ ] Add section "Public Episode Sharing (F029-Part2)"

#### Step 14: Commit Code
```bash
git add .
git commit -m "Implement F029-Part2: Public Episode API & Player Metadata

- Create public API endpoints for unauthenticated episode access
- Add OpenGraphService for OG and Twitter Card metadata generation
- Add GET /api/v1/public/episodes/share/{token} endpoint
- Add GET /api/v1/public/episodes/share/{token}/metadata endpoint
- Add GET /api/v1/public/episodes/share/{token}/audio endpoint
- Configure CORS for iframe embedding
- Add 8+ unit tests for OpenGraphService (90%+ coverage)
- Add 15+ integration tests for public endpoints
- Update docs/api-design.md with public endpoint documentation

Tests: 23+ tests, 90%+ coverage
Security: Bandit scan clean, HTML entity escaping
Performance: <300ms API response time"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### Python/Backend Standards
- **Type hints required**: All function parameters and return types
- **Async/await**: Use async functions for I/O operations
- **Error handling**: Use try/except, raise specific exceptions
- **Logging**: Use structlog for all logging
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Docstrings**: Google-style docstrings for all public functions

**Example**:
```python
import structlog
from typing import Optional
from html import escape

logger = structlog.get_logger(__name__)

class OpenGraphService:
    """Service for generating Open Graph and Twitter Card metadata"""

    def generate_og_tags(
        self,
        episode: Episode,
        share_url: str
    ) -> dict[str, str]:
        """
        Generate Open Graph meta tags for episode.

        Escapes HTML entities to prevent XSS attacks.
        Truncates description to 300 characters.

        Args:
            episode: Episode object with podcast and casters
            share_url: Full share URL (https://podforger.com/share/{token})

        Returns:
            Dict of Open Graph meta tags (og:type, og:title, etc.)

        Example:
            >>> service = OpenGraphService()
            >>> tags = service.generate_og_tags(episode, "https://podforger.com/share/abc123")
            >>> print(tags["og:type"])
            "music.song"
        """
        logger.info("Generating OG tags", episode_id=episode.episode_id)

        # Implementation
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode URLs (use config: `settings.BASE_URL`)
- Skip HTML entity escaping (XSS vulnerability)
- Return 403 for disabled shares (use 404 to avoid leaking info)
- Increment view count for metadata requests (abuse prevention)
- Create endpoints without documenting in `docs/api-design.md`

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F029-Part2-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- API endpoints added (3 public endpoints)
- Services created (OpenGraphService)
- Test coverage achieved (should be 85%+)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `backend/app/services/opengraph_service.py` (NEW)
   - `backend/app/schemas/public_episode_sharing.py` (NEW)
   - `backend/app/api/v1/public/episodes.py` (NEW - 3 endpoints)
   - `backend/app/core/cors.py` (MODIFIED - CORS config)
   - `backend/tests/unit/services/test_opengraph_service.py` (NEW - 8+ tests)
   - `backend/tests/integration/api/test_public_episode_sharing_api.py` (NEW - 15+ tests)

2. **Documentation Updates**:
   - Updated `docs/api-design.md` (3 new public endpoints)

3. **Implementation Report**:
   - File: `docs/reports/F029-Part2-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output (≥85% coverage)
   - Linting results: `ruff check` output (no errors)
   - Type check: `mypy` output (no errors)
   - Security scan: `bandit` output (no HIGH/CRITICAL)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 23+ tests)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean, HTML entities escaped)
✅ **API endpoints documented** (docs/api-design.md updated)
✅ **Public access works** (no authentication required)
✅ **View count increments atomically**
✅ **Metadata requests don't increment view count**
✅ **CORS configured for iframe embedding**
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

**Your Task**: Implement F029-Part2 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (23+ tests)
- ✅ Public API endpoints (no authentication)
- ✅ OpenGraphService (OG + Twitter Card metadata)
- ✅ HTML entity escaping (XSS prevention)
- ✅ CORS configuration (iframe embedding)
- ✅ API documentation (docs/api-design.md)
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
