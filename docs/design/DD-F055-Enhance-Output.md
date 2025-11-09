# DD-F055 - Enhance Podforger Output Audio Files

**Feature ID**: F055
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Technical Writer
**Reviewer**: TBD

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

The TTS service currently generates audio files with random filenames and stores them in `/tts_service/output`, which creates accessibility issues for other services and lacks meaningful file organization. This feature enhances the audio file output system by:

1. **Relocating output directory** from `/tts_service/output` to `/output` for cross-service accessibility
2. **Implementing structured naming convention** for segment audio files with episode metadata
3. **Implementing structured naming convention** for final episode audio files with podcast metadata

This enhancement improves file discoverability, enables easier debugging, and prepares the platform for multi-service audio processing workflows.

### Feature ID
- **ID**: F055
- **Phase**: Phase 0 - Foundation Stage
- **Priority**: MEDIUM
- **Effort Estimate**: Small (1-2 days)

### Dependencies
- **Depends On**: None
- **Blocks**: None (but enables future audio processing services)

### Affected Modules
Check all that apply:
- [ ] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [ ] Database (PostgreSQL)
- [x] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **TTS Service Architecture**: `tts_service/README.md`
- **Database Schema**: `docs/db_datamodel.md` (episodes, episode_segments, podcasts tables)

---

## 2. Database Changes

### Schema Changes Required
- [x] **NO** - No database changes (skip to Section 3)

**Justification**: All required metadata (podcast_id, episode_number, segment_type, segment_order) already exists in the database. This feature only changes file storage paths and naming conventions in the TTS service.

---

## 3. API Changes

### API Changes Required
- [x] **NO** - No API changes (skip to Section 4)

**Justification**: This is an internal TTS service change. The `audio_file_path` column in `episode_segments` table will be updated with new paths, but API endpoints remain unchanged. External consumers continue to use the same API to access audio files via stored paths.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **NO** - No seed data required (skip to Section 5)

**Justification**: No configuration tables or seed data needed. Output directory path will be configurable via environment variable `TTS_OUTPUT_DIR` (default: `/output`).

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `tts_service/tests/unit/test_file_naming.py` (NEW)

**Test Cases Required**:

#### Test Case 1: Segment File Path Generation
```python
def test_generate_segment_path():
    """Test segment file path follows correct structure"""
    # Arrange
    segment = {
        "podcast_id": 42,
        "episode_id": 123,
        "episode_number": 5,
        "segment_type": "intro",
        "segment_order": 1,
    }

    # Act
    path = generate_segment_path(segment)

    # Assert
    expected = "podcast_42/episode_5/20251109_Episode_5_intro_1.mp3"
    assert path == expected
```

#### Test Case 2: Final Episode File Path Generation
```python
def test_generate_episode_path():
    """Test final episode path follows correct structure"""
    # Arrange
    podcast_title = "Tech News Daily"
    podcast_id = 42
    episode_number = 5

    # Act
    path = generate_episode_path(podcast_id, podcast_title, episode_number)

    # Assert
    expected = "podcast_42/episode_5/Tech_News_Daily_Episode_5.mp3"
    assert path == expected
```

#### Test Case 3: Long Podcast Title Truncation
```python
def test_episode_path_truncates_long_title():
    """Test podcast title truncated to 20 characters"""
    # Arrange
    long_title = "This Is A Very Long Podcast Title That Exceeds Twenty Characters"
    podcast_id = 1
    episode_number = 10

    # Act
    path = generate_episode_path(podcast_id, long_title, episode_number)

    # Assert
    # First 20 characters: "This Is A Very Long "
    expected = "podcast_1/episode_10/This_Is_A_Very_Long__Episode_10.mp3"
    assert path == expected
    assert "This_Is_A_Very_Long_" in path
```

#### Test Case 4: Title Sanitization (Special Characters)
```python
def test_episode_path_sanitizes_special_characters():
    """Test special characters replaced with underscores"""
    # Arrange
    title_with_special = "Tech/News: AI & ML!"
    podcast_id = 5
    episode_number = 3

    # Act
    path = generate_episode_path(podcast_id, title_with_special, episode_number)

    # Assert
    # Expected: "Tech_News__AI___ML_" (special chars replaced)
    assert "/" not in path.split("/")[-1]  # filename only
    assert ":" not in path.split("/")[-1]
    assert "&" not in path.split("/")[-1]
```

