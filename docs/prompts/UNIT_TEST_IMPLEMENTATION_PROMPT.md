# Unit Test Implementation Prompt for PodForger Services

## Objective

Implement comprehensive unit tests for all PodForger services that currently have 0% or low (<50%) test coverage. The goal is to achieve **80%+ code coverage** across all services while following strict TDD principles.

## Project Context

**Project**: PodForger - AI-powered news podcast generation platform
**Language**: Python 3.11+ with FastAPI
**Test Framework**: pytest with pytest-asyncio
**Coverage Requirement**: 80% minimum for all services
**Current Overall Coverage**: 29.33% (needs improvement to 80%+)

## TDD Philosophy - MANDATORY

This project follows **strict Test-Driven Development (TDD)**:

1. **🔴 RED**: Write failing test first (test defines expected behavior)
2. **🟢 GREEN**: Write minimal code to pass the test
3. **🔵 REFACTOR**: Clean up code while keeping tests green

### Critical Rules

✅ **ALWAYS**:
- Write tests BEFORE implementation (or alongside for existing code)
- Mock external dependencies (database, APIs, file system)
- Test both success and error cases
- Use descriptive test names: `test_<action>_<condition>_<expected_result>`
- Achieve 80%+ coverage for each service
- Test edge cases and boundary conditions

❌ **NEVER**:
- Skip tests to make builds pass
- Use `@pytest.mark.skip` without valid reason
- Leave TODO comments in tests
- Test against production database
- Write implementation before tests (for new code)

## Services Requiring Unit Tests

### Priority 1: Core Services (0% Coverage) - CRITICAL

These services are foundational to the platform and MUST be tested first:

#### 1. **Episode Management Services**
- `app/services/episode_state_service.py` (29 lines, 0% coverage)
  - Episode state transitions
  - State validation logic
  - State machine operations

- `app/services/episode_workflow_service.py` (147 lines, 0% coverage)
  - Complete episode generation workflow
  - Multi-stage pipeline orchestration
  - Error handling and recovery

- `app/services/segment_service.py` (27 lines, 0% coverage)
  - Episode segment CRUD operations
  - Segment type validation
  - Segment ordering logic

#### 2. **Content Generation Services**
- `app/services/script_generation_service.py` (149 lines, 0% coverage)
  - LLM-based script generation
  - Prompt template integration
  - Multi-segment script coordination
  - Token counting and cost tracking

- `app/services/topic_discovery_service.py` (114 lines, 0% coverage)
  - Topic extraction from articles
  - Topic clustering and deduplication
  - Relevance scoring

#### 3. **Podcast Management Services**
- `app/services/podcast_service.py` (225 lines, 0% coverage)
  - Podcast CRUD operations
  - Podcast configuration management
  - User association logic
  - Scheduling integration

- `app/services/public_podcast_service.py` (61 lines, 0% coverage)
  - Public podcast discovery
  - Privacy filtering
  - Public API endpoints

- `app/services/user_podcast_service.py` (150 lines, 0% coverage)
  - User-specific podcast operations
  - Ownership validation
  - Permission checking

#### 4. **User Services**
- `app/services/user_profile_service.py` (162 lines, 0% coverage)
  - User profile CRUD
  - Preference management
  - Theme settings

#### 5. **RSS & Content Services**
- `app/services/rss_source_service.py` (84 lines, 0% coverage)
  - RSS source CRUD operations
  - Feed validation
  - Active/inactive management

#### 6. **LLM Configuration Services**
- `app/services/llm_config_service.py` (149 lines, 0% coverage)
  - Multi-provider LLM configuration
  - Context-based model selection
  - Cost tracking per configuration
  - Priority-based selection

#### 7. **TTS (Text-to-Speech) Services**
- `app/services/tts_providers/base.py` (41 lines, 0% coverage)
  - Base TTS provider interface
  - Provider contract definition

- `app/services/tts_providers/factory.py` (49 lines, 0% coverage)
  - TTS provider instantiation
  - Provider selection logic
  - Configuration management

- `app/services/tts_providers/vibevoice_provider.py` (80 lines, 0% coverage)
  - VibeVoice-specific implementation
  - Voice parameter handling
  - Audio generation

- `app/services/tts_validator.py` (55 lines, 0% coverage)
  - Audio validation rules
  - Quality checks
  - Format validation

