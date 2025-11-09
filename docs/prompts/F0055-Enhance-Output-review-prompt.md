# Code Review Prompt: F055 - Enhance Podforger Output Audio Files

**Feature ID**: F055
**Design Document**: `docs/design/DD-F055-Enhance-Output.md`
**Implementation Report**: `docs/reports/F055-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Enhance Podforger Output Audio Files
**Design Document**: `docs/design/DD-F055-Enhance-Output.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/DD-F055-Enhance-Output.md`
- [x] Implementation report: `docs/reports/F055-implementation-report.md`
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)

**Understand**:
- What was supposed to be implemented?
  - **Answer**: Relocate audio output from `/tts_service/output` to `/output` and implement structured filenames with episode metadata
- What was actually implemented (per implementation report)?
  - **Answer**: Read implementation report to verify
- What are the critical verification points?
  - **Answer**: File path structure, title sanitization (20 char max), path security, test coverage ≥85%
- What are the acceptance criteria?
  - **Answer**: Segment files follow `YYYYMMDD_Episode_<num>_<type>_<order>.mp3`, episode files follow `<sanitized_title>_Episode_<num>.mp3`

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (SKIP - N/A for F055)
Stage 2: API Endpoint Alignment ⚠️ CRITICAL (SKIP - N/A for F055)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [x] **NO** - No database changes expected → Skip to Stage 2

**Note**: Database queries were updated (not schema changes). Verify in Stage 3.

---

## Stage 2: API Endpoint Alignment Verification ⚠️ CRITICAL

### 2.1 Check If API Changes Were Expected

**Question**: Does the design document (Section 3) indicate API endpoint changes?

- [x] **NO** - No API changes expected → Skip to Stage 3

**Note**: This is an internal TTS service change. The `audio_file_path` column values will have new format, but API endpoints remain unchanged.

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for this feature
find tts_service/tests -name "*file_naming*.py" -o -name "*segment_processing_paths*.py"

# Count test cases
cd tts_service
pytest --collect-only tests/ | grep "test_"
```

**Checklist**:
- [ ] Test file exists: `tts_service/tests/unit/test_file_naming.py`
- [ ] Integration test exists: `tts_service/tests/integration/test_segment_processing_paths.py`
- [ ] Tests cover segment path generation
- [ ] Tests cover episode path generation
- [ ] Tests cover title sanitization (long titles, special characters)
- [ ] Tests cover input validation (negative IDs, invalid segment_type)
- [ ] Tests cover path security (no directory traversal)
- [ ] Tests cover date formatting (YYYYMMDD)

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for FilenameGenerator**
- ❌ **Tests only cover happy path, no error cases**
- ❌ **No tests for title sanitization (20 char max)**
- ❌ **No tests for special character removal**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all tests
cd tts_service
pytest -v

# Check for skipped tests
pytest -v | grep "SKIPPED"

# Check for test failures
pytest -v | grep "FAILED"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 30 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd tts_service
pytest --cov=tts_service --cov-report=term-missing --cov-report=html

# Check overall coverage percentage
pytest --cov=tts_service --cov-report=term | grep "TOTAL"

# Check coverage for specific files
pytest --cov=tts_service/utils/file_naming --cov-report=term-missing
pytest --cov=tts_service/worker/segment_processor --cov-report=term-missing
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] `file_naming.py` coverage ≥ 90% (new utility module)
- [ ] `segment_processor.py` coverage maintained (no regression)
- [ ] Critical paths covered (segment path, episode path, sanitization)
- [ ] Error handling covered (all validation errors tested)
- [ ] Edge cases covered (long titles, special characters)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **file_naming.py coverage < 90%**
- ❌ **Critical code paths not tested (title sanitization, path generation)**

**Coverage Analysis**:
- Overall Coverage: XX%
- file_naming.py Coverage: XX%
- segment_processor.py Coverage: XX%
- Uncovered Lines: [List files with uncovered lines]

---

### 3.4 Test Quality Review

**Manual Review**: Read test code for quality