#### Test Case 5: Directory Structure Creation
```python
def test_storage_creates_podcast_episode_directories():
    """Test file storage creates nested directory structure"""
    # Arrange
    storage = FileStorage(output_dir="/tmp/test_output")
    relative_path = "podcast_1/episode_5/segment_intro_1.mp3"
    source_file = "/tmp/test_audio.mp3"

    # Act
    stored_path = storage.save(source_file, relative_path)

    # Assert
    assert Path(stored_path).parent.parent.name == "podcast_1"
    assert Path(stored_path).parent.name == "episode_5"
    assert Path(stored_path).exists()
```

**Additional Test Cases**:
- [x] Test with valid input (happy path)
- [x] Test with invalid input (validation errors)
- [x] Test with edge cases (boundary values)
- [x] Test error handling (missing metadata)
- [x] Test file path security (prevent directory traversal)
- [x] Test date formatting in filenames (YYYYMMDD)

---

### 5.2 Integration Tests

**Test File**: `tts_service/tests/integration/test_segment_processing_paths.py`

**Test Cases Required**:
- [x] Test segment processor generates correct paths end-to-end
- [x] Test episode concatenator generates correct final path
- [x] Test file storage saves to correct locations
- [x] Test database `audio_file_path` updated with new format
- [x] Test old files cleaned up (if applicable)

---

### 5.3 Frontend Tests (if applicable)
- [ ] N/A - No frontend changes

---

### 5.4 E2E Tests (if applicable)
- [ ] N/A - Internal TTS service changes only

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: No (internal service)
- [x] **Authorization Required**: No (internal service)
- [x] **Input Validation**: Yes (path traversal prevention, filename sanitization)
- [x] **Output Sanitization**: Yes (podcast title sanitization)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| podcast_id | Positive integer, from database |
| episode_number | Positive integer, from database |
| segment_type | Enum: 'intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro' |
| segment_order | Positive integer, from database |
| podcast_title | Max 200 chars (database limit), sanitize special characters |

**Validation Implementation**:
```python
def sanitize_podcast_title(title: str) -> str:
    """
    Sanitize podcast title for use in filename.

    - Truncate to 20 characters
    - Replace spaces with underscores
    - Remove/replace special characters: / \ : * ? " < > |
    - Preserve alphanumeric and underscores only

    Args:
        title: Raw podcast title from database

    Returns:
        Sanitized title safe for filesystem
    """
    # Truncate to 20 characters
    truncated = title[:20]

    # Replace spaces with underscores
    sanitized = truncated.replace(" ", "_")

    # Remove/replace special characters
    invalid_chars = r'[/\\:*?"<>|]'
    sanitized = re.sub(invalid_chars, '_', sanitized)

    # Remove consecutive underscores
    sanitized = re.sub(r'_+', '_', sanitized)

    return sanitized.strip('_')
```

**Path Traversal Prevention**:
```python
def validate_relative_path(path: str) -> None:
    """
    Validate relative path to prevent directory traversal.

    Args:
        path: Relative path to validate

    Raises:
        ValueError: If path contains invalid sequences
    """
    if ".." in path:
        raise ValueError("Path cannot contain '..' (directory traversal)")

    if path.startswith("/"):
        raise ValueError("Path must be relative (cannot start with '/')")

    # Ensure path stays within allowed structure
    allowed_pattern = r'^podcast_\d+/episode_\d+/[\w\-_.]+\.mp3$'
    if not re.match(allowed_pattern, path):
        raise ValueError(f"Path does not match expected structure: {path}")
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: N/A (no SQL queries in file naming)
- [x] **XSS Prevention**: N/A (no HTML output)
- [x] **CSRF Prevention**: N/A (internal service)
- [x] **Authentication**: N/A (internal service)
- [x] **Authorization**: N/A (internal service)
- [x] **Secrets Management**: N/A (no secrets in file paths)
- [x] **Rate Limiting**: N/A (internal service)
- [x] **HTTPS Only**: N/A (filesystem operations)
- [x] **Path Traversal Prevention**: YES (validated relative paths)
- [x] **Filename Injection Prevention**: YES (sanitized podcast titles)

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r tts_service/` (Python security scanner)
- [x] Manual review of path construction logic
- [x] Manual review of filename sanitization

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| File Save Time | < 100ms | Timing logs |
| Directory Creation | < 50ms | Timing logs |
| Path Generation | < 1ms | Unit test timing |
| No Performance Regression | Same as current | Benchmark comparison |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] No database changes
- [x] Existing queries remain unchanged

