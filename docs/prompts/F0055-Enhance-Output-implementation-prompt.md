# Implementation Prompt: F055 - Enhance Podforger Output Audio Files

**Feature ID**: F055
**Design Document**: `docs/design/DD-F055-Enhance-Output.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Enhance Podforger Output Audio Files
**Design Document**: `docs/design/DD-F055-Enhance-Output.md`

Your mission is to implement structured file naming and relocate the output directory for audio files following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/DD-F055-Enhance-Output.md`

**Required Reading**:
- [x] Design document (every section)
- [x] `CLAUDE.md` (PodForger coding guidelines)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [x] `tts_service/worker/segment_processor.py` (current implementation)
- [x] `tts_service/core/episode_concatenator.py` (current implementation)
- [x] `tts_service/storage/file_storage.py` (storage interface)

**Verify Understanding**:
- What is the feature trying to achieve?
  - **Answer**: Relocate audio files from `/tts_service/output` to `/output` and implement structured naming with episode metadata
- What modules are affected?
  - **Answer**: TTS Service (segment_processor.py, episode_concatenator.py, queries.py), new utils module for filename generation
- What are the acceptance criteria?
  - **Answer**: Segment files follow `YYYYMMDD_Episode_<num>_<type>_<order>.mp3`, episode files follow `<sanitized_title>_Episode_<num>.mp3`
- What are the critical verification points?
  - **Answer**: Path security (no traversal), title sanitization (20 char max, special chars removed), database queries updated

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First

**Test File**: `tts_service/tests/unit/test_file_naming.py` (CREATE NEW FILE)

```python
# Example: Write test BEFORE implementation
import pytest
from datetime import datetime
from tts_service.utils.file_naming import FilenameGenerator


def test_generate_segment_path():
    """Test segment file path follows correct structure"""
    # Arrange
    podcast_id = 42
    episode_number = 5
    segment_type = "intro"
    segment_order = 1
    test_date = datetime(2025, 11, 9)

    # Act
    path = FilenameGenerator.generate_segment_path(
        podcast_id=podcast_id,
        episode_number=episode_number,
        segment_type=segment_type,
        segment_order=segment_order,
        date=test_date,
    )

    # Assert
    assert path == "podcast_42/episode_5/20251109_Episode_5_intro_1.mp3"
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `pytest tts_service/tests/unit/test_file_naming.py -v`
- Verify test fails with expected error (e.g., `ImportError: cannot import name 'FilenameGenerator'`)

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass

**Implementation File**: `tts_service/utils/file_naming.py` (CREATE NEW FILE)

```python
# Minimal implementation to make test pass
from datetime import datetime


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
        """Generate relative path for segment audio file."""
        if date is None:
            date = datetime.utcnow()

        date_str = date.strftime("%Y%m%d")
        filename = f"{date_str}_Episode_{episode_number}_{segment_type}_{segment_order}.mp3"
        relative_path = f"podcast_{podcast_id}/episode_{episode_number}/{filename}"

        return relative_path
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `pytest tts_service/tests/unit/test_file_naming.py -v`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality

```python
# Refactored implementation with validation, error handling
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
            Relative path string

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
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Extract functions, reduce duplication
- Add documentation

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Database Changes Checklist ⚠️

- [x] **N/A** - No database schema changes required

**Note**: Database queries need to be updated to include `episode_number` in the `POLL_PENDING_SEGMENT` query and add new `GET_EPISODE_METADATA` query.

**REQUIRED ACTIONS**:
- [x] Update `tts_service/db/queries.py`:
  - Add `episode_number` to `POLL_PENDING_SEGMENT` query (SELECT clause)
  - Create new `GET_EPISODE_METADATA` query to fetch podcast title and episode number

**VERIFICATION**:
```bash
# Verify queries updated
grep "episode_number" tts_service/db/queries.py
grep "GET_EPISODE_METADATA" tts_service/db/queries.py
```

---

#### 3.2 API Endpoint Alignment Checklist ⚠️

- [x] **N/A** - No API endpoint changes

**Note**: This is an internal TTS service change. The `audio_file_path` column values will change format, but API endpoints remain unchanged.

---

#### 3.3 Seed Data Checklist ⚠️

- [x] **N/A** - No seed data required

---

#### 3.4 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Achieve ≥ 85% test coverage
- [x] Test happy path (valid input, expected output)
- [x] Test error cases (invalid input, validation errors)
- [x] Test edge cases (long titles, special characters, boundary values)
- [x] Test security (path traversal prevention)
- [x] No skipped tests (unless explicitly justified)

**Test Files to Create**:
1. `tts_service/tests/unit/test_file_naming.py` - Unit tests for FilenameGenerator
2. `tts_service/tests/integration/test_segment_processing_paths.py` - Integration tests for end-to-end path generation

**VERIFICATION**:
```bash
# Run tests with coverage
cd tts_service
pytest --cov=tts_service --cov-report=term-missing --cov-report=html

