# Implementation Prompt: Episode Management API (DD-12)

**For AI Developer**

You are tasked with implementing the **Episode Management API** as specified in `docs/design/DD-12-Episode-Management-API.md`.

---

## Your Assignment

Implement a complete, production-ready episode management system that:

1. Lists episodes with **filtering** (status, date range) and **pagination**
2. Provides **detailed episode views** with segments, topics, and articles
3. Triggers **asynchronous episode generation** for podcasts
4. Polls **generation status** with progress tracking
5. Retries **failed episodes** with regeneration logic
6. Deletes episodes with **proper cleanup** (cascading)
7. Generates **secure audio download URLs** (presigned S3)
8. Enforces **podcast ownership** validation (via DD-11)

**Time Estimate**: 20 hours

---

## Required Reading (IN ORDER)

You MUST read these documents before starting implementation:

1. **`docs/prompts/QUICK-START.md`** - TDD methodology, quality standards, workflow
2. **`CLAUDE.md`** - Project philosophy, AI-first development, quality gates
3. **`docs/db_datamodel.md`** - Database schema (lines 75-142 for episodes/segments)
4. **`docs/design/DD-06-Episode-State-Article-Selection.md`** - Episode state machine (reference)
5. **`docs/design/DD-11-Podcast-Management-API.md`** - Podcast ownership (reference)
6. **`docs/design/DD-12-Episode-Management-API.md`** - Complete design specification (THIS IS YOUR BLUEPRINT)

**IMPORTANT**: The design document contains all the details you need. Read it thoroughly.

---

## Phase 1: Dependencies (30 minutes)

### Install Required Packages

```bash
# Add to pyproject.toml if not present
poetry add boto3  # For S3 presigned URLs
```

### Verify Database Schema

```bash
# Confirm episodes table exists
psql -d podforger -c "\d episodes"

# Confirm episode_segments table exists
psql -d podforger -c "\d episode_segments"

# Confirm episode_topics table exists
psql -d podforger -c "\d episode_topics"

# Confirm episode_articles table exists
psql -d podforger -c "\d episode_articles"
```

**Expected Output**: Should show tables with proper relationships and CASCADE DELETE.

**No migrations needed** - schema already exists.

---

## Phase 2: TDD - Write Tests FIRST (6 hours)

**CRITICAL**: Write ALL 43 tests BEFORE implementing any services or endpoints.

### Unit Tests: EpisodeService (12 tests)

**File**: `tests/unit/test_episode_service.py`

**Test List**:
1. `test_list_episodes_default_pagination` - List episodes with default pagination (20 per page)
2. `test_filter_episodes_by_status` - Filter by status (pending, completed, failed)
3. `test_filter_episodes_by_date_range` - Filter by creation date range
4. `test_get_episode_detail_full` - Get episode with segments, topics, articles
5. `test_trigger_episode_generation` - Create episode and trigger async generation
6. `test_episode_number_auto_increment` - Auto-increment episode number per podcast
7. `test_get_episode_status` - Get status with progress tracking
8. `test_retry_failed_episode` - Reset failed episode to pending
9. `test_cannot_retry_completed_episode` - Error when retrying non-failed episode
10. `test_delete_episode` - Delete episode with cascade to segments
11. `test_calculate_episode_statistics` - Calculate cost, duration, segment count
12. `test_get_next_episode_number` - Get next episode number for podcast

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_episode_service.py -v
```

### Unit Tests: AudioFileService (5 tests)

**File**: `tests/unit/test_audio_file_service.py`

**Test List**:
1. `test_generate_episode_audio_url` - Generate presigned S3 URL for episode
2. `test_generate_segment_audio_url` - Generate presigned S3 URL for segment
3. `test_url_expiration_time` - Verify 24-hour expiration
4. `test_handle_missing_audio_path` - Error for missing audio path
5. `test_parse_s3_path` - Parse S3 bucket and key from path

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_audio_file_service.py -v
```