### Priority 2: Services with Low Coverage (<50%) - HIGH

These services have some tests but need completion:

#### 8. **Storage Services**
- `app/services/local_audio_storage_service.py` (81 lines, 19.75% coverage)
  - File storage operations
  - Path generation
  - File cleanup

- `app/services/storage_factory.py` (15 lines, 46.67% coverage)
  - Storage backend selection
  - Configuration-based instantiation

#### 9. **Job Services**
- `app/services/fetch_job_service.py` (86 lines, 18.60% coverage)
  - RSS fetch job management
  - Job status tracking
  - Scheduling integration

- `app/services/classification_job_service.py` (53 lines, 18.87% coverage)
  - Article classification job tracking
  - Batch processing
  - Progress monitoring

#### 10. **Template Services**
- `app/services/prompt_template_service.py` (52 lines, 23.08% coverage)
  - Template retrieval and caching
  - Template rendering
  - Variable substitution

## Test Structure Guidelines

### Test File Organization

```
backend/tests/unit/services/
├── test_episode_state_service.py
├── test_episode_workflow_service.py
├── test_segment_service.py
├── test_script_generation_service.py
├── test_topic_discovery_service.py
├── test_podcast_service.py
├── test_public_podcast_service.py
├── test_user_podcast_service.py
├── test_user_profile_service.py
├── test_rss_source_service.py
├── test_llm_config_service.py
├── test_local_audio_storage_service.py
├── test_storage_factory.py
├── test_fetch_job_service.py
├── test_classification_job_service.py
├── test_prompt_template_service.py
└── tts_providers/
    ├── test_base_provider.py
    ├── test_factory.py
    ├── test_vibevoice_provider.py
    └── test_tts_validator.py
```

### Test Class Structure Template

```python
"""
Unit tests for <ServiceName>.

Tests cover:
- <Functionality 1>
- <Functionality 2>
- <Functionality 3>
- Error handling and edge cases
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from app.services.<service_module> import <ServiceClass>


class Test<ServiceClass>:
    """Test suite for <ServiceClass>."""

    @pytest.fixture
    def service_instance(self):
        """Provide service instance with mocked dependencies."""
        # Mock dependencies
        mock_session = AsyncMock()
        mock_config = Mock()

        # Create service instance
        service = <ServiceClass>(session=mock_session, config=mock_config)
        return service

    @pytest.mark.asyncio
    async def test_<action>_<condition>_success(self, service_instance):
        """Test successful <action> when <condition>."""
        # Arrange
        input_data = {"key": "value"}
        expected_output = {"result": "success"}

        # Mock dependencies
        service_instance.dependency.method = AsyncMock(return_value=expected_output)

        # Act
        result = await service_instance.action(input_data)

        # Assert
        assert result == expected_output
        service_instance.dependency.method.assert_called_once_with(input_data)

    @pytest.mark.asyncio
    async def test_<action>_<error_condition>_raises_exception(self, service_instance):
        """Test <action> raises exception when <error_condition>."""
        # Arrange
        invalid_input = None

        # Act & Assert
        with pytest.raises(ValueError, match="Expected error message"):
            await service_instance.action(invalid_input)

    @pytest.mark.asyncio
    async def test_<action>_<edge_case>_handles_correctly(self, service_instance):
        """Test <action> handles <edge_case> correctly."""
        # Arrange
        edge_case_input = []

        # Act
        result = await service_instance.action(edge_case_input)

        # Assert
        assert result == []  # Or expected edge case behavior
```

## Example: Complete Test Suite

See existing test examples in:
- `backend/tests/unit/services/test_article_selection_service.py` - Comprehensive service testing
- `backend/tests/unit/services/test_content_extractor.py` - External API mocking
- `backend/tests/unit/auth/test_permissions.py` - Permission testing patterns
- `backend/tests/unit/schemas/test_podcast_wizard_schemas.py` - Schema validation

## Coverage Requirements

For EACH service, ensure:

1. **Method Coverage**: Test every public method
2. **Branch Coverage**: Test all conditional branches (if/else, try/except)
3. **Error Coverage**: Test all error cases and exceptions
4. **Edge Cases**: Empty inputs, null values, boundary conditions
5. **Integration Points**: Mock all external dependencies (DB, APIs, files)

### Coverage Verification

After implementing tests, verify coverage:

```bash
cd backend
source .venv/bin/activate

# Run tests for specific service
pytest tests/unit/services/test_<service_name>.py --cov=app/services/<service_name> --cov-report=term-missing

# Expected output: >= 80% coverage
```

## Mocking Guidelines

### Database Mocking

```python
@pytest.fixture
async def mock_db_session():
    """Mock database session."""
    session = AsyncMock()

    # Mock query execution
    mock_result = Mock()
    mock_result.scalars.return_value.all.return_value = [mock_data]
    session.execute.return_value = mock_result

    return session
```

### LLM Client Mocking

```python
@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    client = AsyncMock()
    client.generate.return_value = {
        "response": '{"topics": [{"title": "AI News"}]}',
        "prompt_eval_count": 100,
        "eval_count": 50,
    }
    return client
```

### File System Mocking

```python
@patch("app.services.storage.Path")
def test_file_operation(mock_path):
    """Test file operations with mocked filesystem."""
    mock_path.return_value.exists.return_value = True
    mock_path.return_value.read_text.return_value = "content"

    # Test logic here
```

## Service-Specific Testing Notes

### Episode Workflow Service
- Mock all LLM calls (topic generation, script generation)
- Mock TTS provider calls
- Mock audio processing
- Test state transitions through entire pipeline
- Test error recovery at each stage

### Script Generation Service
- Mock prompt template service
- Mock LLM clients (Ollama, OpenAI, Anthropic)
- Test token counting accuracy
- Test cost calculation
- Test different segment types (intro, news, topic, outro)

### Topic Discovery Service
- Mock article classification data
- Test clustering algorithms
- Test deduplication logic
- Test relevance scoring

### Podcast Service
- Mock user authentication
- Test CRUD operations
- Test scheduling integration
- Test configuration validation

### TTS Providers
- Mock audio generation API calls
- Test provider selection logic
- Test voice parameter handling
- Test error handling (rate limits, timeouts)

### Storage Services
- Mock file system operations
- Test path generation
- Test file cleanup
- Test storage backend selection

## Implementation Checklist

For EACH service listed above:

- [ ] Create test file in `tests/unit/services/`
- [ ] Write test class with descriptive docstring
- [ ] Create fixtures for service instance and dependencies
- [ ] Implement tests for ALL public methods
- [ ] Test success cases
- [ ] Test error cases (exceptions, invalid inputs)
- [ ] Test edge cases (empty, null, boundary values)
- [ ] Mock ALL external dependencies
- [ ] Achieve 80%+ code coverage
- [ ] Run coverage report to verify
- [ ] Document any untested code with justification

## Running Tests

```bash
# Run all unit tests
make test-unit

# Run specific service tests
pytest tests/unit/services/test_podcast_service.py -v

# Run with coverage report
pytest tests/unit/services/test_podcast_service.py \
  --cov=app/services/podcast_service \
  --cov-report=term-missing \
  --cov-report=html

# View detailed coverage
open htmlcov/index.html
```

## Success Criteria

Tests are complete when:

1. ✅ All 40+ services have dedicated test files
2. ✅ Each service achieves 80%+ code coverage
3. ✅ All tests pass consistently
4. ✅ No `@pytest.mark.skip` markers (except with valid reason)
5. ✅ All external dependencies are mocked
6. ✅ Tests run in <60 seconds total
7. ✅ Overall unit test coverage >= 80%

## References

- **Project TDD Guidelines**: `CLAUDE.md` (lines 201-345)
- **Database Schema**: `docs/db_datamodel.md`
- **Architecture Overview**: `docs/architecture.md`
- **Existing Test Patterns**: `backend/tests/unit/`
- **Service Implementations**: `backend/app/services/`

## Notes for AI Agent

- Prioritize services in the order listed (Priority 1 first)
- Work on one service at a time for focused quality
- Run tests after each service to ensure they pass
- Use existing test files as templates for structure and style
- Follow project naming conventions (snake_case for Python)
- Include clear docstrings for each test method
- Mock ALL database operations - never use real database in unit tests
- Test async functions with `@pytest.mark.asyncio`
- Use `AsyncMock` for async dependencies, `Mock` for sync dependencies

---

**Estimated Effort**: 40+ test files, ~3000-5000 lines of test code
**Expected Outcome**: 80%+ unit test coverage across all services
**Timeline Recommendation**: Implement in batches (Priority 1 → Priority 2)