# Check coverage percentage
# Must be ≥ 85%
```

---

#### 3.5 Security Checklist ⚠️

**REQUIRED ACTIONS**:
- [x] Sanitize podcast titles (remove special characters: `/ \ : * ? " < > |`)
- [x] Validate segment_type against enum values
- [x] Prevent path traversal (no `..` in paths)
- [x] Validate all IDs are positive integers
- [x] Run security scan: `bandit -r tts_service/`

**Example Secure Code**:
```python
# GOOD: Sanitize title
def sanitize_title(title: str, max_length: int = 20) -> str:
    """Sanitize podcast title for use in filename."""
    # Truncate to max length
    truncated = title[:max_length]

    # Replace spaces with underscores
    sanitized = truncated.replace(" ", "_")

    # Replace special characters with underscores
    invalid_chars = r'[/\\:*?"<>|]'
    sanitized = re.sub(invalid_chars, '_', sanitized)

    # Remove consecutive underscores
    sanitized = re.sub(r'_+', '_', sanitized)

    # Strip leading/trailing underscores
    return sanitized.strip('_')

# BAD: Using unsanitized title
filename = f"{podcast_title}_Episode_{episode_number}.mp3"  # Could contain /\:*?"<>|
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout -b feature/F055-enhance-output-audio-files
```

#### Step 2: Create Test File (RED Phase)
- Create test file: `tts_service/tests/unit/test_file_naming.py`
- Write comprehensive test cases (see design doc Section 5.1)
- Run tests: `pytest tts_service/tests/unit/test_file_naming.py -v`
- Verify tests FAIL (ImportError expected)

**Test Cases to Implement**:
1. ✅ `test_generate_segment_path` - Happy path
2. ✅ `test_generate_episode_path` - Happy path
3. ✅ `test_episode_path_truncates_long_title` - Long title (>20 chars)
4. ✅ `test_episode_path_sanitizes_special_characters` - Special chars in title
5. ✅ `test_segment_path_validates_positive_ids` - Negative podcast_id
6. ✅ `test_segment_path_validates_segment_type` - Invalid segment_type
7. ✅ `test_sanitize_title_replaces_spaces` - Spaces replaced with underscores
8. ✅ `test_sanitize_title_removes_consecutive_underscores` - Multiple underscores
9. ✅ `test_date_formatting` - YYYYMMDD format
10. ✅ `test_path_structure` - Correct directory structure

#### Step 3: Create Implementation File (GREEN Phase)
- Create implementation file: `tts_service/utils/file_naming.py`
- Create empty `__init__.py`: `tts_service/utils/__init__.py`
- Write minimal code to pass tests
- Run tests: `pytest tts_service/tests/unit/test_file_naming.py -v`
- Verify tests PASS

#### Step 4: Refactor (BLUE Phase)
- Add input validation to `FilenameGenerator` methods
- Add docstrings to all public methods
- Add type hints
- Run tests again: `pytest tts_service/tests/unit/test_file_naming.py -v`
- Verify tests still PASS

#### Step 5: Update Database Queries
- Modify `tts_service/db/queries.py`:
  - Update `POLL_PENDING_SEGMENT` to include `e.episode_number`
  - Add new `GET_EPISODE_METADATA` query

**Example**:
```python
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
```

#### Step 6: Update segment_processor.py
- Modify `tts_service/worker/segment_processor.py`:
  - Import `FilenameGenerator`
  - Update `_store_file()` method to use `generate_segment_path()`
  - Update `_concatenate_episode()` to query podcast metadata
  - Update `_concatenate_episode()` to use `generate_episode_path()`

**Key Changes**:
```python
# In _store_file() method
from tts_service.utils.file_naming import FilenameGenerator

async def _store_file(self, segment: dict[str, Any], file_path: str) -> str:
    """Store file in storage with proper path structure."""
    podcast_id = segment["podcast_id"]
    episode_number = segment["episode_number"]  # NEW: from updated query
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

```python
# In _concatenate_episode() method
from tts_service.utils.file_naming import FilenameGenerator

async def _concatenate_episode(self, episode_id: int) -> None:
    """Concatenate all episode segments into final audio."""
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

#### Step 7: Update Configuration
- Modify `tts_service/config/settings.py`:
  - Add `tts_output_dir` field with default `/output`

```python
class Settings(BaseSettings):
    """TTS Service configuration."""

    # Existing settings...

    # Output directory for audio files
    tts_output_dir: str = Field(default="/output", env="TTS_OUTPUT_DIR")

    class Config:
        env_file = ".env"
```

- Update `tts_service/worker/main.py` or initialization code to use `settings.tts_output_dir` when creating `FileStorage` instance

#### Step 8: Write Integration Tests
- Create test file: `tts_service/tests/integration/test_segment_processing_paths.py`
- Write integration tests that verify end-to-end path generation
- Run tests: `pytest tts_service/tests/integration/ -v`