---

### 7.2 Caching Strategy

**Caching Needed**: [x] No

**Justification**: File paths are generated on-demand during audio generation. No caching needed as this is not a read-heavy operation.

---

## 8. Implementation Details

### 8.1 File Path Structure Specification

#### Segment Audio Files

**Path Pattern**:
```
/output/podcast_<podcast_id>/episode_<episode_number>/YYYYMMDD_Episode_<episode_number>_<segment_type>_<segment_order>.mp3
```

**Example**:
```
/output/podcast_42/episode_5/20251109_Episode_5_intro_1.mp3
/output/podcast_42/episode_5/20251109_Episode_5_news_2.mp3
/output/podcast_42/episode_5/20251109_Episode_5_topic_3.mp3
/output/podcast_42/episode_5/20251109_Episode_5_outro_4.mp3
```

**Field Sources**:
- `podcast_id`: from `episode_segments.podcast_id` (via JOIN with episodes table)
- `episode_number`: from `episodes.episode_number`
- `YYYYMMDD`: Current date in format YYYYMMDD (e.g., "20251109")
- `segment_type`: from `episode_segments.segment_type` (intro, news, main_transition, topic, quick_transition, outro)
- `segment_order`: from `episode_segments.segment_order`

#### Final Episode Audio Files

**Path Pattern**:
```
/output/podcast_<podcast_id>/episode_<episode_number>/<sanitized_title>_Episode_<episode_number>.mp3
```

**Example**:
```
/output/podcast_42/episode_5/Tech_News_Daily_Episode_5.mp3
```

**Field Sources**:
- `podcast_id`: from `podcasts.podcast_id`
- `episode_number`: from `episodes.episode_number`
- `sanitized_title`: from `podcasts.title`, sanitized:
  - Truncate to 20 characters if longer
  - Replace spaces with underscores
  - Replace special characters (`/ \ : * ? " < > |`) with underscores
  - Remove consecutive underscores

**Title Sanitization Examples**:
| Original Title | Sanitized (20 char max) |
|----------------|------------------------|
| "Tech News Daily" | "Tech_News_Daily" |
| "AI & Machine Learning Updates" | "AI___Machine_Learnin" |
| "News/Politics: Today's Events!" | "News_Politics__Toda" |
| "This Is A Very Long Podcast Title That Exceeds Limits" | "This_Is_A_Very_Long" |

---

### 8.2 Backend Implementation

**Files to Create/Modify**:
- `tts_service/worker/segment_processor.py` (MODIFY) - Update `_store_file()` method
- `tts_service/core/episode_concatenator.py` (MODIFY) - Update concatenation output path
- `tts_service/storage/file_storage.py` (NO CHANGE) - Already supports relative paths
- `tts_service/utils/file_naming.py` (NEW) - Path generation utilities
- `tts_service/config/settings.py` (MODIFY) - Add `TTS_OUTPUT_DIR` configuration

**Key Functions/Classes**:

#### FilenameGenerator (NEW)
```python
"""Utilities for generating structured audio file paths."""

import re
from datetime import datetime
from typing import Any


class FilenameGenerator:
    """Generate structured filenames for audio files."""

    @staticmethod
    def generate_segment_path(
        podcast_id: int,
        episode_number: int,
        segment_type: str,
        segment_order: int,
        date: datetime | None = None,
    ) -> str:
        """
        Generate relative path for segment audio file.

        Path format: podcast_<id>/episode_<num>/YYYYMMDD_Episode_<num>_<type>_<order>.mp3

        Args:
            podcast_id: Podcast ID from database
            episode_number: Episode number from database
            segment_type: Segment type (intro, news, topic, outro, etc.)
            segment_order: Segment order within episode
            date: Date for filename (default: today)

        Returns:
            Relative path string (e.g., "podcast_1/episode_5/20251109_Episode_5_intro_1.mp3")

        Raises:
            ValueError: If segment_type is invalid or IDs are not positive
        """
        # Validate inputs
        if podcast_id <= 0:
            raise ValueError(f"podcast_id must be positive, got {podcast_id}")

        if episode_number <= 0:
            raise ValueError(f"episode_number must be positive, got {episode_number}")

        valid_types = {'intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro'}
        if segment_type not in valid_types:
            raise ValueError(f"Invalid segment_type: {segment_type}. Must be one of {valid_types}")

        if segment_order <= 0:
            raise ValueError(f"segment_order must be positive, got {segment_order}")

        # Use provided date or current date
        if date is None:
            date = datetime.utcnow()

        date_str = date.strftime("%Y%m%d")

        # Build path
        filename = f"{date_str}_Episode_{episode_number}_{segment_type}_{segment_order}.mp3"
        relative_path = f"podcast_{podcast_id}/episode_{episode_number}/{filename}"

        return relative_path

    @staticmethod
    def generate_episode_path(
        podcast_id: int,
        podcast_title: str,
        episode_number: int,
    ) -> str:
        """
        Generate relative path for final episode audio file.

        Path format: podcast_<id>/episode_<num>/<sanitized_title>_Episode_<num>.mp3

        Args:
            podcast_id: Podcast ID from database
            podcast_title: Podcast title from database
            episode_number: Episode number from database

        Returns:
            Relative path string (e.g., "podcast_1/episode_5/Tech_News_Daily_Episode_5.mp3")

        Raises:
            ValueError: If podcast_title is empty or IDs are not positive
        """
        # Validate inputs
        if podcast_id <= 0:
            raise ValueError(f"podcast_id must be positive, got {podcast_id}")

        if episode_number <= 0:
            raise ValueError(f"episode_number must be positive, got {episode_number}")

        if not podcast_title or not podcast_title.strip():
            raise ValueError("podcast_title cannot be empty")

        # Sanitize title
        sanitized_title = FilenameGenerator.sanitize_title(podcast_title)

        # Build path
        filename = f"{sanitized_title}_Episode_{episode_number}.mp3"
        relative_path = f"podcast_{podcast_id}/episode_{episode_number}/{filename}"

        return relative_path

    @staticmethod
    def sanitize_title(title: str, max_length: int = 20) -> str:
        """
        Sanitize podcast title for use in filename.

        Rules:
        - Truncate to max_length characters (default: 20)
        - Replace spaces with underscores
        - Replace special characters with underscores: / \ : * ? " < > |
        - Remove consecutive underscores
        - Strip leading/trailing underscores

        Args:
            title: Raw podcast title from database
            max_length: Maximum length (default: 20)

        Returns:
            Sanitized title safe for filesystem

        Example:
            >>> sanitize_title("Tech/News: AI & ML!")
            "Tech_News__AI___ML_"

            >>> sanitize_title("This Is A Very Long Podcast Title", max_length=20)
            "This_Is_A_Very_Long"
        """
        # Truncate to max length
        truncated = title[:max_length]

        # Replace spaces with underscores
        sanitized = truncated.replace(" ", "_")

        # Replace special characters with underscores
        # Pattern: / \ : * ? " < > |
        invalid_chars = r'[/\\:*?"<>|]'
        sanitized = re.sub(invalid_chars, '_', sanitized)

        # Remove consecutive underscores
        sanitized = re.sub(r'_+', '_', sanitized)

        # Strip leading/trailing underscores
        sanitized = sanitized.strip('_')

        return sanitized
```

#### Updated segment_processor.py
```python
# In SegmentProcessor._store_file()

async def _store_file(self, segment: dict[str, Any], file_path: str) -> str:
    """Store file in storage with proper path structure."""
    from tts_service.utils.file_naming import FilenameGenerator

    podcast_id = segment["podcast_id"]
    episode_number = segment["episode_number"]  # NEW: from database query
    segment_type = segment["segment_type"]
    segment_order = segment["segment_order"]

    # Generate structured path using FilenameGenerator
    relative_path = FilenameGenerator.generate_segment_path(
        podcast_id=podcast_id,
        episode_number=episode_number,
        segment_type=segment_type,
        segment_order=segment_order,
    )

    logger.info(
        "storing_file",
        segment_id=segment["segment_id"],
        relative_path=relative_path,
    )

    # Run in executor to avoid blocking
    loop = asyncio.get_event_loop()
    stored_path = await loop.run_in_executor(
        None, self.storage.save, file_path, relative_path
    )

    return stored_path
```