### Unit Tests: Ownership Validation (6 tests)

**File**: `tests/unit/test_episode_ownership.py`

**Test List**:
1. `test_owner_can_list_episodes` - Owner has access to podcast episodes
2. `test_editor_can_trigger_generation` - Editor can trigger generation
3. `test_viewer_cannot_delete_episodes` - Viewer denied delete access
4. `test_non_owner_cannot_access` - Non-owner denied access
5. `test_role_hierarchy` - Verify owner > editor > viewer
6. `test_validate_episode_podcast` - Validate episode belongs to podcast

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_episode_ownership.py -v
```

### Integration Tests: API Endpoints (8 tests)

**File**: `tests/integration/test_episode_api.py`

**Test List**:
1. `test_list_episodes_endpoint` - GET /api/v1/podcasts/{id}/episodes
2. `test_list_episodes_pagination` - Paginated results
3. `test_get_episode_detail_endpoint` - GET /api/v1/episodes/{id}
4. `test_trigger_episode_generation_endpoint` - POST /api/v1/podcasts/{id}/episodes/generate
5. `test_get_episode_status_endpoint` - GET /api/v1/episodes/{id}/status
6. `test_retry_episode_endpoint` - POST /api/v1/episodes/{id}/retry
7. `test_delete_episode_endpoint` - DELETE /api/v1/episodes/{id}
8. `test_get_audio_download_url_endpoint` - GET /api/v1/episodes/{id}/audio

**Run tests** (they should FAIL):
```bash
pytest tests/integration/test_episode_api.py -v
```

### Security Tests (5 tests)

**File**: `tests/security/test_episode_security.py`

**Test List**:
1. `test_unauthorized_access_denied` - Require JWT authentication
2. `test_cross_podcast_access_denied` - Deny access to other users' podcasts
3. `test_viewer_cannot_trigger_generation` - Viewer denied generation trigger
4. `test_viewer_cannot_delete_episodes` - Viewer denied delete access
5. `test_audio_url_expiration` - Verify 24-hour URL expiration

**Run tests** (they should FAIL):
```bash
pytest tests/security/test_episode_security.py -v
```

### Edge Case Tests (7 tests - included in unit tests)

- Retry non-failed episode (should fail)
- Delete with cascades (verify orphans removed)
- Pagination boundaries (page 1, last page, empty)
- Role hierarchy (owner > editor > viewer)
- Cross-podcast access (should deny)
- Missing audio path (should raise error)
- Invalid episode ID (should raise error)

### Expected Test Status After Phase 2

```
Total: 43 failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

## Phase 3: Implement EpisodeService (5 hours)

**File**: `backend/services/episode_service.py`

### Implementation Checklist

- [ ] Class: `EpisodeService`
- [ ] Method: `list_episodes()` - List with filtering and pagination
- [ ] Method: `get_episode_detail()` - Get with segments, topics, articles
- [ ] Method: `trigger_episode_generation()` - Create episode and enqueue job
- [ ] Method: `get_episode_status()` - Get status with progress
- [ ] Method: `retry_episode()` - Reset failed episode to pending
- [ ] Method: `delete_episode()` - Delete with cascades
- [ ] Method: `calculate_episode_statistics()` - Calculate stats from segments
- [ ] Method: `get_next_episode_number()` - Get next number for podcast
- [ ] Method: `check_podcast_access()` - Verify user has podcast access
- [ ] Method: `validate_episode_podcast()` - Verify episode belongs to podcast
- [ ] Logging: All operations with structlog
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented

### Key Implementation Examples from Design Document