**Commands to Run**:
```bash
# Read test file
cat tts_service/tests/unit/test_file_naming.py

# Check test structure
grep "def test_" tts_service/tests/unit/test_file_naming.py
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests use descriptive names (e.g., `test_episode_path_truncates_long_title`)
- [ ] Tests cover happy path AND error cases
- [ ] Tests verify edge cases (20 char boundary, empty strings)
- [ ] No hardcoded values without explanation

**Required Test Cases** (from design doc):
- [ ] `test_generate_segment_path` - Happy path
- [ ] `test_generate_episode_path` - Happy path
- [ ] `test_episode_path_truncates_long_title` - Title >20 chars
- [ ] `test_episode_path_sanitizes_special_characters` - Special chars removed
- [ ] `test_segment_path_validates_positive_ids` - Negative IDs rejected
- [ ] `test_segment_path_validates_segment_type` - Invalid segment_type rejected
- [ ] `test_sanitize_title_replaces_spaces` - Spaces → underscores
- [ ] `test_sanitize_title_removes_consecutive_underscores` - Multiple underscores removed
- [ ] `test_date_formatting` - YYYYMMDD format correct
- [ ] `test_path_structure` - Correct directory structure

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: XX%

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
# Run Bandit security scanner
cd tts_service
bandit -r tts_service/ -f json -o bandit_report.json

# Show high/critical issues only
bandit -r tts_service/ -ll
```

**Checklist**:
- [ ] Bandit scan executed
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues
- [ ] Medium/Low issues documented and justified (if any)

**Critical Issues** (FAIL if any found):
- ❌ **Bandit reports CRITICAL severity issues**

**High Issues** (should fix):
- 🟠 **Bandit reports HIGH severity issues**

---

### 4.2 Path Traversal Prevention

**Manual Review**: Check file path generation and validation

**Commands to Run**:
```bash
# Search for path construction
grep -n "podcast_\|episode_" tts_service/utils/file_naming.py

# Search for validation
grep -n "ValueError\|raise" tts_service/utils/file_naming.py

# Check for ".." in path validation
grep -n '"\.\."' tts_service/utils/file_naming.py
```

**Checklist**:
- [ ] Relative paths validated (no `..` allowed)
- [ ] Paths don't start with `/` (must be relative)
- [ ] Path structure follows pattern: `podcast_<id>/episode_<num>/<filename>`
- [ ] Podcast IDs and episode numbers validated as positive integers
- [ ] Segment types validated against enum
- [ ] No user-controlled path components without validation

**Example Validation**:
```python
# GOOD: Path validation
if ".." in path:
    raise ValueError("Path cannot contain '..' (directory traversal)")

if path.startswith("/"):
    raise ValueError("Path must be relative")

# GOOD: ID validation
if podcast_id <= 0:
    raise ValueError(f"podcast_id must be positive, got {podcast_id}")

# BAD: No validation
path = f"podcast_{podcast_id}/episode_{episode_number}/{filename}"  # No checks
```

**Critical Issues** (FAIL if any found):
- ❌ **No path traversal validation (.. not checked)**
- ❌ **No validation for negative IDs**
- ❌ **User input (podcast_title) not sanitized**

---

### 4.3 Filename Injection Prevention

**Manual Review**: Check podcast title sanitization

**Commands to Run**:
```bash
# Search for sanitize_title implementation
grep -A 20 "def sanitize_title" tts_service/utils/file_naming.py

# Check for special character removal
grep -n "invalid_chars\|re.sub" tts_service/utils/file_naming.py
```

**Checklist**:
- [ ] Podcast titles sanitized before use in filenames
- [ ] Special characters removed: `/ \ : * ? " < > |`
- [ ] Spaces replaced with underscores
- [ ] Consecutive underscores removed
- [ ] Title truncated to 20 characters max
- [ ] Leading/trailing underscores stripped

**Example Sanitization**:
```python
# GOOD: Comprehensive sanitization
def sanitize_title(title: str, max_length: int = 20) -> str:
    truncated = title[:max_length]
    sanitized = truncated.replace(" ", "_")
    invalid_chars = r'[/\\:*?"<>|]'
    sanitized = re.sub(invalid_chars, '_', sanitized)
    sanitized = re.sub(r'_+', '_', sanitized)
    return sanitized.strip('_')

# BAD: No sanitization
filename = f"{podcast_title}_Episode_{episode_number}.mp3"  # Contains special chars
```

**Critical Issues** (FAIL if any found):
- ❌ **Podcast title not sanitized (special characters allowed)**
- ❌ **No truncation (titles can exceed filesystem limits)**

**High Issues** (should fix):
- 🟠 **Incomplete sanitization (missing some special characters)**
- 🟠 **No handling of consecutive underscores**

---

### 4.4 Input Validation

**Manual Review**: Check all input validation