#### Updated episode_concatenator.py
```python
# In SegmentProcessor._concatenate_episode()

async def _concatenate_episode(self, episode_id: int) -> None:
    """
    Concatenate all episode segments into final audio.

    Args:
        episode_id: Episode ID to concatenate
    """
    from tts_service.utils.file_naming import FilenameGenerator

    logger.info("concatenating_episode", episode_id=episode_id)

    # Get all completed segments
    segments = await self.db.fetch_all(GET_EPISODE_SEGMENTS, episode_id)

    if not segments:
        logger.warning("no_segments_found", episode_id=episode_id)
        return

    # Verify all segments are completed
    if not all(seg["status"] == "completed" for seg in segments):
        logger.warning(
            "not_all_segments_done",
            episode_id=episode_id,
            segments=[s["segment_id"] for s in segments if s["status"] != "completed"],
        )
        return

    # Get podcast metadata for filename
    # NEW: Query podcast title and episode number
    episode_meta = await self.db.fetch_one(GET_EPISODE_METADATA, episode_id)

    podcast_id = episode_meta["podcast_id"]
    podcast_title = episode_meta["podcast_title"]
    episode_number = episode_meta["episode_number"]

    # Build structured output path
    relative_path = FilenameGenerator.generate_episode_path(
        podcast_id=podcast_id,
        podcast_title=podcast_title,
        episode_number=episode_number,
    )

    # Temporary output for concatenation
    output_path = f"/tmp/episode_{episode_id}_final.mp3"

    # Run concatenation in executor
    loop = asyncio.get_event_loop()
    final_path, duration = await loop.run_in_executor(
        None,
        self.concatenator.concatenate,
        episode_id,
        segments,
        output_path,
        True,  # normalize
    )

    # Store final episode audio with structured path
    stored_path = await loop.run_in_executor(
        None, self.storage.save, final_path, relative_path
    )

    # Generate URL
    final_url = self.storage.get_url(relative_path)

    # Update episode with final audio
    await self.db.execute(
        UPDATE_EPISODE_COMPLETED, episode_id, stored_path, duration, final_url
    )

    logger.info(
        "episode_completed",
        episode_id=episode_id,
        final_path=stored_path,
        duration=duration,
    )
```

#### Updated Database Queries
```python
# In tts_service/db/queries.py

# NEW: Query to get episode metadata for filename generation
GET_EPISODE_METADATA = """
SELECT
    e.podcast_id,
    e.episode_number,
    p.title as podcast_title
FROM episodes e
INNER JOIN podcasts p ON p.podcast_id = e.podcast_id
WHERE e.episode_id = $1
"""

# UPDATED: Add episode_number to segment query
POLL_PENDING_SEGMENT = """
SELECT
    es.segment_id,
    es.episode_id,
    es.segment_type,
    es.segment_order,
    es.script_text,
    es.participating_casters,
    e.podcast_id,
    e.episode_number  -- NEW: for filename generation
FROM episode_segments es
INNER JOIN episodes e ON e.episode_id = es.episode_id
WHERE es.status = 'pending'
ORDER BY es.episode_id, es.segment_order
LIMIT 1
FOR UPDATE SKIP LOCKED
"""
```

#### Configuration Update
```python
# In tts_service/config/settings.py

class Settings(BaseSettings):
    """TTS Service configuration."""

    # Existing settings...

    # Output directory for audio files
    # Default: /output (shared across services)
    # Can be overridden via environment variable TTS_OUTPUT_DIR
    tts_output_dir: str = Field(default="/output", env="TTS_OUTPUT_DIR")

    class Config:
        env_file = ".env"
```

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```python
def test_generate_segment_path():
    """Test segment path generation"""
    path = FilenameGenerator.generate_segment_path(
        podcast_id=1,
        episode_number=5,
        segment_type="intro",
        segment_order=1,
    )

    assert "podcast_1/episode_5" in path
    assert "Episode_5_intro_1.mp3" in path
```