**List Episodes with Pagination**:
```python
async def list_episodes(
    self,
    podcast_id: int,
    status_filter: Optional[str] = None,
    created_after: Optional[datetime] = None,
    created_before: Optional[datetime] = None,
    page: int = 1,
    per_page: int = 20
) -> Dict:
    # Build query with filters
    query = select(Episode).where(Episode.podcast_id == podcast_id)

    if status_filter:
        query = query.where(Episode.status == status_filter)

    if created_after:
        query = query.where(Episode.created_date >= created_after)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await self.session.execute(count_query)

    # Apply pagination
    query = query.order_by(Episode.created_date.desc())
    query = query.limit(per_page).offset((page - 1) * per_page)

    # Execute
    result = await self.session.execute(query)
    episodes = result.scalars().all()

    return {
        "total": total.scalar(),
        "page": page,
        "per_page": per_page,
        "items": [self._episode_to_dict(ep) for ep in episodes]
    }
```

**Get Episode Status with Progress**:
```python
async def get_episode_status(self, episode_id: int) -> Dict:
    # Load episode
    episode = await self.get_episode(episode_id)

    # Count segments by status
    segments_query = select(
        func.count().label("total"),
        func.sum(
            func.cast(EpisodeSegment.status == "completed", Integer)
        ).label("completed")
    ).where(EpisodeSegment.episode_id == episode_id)

    segment_stats = await self.session.execute(segments_query)
    stats = segment_stats.one()

    total_segments = stats.total or 0
    completed_segments = stats.completed or 0

    progress_percent = 0
    if total_segments > 0:
        progress_percent = int((completed_segments / total_segments) * 100)

    return {
        "episode_id": episode.episode_id,
        "status": episode.status,
        "total_segments": total_segments,
        "completed_segments": completed_segments,
        "progress_percent": progress_percent,
        "current_cost_usd": float(episode.total_cost_usd)
    }
```

**Ownership Validation** (from DD-11):
```python
async def check_podcast_access(
    self,
    user_id: int,
    podcast_id: int,
    required_role: str = "viewer"
) -> bool:
    # Load user_podcast relationship
    query = select(UserPodcast).where(
        and_(
            UserPodcast.user_id == user_id,
            UserPodcast.podcast_id == podcast_id
        )
    )
    user_podcast = await self.session.execute(query)
    up = user_podcast.scalar_one_or_none()

    if not up:
        return False

    # Check role hierarchy
    role_hierarchy = {"owner": 3, "editor": 2, "viewer": 1}
    user_level = role_hierarchy.get(up.role, 0)
    required_level = role_hierarchy.get(required_role, 0)

    return user_level >= required_level
```

### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_episode_service.py -v
pytest tests/unit/test_episode_ownership.py -v
```

**Expected Output**:
```
Total: 18 passed, 0 failed  # 12 service tests + 6 ownership tests
```

---

## Phase 4: Implement AudioFileService (1 hour)

**File**: `backend/services/audio_file_service.py`

### Implementation Checklist

- [ ] Class: `AudioFileService`
- [ ] Method: `generate_download_url()` - Generate presigned S3 URL
- [ ] Method: `parse_s3_path()` - Parse bucket and key from S3 path
- [ ] Configuration: S3 bucket, prefix, URL expiration (24 hours)
- [ ] Error handling: boto3 ClientError
- [ ] Logging: URL generation events
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented

### Implementation Example

```python
import boto3
from botocore.exceptions import ClientError
from typing import Tuple
import structlog

logger = structlog.get_logger()