**Commands to Run**:
```bash
# Search for validation in file_naming.py
grep -n "if.*<= 0\|if.*not in\|ValueError" tts_service/utils/file_naming.py
```

**Checklist**:
- [ ] `podcast_id` validated (positive integer)
- [ ] `episode_number` validated (positive integer)
- [ ] `segment_type` validated (against enum)
- [ ] `segment_order` validated (positive integer)
- [ ] `podcast_title` validated (not empty)

**Valid segment_type values**:
```python
valid_types = {'intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro'}
```

**Critical Issues** (FAIL if any found):
- ❌ **No validation for segment_type (any string accepted)**
- ❌ **No validation for empty podcast_title**

---

### Stage 4 Summary

**Security Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run Ruff linter
cd tts_service
ruff check tts_service/

# Run MyPy type checker
mypy tts_service/
```

**Checklist**:
- [ ] Ruff check passes (no errors)
- [ ] MyPy check passes (no errors)
- [ ] Code follows PEP 8 style guidelines
- [ ] Type hints present on all functions

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **Type hints missing**

---

### 5.2 Code Structure

**Manual Review**: Examine code organization

**Commands to Run**:
```bash
# Read FilenameGenerator implementation
cat tts_service/utils/file_naming.py

# Check function sizes
grep -n "def " tts_service/utils/file_naming.py
```

**Checklist**:
- [ ] Code organized into logical modules (`utils/file_naming.py`)
- [ ] Functions are small and focused (< 50 lines ideally)
- [ ] No code duplication between `generate_segment_path` and `generate_episode_path`
- [ ] Clear separation of concerns (path generation, validation, sanitization)
- [ ] Naming conventions followed (snake_case, descriptive names)

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Functions too long (> 100 lines)**

---

### 5.3 Documentation

**Manual Review**: Check code comments and docstrings

**Commands to Run**:
```bash
# Check for docstrings
grep -A 10 '"""' tts_service/utils/file_naming.py

# Check for TODO comments
grep -n "TODO\|FIXME" tts_service/utils/file_naming.py
```

**Checklist**:
- [ ] All public functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Args, Returns, Raises documented
- [ ] Examples provided in docstrings
- [ ] No commented-out code
- [ ] No TODO comments in production code

**Required Docstrings**:
- [ ] `FilenameGenerator.generate_segment_path()` - Complete docstring with Args, Returns, Raises, Example
- [ ] `FilenameGenerator.generate_episode_path()` - Complete docstring
- [ ] `FilenameGenerator.sanitize_title()` - Complete docstring

**Medium Issues** (can defer):
- 🟡 **Missing docstrings**
- 🟡 **TODO comments in production code**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Implementation Review

**Manual Review**: Examine implementation changes

**Commands to Run**:
```bash
# Check segment_processor.py changes
git diff HEAD~1 tts_service/worker/segment_processor.py

# Check for new database queries
grep -n "GET_EPISODE_METADATA\|episode_number" tts_service/db/queries.py
```

**Checklist**:
- [ ] No new N+1 queries introduced
- [ ] `GET_EPISODE_METADATA` query uses JOIN (not separate queries)
- [ ] `POLL_PENDING_SEGMENT` updated to include `episode_number` (single query)
- [ ] File path generation is synchronous (no async overhead for simple string operations)
- [ ] No performance regression in file save operations

**Expected Changes**:
1. `POLL_PENDING_SEGMENT` - Add `e.episode_number` to SELECT clause (no performance impact)
2. `GET_EPISODE_METADATA` - New query with single JOIN (minimal overhead, called once per episode)
3. Path generation - Synchronous string operations (negligible overhead)

**High Issues** (should fix):
- 🟠 **N+1 query detected (separate queries for podcast metadata)**
- 🟠 **Missing index on frequently queried column**

**Medium Issues** (can defer):
- 🟡 **Query could be optimized**

---

### 6.2 File Operations Performance

**Manual Review**: Check file storage operations

**Checklist**:
- [ ] No changes to file save logic (only path format changed)
- [ ] Directory creation doesn't cause performance issues (FileStorage handles this)
- [ ] No synchronous file operations in async context (executor used)

**Expected Behavior**:
- Path generation: < 1ms (string operations)
- Directory creation: < 50ms (only if not exists)
- File save: < 100ms (same as before, only path changed)

**Medium Issues** (can defer):
- 🟡 **Directory creation not cached (creates on every file save)**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Stage 7: Implementation Verification

### 7.1 File Structure Verification

**Commands to Run**:
```bash
# Check if new files were created
ls -la tts_service/utils/file_naming.py
ls -la tts_service/utils/__init__.py
ls -la tts_service/tests/unit/test_file_naming.py