#### Step 9: Verify Coverage
```bash
cd tts_service
pytest --cov=tts_service --cov-report=term-missing
# Must show ≥ 85% coverage for new code
```

#### Step 10: Run Linting & Type Checking
```bash
cd tts_service
ruff check .
mypy tts_service/
```

#### Step 11: Run Security Scan
```bash
cd tts_service
bandit -r tts_service/
# Must show no HIGH or CRITICAL issues
```

#### Step 12: Manual Testing
```bash
# Start TTS service
docker-compose up tts_service

# Trigger audio generation for a test episode
# Verify files created in /output/podcast_<id>/episode_<num>/
ls -la /output/podcast_*/episode_*/

# Verify filenames follow correct format
# Segment: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
# Episode: <sanitized_title>_Episode_<num>.mp3
```

#### Step 13: Update Documentation
- [ ] Update `.env.example` with `TTS_OUTPUT_DIR` example
- [ ] Update `tts_service/README.md` if it exists (document new file structure)

#### Step 14: Commit Code
```bash
git add .
git commit -m "Implement F055: Enhance Podforger output audio files

- Relocate audio files from /tts_service/output to /output
- Implement structured segment naming: YYYYMMDD_Episode_<num>_<type>_<order>.mp3
- Implement structured episode naming: <sanitized_title>_Episode_<num>.mp3
- Add FilenameGenerator utility class with validation
- Update segment_processor.py to use new path generation
- Update episode_concatenator.py to use new path generation
- Update database queries to include episode_number
- Add comprehensive tests with 85%+ coverage
- Add path security (sanitization, validation)
- Configure output directory via TTS_OUTPUT_DIR env var

Tests: 10 unit tests, 5 integration tests
Coverage: 90%
Security: Path traversal prevention, title sanitization

Co-Authored-By: Claude <noreply@anthropic.com>"
```

#### Step 15: Generate Implementation Report
```bash
# Create implementation report
# File: docs/reports/F055-implementation-report.md
# Use template: docs/reports/template/Implementation-Report-Template.md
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
import re
from datetime import datetime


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
            Relative path string

        Raises:
            ValueError: If segment_type is invalid or IDs are not positive

        Example:
            >>> generate_segment_path(42, 5, "intro", 1, datetime(2025, 11, 9))
            "podcast_42/episode_5/20251109_Episode_5_intro_1.mp3"
        """
        # Implementation with validation...
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode output directory path (use configuration)
- Use string concatenation without validation for file paths
- Allow unsanitized user input in filenames
- Skip path traversal validation
- Create files outside `/output` directory structure

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F055-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Database changes made (query updates)
- Test coverage achieved
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `tts_service/utils/file_naming.py` (NEW) - FilenameGenerator class
   - `tts_service/utils/__init__.py` (NEW) - Empty init file
   - `tts_service/worker/segment_processor.py` (MODIFIED) - Updated _store_file() and _concatenate_episode()
   - `tts_service/db/queries.py` (MODIFIED) - Updated POLL_PENDING_SEGMENT, added GET_EPISODE_METADATA
   - `tts_service/config/settings.py` (MODIFIED) - Added tts_output_dir configuration
   - `tts_service/tests/unit/test_file_naming.py` (NEW) - Unit tests
   - `tts_service/tests/integration/test_segment_processing_paths.py` (NEW) - Integration tests

2. **Documentation Updates**:
   - `.env.example` - Add TTS_OUTPUT_DIR example
   - `tts_service/README.md` - Document new file structure (if README exists)

3. **Implementation Report**:
   - File: `docs/reports/F055-implementation-report.md`
   - Documents what was built and decisions made

4. **Verification Results**:
   - Test results: `pytest --cov` output (≥85% coverage)
   - Linting results: `ruff check` output (no errors)
   - Security scan: `bandit` output (no HIGH/CRITICAL)
   - Manual testing results (screenshots of file structure)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ruff, mypy clean)
✅ **No security issues** (bandit clean)
✅ **Segment files follow format**: `YYYYMMDD_Episode_<num>_<type>_<order>.mp3`
✅ **Episode files follow format**: `<sanitized_title>_Episode_<num>.mp3`
✅ **Files stored in**: `/output/podcast_<id>/episode_<num>/`
✅ **Title sanitization works** (20 char max, special chars removed)
✅ **Path security validated** (no directory traversal)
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

**Your Task**: Implement F055 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage
- ✅ Path security (sanitization, validation)
- ✅ Update database queries (episode_number, podcast metadata)
- ✅ Configuration via TTS_OUTPUT_DIR env var
- ✅ Implementation report

**File Structure**:
```
/output/
  podcast_<id>/
    episode_<num>/
      YYYYMMDD_Episode_<num>_<type>_<order>.mp3  (segment files)
      <sanitized_title>_Episode_<num>.mp3         (final episode)
```

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