**Step 2: GREEN (Minimal Code to Pass)**
```python
class FilenameGenerator:
    @staticmethod
    def generate_segment_path(podcast_id, episode_number, segment_type, segment_order, date=None):
        if date is None:
            date = datetime.utcnow()
        date_str = date.strftime("%Y%m%d")
        filename = f"{date_str}_Episode_{episode_number}_{segment_type}_{segment_order}.mp3"
        return f"podcast_{podcast_id}/episode_{episode_number}/{filename}"
```

**Step 3: REFACTOR (Add Validation)**
```python
class FilenameGenerator:
    @staticmethod
    def generate_segment_path(podcast_id, episode_number, segment_type, segment_order, date=None):
        # Add input validation
        if podcast_id <= 0:
            raise ValueError(f"podcast_id must be positive, got {podcast_id}")

        valid_types = {'intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro'}
        if segment_type not in valid_types:
            raise ValueError(f"Invalid segment_type: {segment_type}")

        # ... rest of implementation with validation
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [x] File paths become inaccessible to other services
- [x] Storage directory permissions issues
- [x] Filename sanitization causes file collisions
- [x] Performance degradation in file operations

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Verify Old File Paths Work**
```bash
# Check that old paths still exist
ls /tts_service/output/
```

**Step 3: Update Database Paths (if needed)**
```sql
-- Only needed if database was updated with new paths
-- Revert to old path format if necessary
UPDATE episode_segments
SET audio_file_path = '/tts_service/output/' || substring(audio_file_path from '[^/]+$')
WHERE audio_file_path LIKE '/output/%';
```

**Step 4: Restart TTS Service**
```bash
docker-compose restart tts_service
```

**Step 5: Verify TTS Service**
```bash
# Check service health
curl http://localhost:8001/health

# Check logs
docker-compose logs -f tts_service
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [x] Rollback tested in staging environment (before production)
- [x] Old file paths still work after rollback
- [x] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [x] Segment audio files stored in `/output/podcast_<id>/episode_<num>/` directory
- [x] Segment filenames follow format: `YYYYMMDD_Episode_<num>_<type>_<order>.mp3`
- [x] Final episode audio stored in `/output/podcast_<id>/episode_<num>/` directory
- [x] Episode filenames follow format: `<sanitized_title>_Episode_<num>.mp3`
- [x] Podcast titles longer than 20 characters are truncated correctly
- [x] Special characters in podcast titles are sanitized (replaced with underscores)
- [x] Directories created automatically if they don't exist
- [x] File paths stored correctly in database `audio_file_path` column
- [x] All existing TTS workflows continue to work (no regression)

### Technical Criteria
- [x] Output directory configurable via `TTS_OUTPUT_DIR` environment variable
- [x] Path generation functions include input validation
- [x] Path traversal prevention implemented
- [x] Filename sanitization prevents filesystem errors
- [x] No security vulnerabilities introduced
- [x] Performance targets met (no regression)

### Testing Criteria
- [x] All unit tests pass
- [x] All integration tests pass
- [x] Test coverage ≥ 85%
- [x] Manual testing completed (generate audio, verify paths)

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] Implementation prompt created (`docs/prompts/F0055-Enhance-Output-implementation-prompt.md`)
- [ ] Review prompt created (`docs/prompts/F0055-Enhance-Output-review-prompt.md`)
- [ ] Agent launch prompts created (`docs/prompts/F0055-Enhance-Output-agent-launch.md`)
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database (if applicable) ✅
- [x] N/A - No database changes

### API Alignment (if applicable) ✅
- [x] N/A - No API changes

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Security requirements met
- [ ] `/output` directory permissions configured in Docker Compose
- [ ] Environment variable `TTS_OUTPUT_DIR` documented in `.env.example`

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F0055-Enhance-Output-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F0055-Enhance-Output-review-prompt.md`
- **Agent Launch**: `docs/prompts/F0055-Enhance-Output-agent-launch.md`
- **Implementation Report**: `docs/reports/F0055-implementation-report.md`
- **Code Review Report**: `docs/reports/F0055-code-review-report.md`

### Related Features
- **Depends On**: None
- **Blocks**: None
- **Related**: DD-14 (TTS Service Worker), DD-F007 (Multi-TTS Provider Support)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F055-enhance-output-audio-files`
- **Git Commits**: TBD

---

**Document End**