# Verify file contents
head -20 tts_service/utils/file_naming.py
```

**Checklist**:
- [ ] `tts_service/utils/file_naming.py` created (FilenameGenerator class)
- [ ] `tts_service/utils/__init__.py` created (empty or imports)
- [ ] `tts_service/tests/unit/test_file_naming.py` created (unit tests)
- [ ] `tts_service/tests/integration/test_segment_processing_paths.py` created (integration tests)

---

### 7.2 Database Query Updates Verification

**Commands to Run**:
```bash
# Check queries.py modifications
grep -A 10 "POLL_PENDING_SEGMENT" tts_service/db/queries.py
grep -A 10 "GET_EPISODE_METADATA" tts_service/db/queries.py
```

**Checklist**:
- [ ] `POLL_PENDING_SEGMENT` includes `e.episode_number`
- [ ] `GET_EPISODE_METADATA` query created
- [ ] `GET_EPISODE_METADATA` uses JOIN between episodes and podcasts
- [ ] Query returns: `podcast_id`, `episode_number`, `podcast_title`

---

### 7.3 segment_processor.py Updates Verification

**Commands to Run**:
```bash
# Check _store_file() method
grep -A 20 "def _store_file" tts_service/worker/segment_processor.py

# Check _concatenate_episode() method
grep -A 50 "def _concatenate_episode" tts_service/worker/segment_processor.py

# Check imports
grep "FilenameGenerator" tts_service/worker/segment_processor.py
```

**Checklist**:
- [ ] `FilenameGenerator` imported from `tts_service.utils.file_naming`
- [ ] `_store_file()` uses `FilenameGenerator.generate_segment_path()`
- [ ] `_concatenate_episode()` queries `GET_EPISODE_METADATA`
- [ ] `_concatenate_episode()` uses `FilenameGenerator.generate_episode_path()`
- [ ] Old path construction code removed (no hardcoded paths)

---

### 7.4 Configuration Updates Verification

**Commands to Run**:
```bash
# Check settings.py
grep -n "tts_output_dir" tts_service/config/settings.py

# Check .env.example
grep -n "TTS_OUTPUT_DIR" .env.example
```

**Checklist**:
- [ ] `tts_output_dir` field added to Settings class
- [ ] Default value set to `/output`
- [ ] Environment variable `TTS_OUTPUT_DIR` configurable
- [ ] `.env.example` includes `TTS_OUTPUT_DIR` example

---

### Stage 7 Summary

**Implementation Verification Result**: [ ] PASS  [ ] FAIL

**Files Created/Modified**: [List all files]

**Missing Files**: [List any expected files not found]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [x] N/A

**Stage 2: API Alignment**: [x] N/A

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Stage 7: Implementation Verification**: [ ] PASS  [ ] FAIL

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]
2. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### Acceptance Criteria Verification

**From Design Document Section 10**:

**Functional Criteria**:
- [ ] Segment audio files stored in `/output/podcast_<id>/episode_<num>/` directory
- [ ] Segment filenames follow format: `YYYYMMDD_Episode_<num>_<type>_<order>.mp3`
- [ ] Final episode audio stored in `/output/podcast_<id>/episode_<num>/` directory
- [ ] Episode filenames follow format: `<sanitized_title>_Episode_<num>.mp3`
- [ ] Podcast titles longer than 20 characters are truncated correctly
- [ ] Special characters in podcast titles are sanitized
- [ ] Directories created automatically if they don't exist
- [ ] File paths stored correctly in database
- [ ] All existing TTS workflows continue to work

**Technical Criteria**:
- [ ] Output directory configurable via `TTS_OUTPUT_DIR`
- [ ] Path generation includes input validation
- [ ] Path traversal prevention implemented
- [ ] Filename sanitization prevents filesystem errors
- [ ] No security vulnerabilities
- [ ] Performance targets met

**Testing Criteria**:
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues + All acceptance criteria met
- **FAIL**: Any CRITICAL or unresolved HIGH issues OR acceptance criteria not met

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F055-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
- Review summary (all stages)
- Issues found (categorized by severity)
- Acceptance criteria verification
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results
- Security scan results
- File path examples verified

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Feature can proceed to deployment**

---

**Review Prompt End**