class AudioFileService:
    """Service for managing audio file downloads."""

    def __init__(
        self,
        s3_bucket: str,
        s3_prefix: str = "episodes/",
        url_expiration_hours: int = 24
    ):
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.url_expiration_seconds = url_expiration_hours * 3600
        self.s3_client = boto3.client("s3")

    def generate_download_url(self, audio_file_path: str) -> str:
        """
        Generate presigned S3 URL for audio file download.

        Args:
            audio_file_path: S3 path (s3://bucket/key)

        Returns:
            Presigned URL (expires after configured hours)

        Raises:
            ValueError: If audio_file_path is None or invalid
            ClientError: If S3 operation fails
        """
        if not audio_file_path:
            raise ValueError("Audio file path is required")

        # Parse S3 path
        bucket, key = self.parse_s3_path(audio_file_path)

        # Generate presigned URL
        try:
            url = self.s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=self.url_expiration_seconds
            )

            logger.info(
                "audio_download_url_generated",
                audio_path=audio_file_path,
                expiration_hours=self.url_expiration_seconds // 3600
            )

            return url

        except ClientError as e:
            logger.error(
                "failed_to_generate_download_url",
                audio_path=audio_file_path,
                error=str(e)
            )
            raise

    def parse_s3_path(self, s3_path: str) -> Tuple[str, str]:
        """
        Parse S3 path into bucket and key.

        Args:
            s3_path: S3 path (s3://bucket/key)

        Returns:
            (bucket, key) tuple

        Raises:
            ValueError: If path format is invalid
        """
        if not s3_path.startswith("s3://"):
            raise ValueError(f"Invalid S3 path format: {s3_path}")

        # Remove s3:// prefix
        path = s3_path[5:]

        # Split into bucket and key
        parts = path.split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 path format: {s3_path}")

        bucket, key = parts
        return bucket, key
```

### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_audio_file_service.py -v
```

**Expected Output**:
```
Total: 5 passed, 0 failed
```

---

## Phase 5: Implement Pydantic Models (1 hour)

**File**: `backend/schemas/episode.py`

### Models to Implement

- [ ] `EpisodeListRequest` - Query parameters for listing episodes
- [ ] `EpisodeResponse` - Response model for single episode
- [ ] `EpisodeListResponse` - Response model for episode list
- [ ] `SegmentResponse` - Response model for episode segment
- [ ] `TopicResponse` - Response model for episode topic
- [ ] `ArticleResponse` - Response model for episode article
- [ ] `EpisodeDetailResponse` - Response model for episode detail (with relationships)
- [ ] `EpisodeStatusResponse` - Response model for generation status
- [ ] `AudioDownloadResponse` - Response model for audio download URL
- [ ] Field validation with Pydantic

### Example from Design Document

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class EpisodeResponse(BaseModel):
    episode_id: int
    podcast_id: int
    episode_number: int
    title: Optional[str]
    description: Optional[str]
    status: str
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[int]
    audio_file_size_bytes: Optional[int]
    total_cost_usd: float
    created_date: datetime
    completed_date: Optional[datetime]
    published_date: Optional[datetime]
    updated_at: datetime

class EpisodeDetailResponse(EpisodeResponse):
    segments: List[SegmentResponse]
    topics: List[TopicResponse]
    articles: List[ArticleResponse]

class EpisodeStatusResponse(BaseModel):
    episode_id: int
    status: str
    total_segments: int
    completed_segments: int
    progress_percent: int
    current_cost_usd: float
    created_date: datetime
    updated_at: datetime
```

---

## Phase 6: Implement API Endpoints (4 hours)

**File**: `backend/api/routes/episodes.py`

### Endpoints to Implement

- [ ] `GET /api/v1/podcasts/{podcast_id}/episodes` - List episodes
- [ ] `GET /api/v1/episodes/{episode_id}` - Get episode detail
- [ ] `POST /api/v1/podcasts/{podcast_id}/episodes/generate` - Trigger generation
- [ ] `GET /api/v1/episodes/{episode_id}/status` - Get generation status
- [ ] `POST /api/v1/episodes/{episode_id}/retry` - Retry failed episode
- [ ] `DELETE /api/v1/episodes/{episode_id}` - Delete episode
- [ ] `GET /api/v1/episodes/{episode_id}/audio` - Get episode audio download URL
- [ ] `GET /api/v1/episodes/segments/{segment_id}/audio` - Get segment audio download URL

### Security Requirements

**All endpoints require**:
- JWT authentication
- Podcast ownership validation

**Role Requirements**:
- List/view episodes: viewer, editor, or owner
- Trigger generation: editor or owner
- Retry episode: editor or owner
- Delete episode: editor or owner
- Download audio: viewer, editor, or owner

**Ownership Check Example**:
```python
@router.get("/api/v1/podcasts/{podcast_id}/episodes")
async def list_episodes(
    podcast_id: int,
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    service = EpisodeService(session)

    # Validate ownership
    has_access = await service.check_podcast_access(
        user_id=current_user.user_id,
        podcast_id=podcast_id,
        required_role="viewer"
    )

    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied to podcast")

    # List episodes
    result = await service.list_episodes(
        podcast_id=podcast_id,
        status_filter=status,
        page=page,
        per_page=per_page
    )

    return result
```

### Run Integration Tests (should PASS now)

```bash
pytest tests/integration/test_episode_api.py -v
```

**Expected Output**:
```
Total: 8 passed, 0 failed
```

---

## Phase 7: Security Implementation (1 hour)

### Security Checklist

- [ ] JWT authentication on all endpoints
- [ ] Podcast ownership validation before all operations
- [ ] Role hierarchy enforcement (owner > editor > viewer)
- [ ] Cross-podcast access prevention
- [ ] Audio URL expiration (24 hours)
- [ ] S3 bucket security (private, presigned URLs only)
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (SQLAlchemy ORM only)
- [ ] No sensitive data in logs

### Run Security Tests (should PASS now)

```bash
pytest tests/security/test_episode_security.py -v
```

**Expected Output**:
```
Total: 5 passed, 0 failed
```

---

## Phase 8: Observability (1 hour)

### Metrics to Implement

**File**: `backend/metrics/episode_metrics.py`

```python
from prometheus_client import Counter, Gauge, Histogram

# Episode generation metrics
episode_generation_total = Counter(
    "episode_generation_total",
    "Total episode generation attempts",
    ["podcast_id", "status"]
)

episode_generation_duration_seconds = Histogram(
    "episode_generation_duration_seconds",
    "Episode generation duration in seconds",
    ["podcast_id"]
)

episodes_in_progress = Gauge(
    "episodes_in_progress",
    "Number of episodes currently generating",
    ["podcast_id"]
)

episode_generation_cost_usd = Counter(
    "episode_generation_cost_usd",
    "Total episode generation cost in USD",
    ["podcast_id"]
)

# Episode API metrics
episode_api_requests_total = Counter(
    "episode_api_requests_total",
    "Total episode API requests",
    ["endpoint", "method", "status_code"]
)

episode_api_response_time_seconds = Histogram(
    "episode_api_response_time_seconds",
    "Episode API response time in seconds",
    ["endpoint", "method"]
)

# Audio download metrics
audio_download_url_requests_total = Counter(
    "audio_download_url_requests_total",
    "Total audio download URL requests",
    ["resource_type"]  # episode, segment
)
```

### Logging to Implement

```python
logger.info(
    "episodes_listed",
    podcast_id=podcast_id,
    total=total,
    page=page,
    per_page=per_page,
    status_filter=status_filter,
    user_id=user_id
)

logger.info(
    "episode_generation_triggered",
    episode_id=episode_id,
    podcast_id=podcast_id,
    episode_number=episode_number,
    user_id=user_id
)

logger.info(
    "episode_deleted",
    episode_id=episode_id,
    podcast_id=podcast_id,
    user_id=user_id
)
```

---

## Phase 9: Testing & Validation (1.5 hours)

### Run Full Test Suite

```bash
# All tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected output:
# Total: 43 passed, 0 failed
# Coverage: 80%+ for backend/services/episode_service.py
# Coverage: 80%+ for backend/services/audio_file_service.py
# Coverage: 80%+ for backend/api/routes/episodes.py
```

### Verify Coverage

```bash
pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html
```

### Manual Testing

```bash
# Start development server
uvicorn backend.main:app --reload

# Obtain JWT token for user with podcast

# Trigger episode generation
curl -X POST http://localhost:8000/api/v1/podcasts/1/episodes/generate \
  -H "Authorization: Bearer <token>"

# Expected response: 202 Accepted with episode details

# Get episode status
curl -X GET http://localhost:8000/api/v1/episodes/1/status \
  -H "Authorization: Bearer <token>"

# Expected response: 200 OK with status and progress
```

---

## Phase 10: Code Review & Quality (30 minutes)

### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have docstrings
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] Consistent naming (snake_case for Python)

**Testing**:
- [ ] 80%+ test coverage verified
- [ ] All 43 tests passing
- [ ] No skipped tests
- [ ] Edge cases covered

**Security**:
- [ ] JWT authentication enforced
- [ ] Ownership validation enforced
- [ ] Cross-podcast access denied
- [ ] Audio URLs expire after 24 hours

**Observability**:
- [ ] Prometheus metrics implemented
- [ ] Structured logging implemented
- [ ] All operations logged

### Run Linting

```bash
ruff check backend/
black --check backend/
mypy backend/
```

**Fix all issues before proceeding.**

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ 8 API endpoints implemented and working
- ✅ EpisodeService with 11 methods implemented
- ✅ AudioFileService with S3 presigned URLs
- ✅ Episode listing with filtering and pagination
- ✅ Episode detail with segments, topics, articles
- ✅ Async episode generation triggering
- ✅ Status polling with progress tracking
- ✅ Failed episode retry logic
- ✅ Episode deletion with cascades
- ✅ Audio download URLs (24-hour expiration)

**Testing**:
- ✅ 43 tests passing (12 episode + 5 audio + 6 ownership + 8 integration + 5 security + 7 edge cases)
- ✅ 80%+ test coverage verified
- ✅ No skipped tests
- ✅ Edge cases covered

**Security**:
- ✅ JWT authentication working
- ✅ Podcast ownership validation working
- ✅ Cross-podcast access denied
- ✅ Audio URLs expire after 24 hours

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ Prometheus metrics implemented

**Documentation**:
- ✅ API endpoints documented (OpenAPI auto-generated)
- ✅ Service methods documented (docstrings)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation
2. **Don't forget ownership**: Always validate podcast access before operations
3. **Don't skip cascades**: Episode deletion must cascade to segments, topics, articles
4. **Don't expose S3 directly**: Use presigned URLs only
5. **Don't allow URL expiration >24 hours**: Security requirement
6. **Don't use raw SQL**: Use SQLAlchemy ORM only
7. **Don't skip retry validation**: Only failed episodes can be retried
8. **Don't forget pagination**: Default 20 per page, max 100

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Dependencies | 0.5h |
| 2 | TDD - Write Tests FIRST | 6h |
| 3 | Implement EpisodeService | 5h |
| 4 | Implement AudioFileService | 1h |
| 5 | Implement Pydantic Models | 1h |
| 6 | Implement API Endpoints | 4h |
| 7 | Security Implementation | 1h |
| 8 | Observability | 1h |
| 9 | Testing & Validation | 1.5h |
| 10 | Code Review & Quality | 0.5h |
| **Total** | | **20h** |

---

## References

- **Design Document**: `docs/design/DD-12-Episode-Management-API.md` (complete specification)
- **Database Schema**: `docs/db_datamodel.md` (lines 75-142)
- **Episode State Machine**: `docs/design/DD-06-Episode-State-Article-Selection.md`
- **Podcast Ownership**: `docs/design/DD-11-Podcast-Management-API.md`
- **TDD Methodology**: `CLAUDE.md` + `docs/prompts/QUICK-START.md`

---

**Remember**: Quality over speed. A well-tested, properly implemented feature is worth more than a rushed, broken one.

Good luck! 🚀
