# F112 Backend Implementation Prompt

**Feature**: Parallel Article Summarization with Global Rate Limiter Registry
**Design Document**: `docs/design/DD-F112-Parallel-Article-Summarization.md`
**Workflow**: B (Fast Track) - Backend-only optimization

---

## Instructions for AI Developer Agent

You are implementing F112: Parallel Article Summarization with Global Rate Limiter Registry. This feature optimizes article summarization by running LLM calls in parallel while ensuring rate limits are respected across concurrent episode generations.

**CRITICAL**: Follow TDD (Test-Driven Development) - Write tests FIRST, then implement.

---

## 1. Pre-Implementation Checklist

Before writing any code:

- [ ] Read the design document completely: `docs/design/DD-F112-Parallel-Article-Summarization.md`
- [ ] Understand the existing rate limiter: `backend/app/services/llm_clients/rate_limiter.py`
- [ ] Understand the existing article summarization service: `backend/app/services/article_summarization_service.py`
- [ ] Understand the LLM client factory: `backend/app/services/llm_client_factory.py`
- [ ] Understand the LLM config selector: `backend/app/services/llm_config_selector.py`

---

## 2. Implementation Order (TDD)

### Phase 1: Rate Limiter Registry (RED → GREEN → REFACTOR)

#### Step 1.1: Write Unit Tests FIRST

Create `backend/tests/unit/services/llm_clients/test_rate_limiter_registry.py`:

```python
"""
Unit tests for Rate Limiter Registry (F112).

Tests the global rate limiter registry that provides shared rate limiters
per LLM provider to ensure concurrent episodes respect provider rate limits.
"""

import asyncio
from unittest.mock import patch

import pytest

# Import will fail until implementation exists - that's expected in TDD


class TestRateLimiterRegistry:
    """Tests for rate limiter registry functions."""

    @pytest.fixture(autouse=True)
    def reset_registry(self):
        """Reset registry before each test."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters
        reset_all_limiters()
        yield
        reset_all_limiters()

    def test_get_rate_limiter_creates_new(self):
        """First call for a provider creates a new rate limiter."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        limiter = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert limiter is not None
        assert limiter.rpm == 25

    def test_get_rate_limiter_returns_existing(self):
        """Second call for same provider returns same instance."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        limiter1 = get_rate_limiter(provider_name="cerebras", rpm=25)
        limiter2 = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert limiter1 is limiter2  # Same object

    def test_get_rate_limiter_different_providers(self):
        """Different providers get different limiters."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        cerebras = get_rate_limiter(provider_name="cerebras", rpm=25)
        groq = get_rate_limiter(provider_name="groq", rpm=30)

        assert cerebras is not groq
        assert cerebras.rpm == 25
        assert groq.rpm == 30

    def test_get_rate_limiter_rpm_mismatch_logs_warning(self):
        """Requesting same provider with different RPM logs warning."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        with patch("app.services.llm_clients.rate_limiter_registry.logger") as mock_logger:
            limiter1 = get_rate_limiter(provider_name="cerebras", rpm=25)
            limiter2 = get_rate_limiter(provider_name="cerebras", rpm=50)  # Different RPM

            # Should return existing limiter
            assert limiter1 is limiter2
            assert limiter1.rpm == 25  # First RPM wins

            # Should log warning
            mock_logger.warning.assert_called_once()
            call_args = mock_logger.warning.call_args
            assert "rpm_mismatch" in str(call_args)

    def test_reset_all_limiters(self):
        """reset_all_limiters clears all registered limiters."""
        from app.services.llm_clients.rate_limiter_registry import (
            get_rate_limiter,
            reset_all_limiters,
        )

        limiter1 = get_rate_limiter(provider_name="cerebras", rpm=25)
        reset_all_limiters()
        limiter2 = get_rate_limiter(provider_name="cerebras", rpm=25)

        assert limiter1 is not limiter2  # New instance after reset

    def test_get_limiter_stats(self):
        """get_limiter_stats returns stats for all registered limiters."""
        from app.services.llm_clients.rate_limiter_registry import (
            get_limiter_stats,
            get_rate_limiter,
        )

        get_rate_limiter(provider_name="cerebras", rpm=25)
        get_rate_limiter(provider_name="groq", rpm=30)

        stats = get_limiter_stats()

        assert "cerebras" in stats
        assert "groq" in stats
        assert stats["cerebras"]["rpm"] == 25
        assert stats["groq"]["rpm"] == 30

    @pytest.mark.asyncio
    async def test_concurrent_access_returns_same_limiter(self):
        """Multiple concurrent requests for same provider get same limiter."""
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        async def get_limiter():
            return get_rate_limiter(provider_name="cerebras", rpm=25)

        # Run 10 concurrent requests
        limiters = await asyncio.gather(*[get_limiter() for _ in range(10)])

        # All should be the same instance
        first = limiters[0]
        assert all(limiter is first for limiter in limiters)
```

#### Step 1.2: Implement Rate Limiter Registry

Create `backend/app/services/llm_clients/rate_limiter_registry.py`:

```python
"""
Global Rate Limiter Registry (F112).

Provides shared rate limiters per LLM provider to ensure concurrent
episode generations respect provider rate limits.

Usage:
    from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

    # In OpenAICompatibleClient.__init__
    self.rate_limiter = get_rate_limiter(
        provider_name="cerebras",
        rpm=25
    )
"""

import threading
from typing import Any

import structlog

from app.services.llm_clients.rate_limiter import RateLimiter

logger = structlog.get_logger(__name__)

# Global registry storage
_rate_limiters: dict[str, RateLimiter] = {}
_registry_lock = threading.Lock()


def get_rate_limiter(provider_name: str, rpm: int) -> RateLimiter:
    """
    Get or create a shared rate limiter for the given provider.

    Thread-safe: Uses lock for registry access.

    Args:
        provider_name: Unique provider identifier (e.g., "cerebras", "groq")
        rpm: Requests per minute limit (used only on first creation)

    Returns:
        Shared RateLimiter instance for this provider

    Note:
        If called with different RPM for existing provider, logs warning
        and returns existing limiter (first RPM wins).
    """
    # Implementation here - make tests pass
    pass


def reset_all_limiters() -> None:
    """
    Reset all rate limiters.

    Primarily for testing to ensure clean state between tests.
    """
    # Implementation here
    pass


def get_limiter_stats() -> dict[str, dict[str, Any]]:
    """
    Get statistics for all registered limiters.

    Returns:
        Dict mapping provider name to stats dict with:
        - rpm: Configured RPM limit
        - available_tokens: Currently available tokens
    """
    # Implementation here
    pass
```

#### Step 1.3: Run Tests - Verify RED (failing)

```bash
cd backend
pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py -v
```

All tests should FAIL (ImportError or assertion failures).

#### Step 1.4: Implement - Make Tests GREEN

Complete the implementation in `rate_limiter_registry.py` to make all tests pass.

#### Step 1.5: Run Tests - Verify GREEN

```bash
pytest tests/unit/services/llm_clients/test_rate_limiter_registry.py -v
```

All tests should PASS.

---

### Phase 2: Update OpenAICompatibleClient (RED → GREEN → REFACTOR)

#### Step 2.1: Write Tests FIRST

Add to `backend/tests/unit/services/llm_clients/test_openai_compatible_client.py`:

```python
class TestOpenAICompatibleClientSharedRateLimiter:
    """Tests for shared rate limiter integration (F112)."""

    @pytest.fixture(autouse=True)
    def reset_registry(self):
        """Reset registry before each test."""
        from app.services.llm_clients.rate_limiter_registry import reset_all_limiters
        reset_all_limiters()
        yield
        reset_all_limiters()

    def test_client_uses_shared_rate_limiter(self, mock_env_vars):
        """Client should use rate limiter from registry."""
        from app.services.llm_clients.openai_compatible_client import OpenAICompatibleClient
        from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

        client = OpenAICompatibleClient(
            model_name="llama-3.3-70b",
            api_key_env_var="CEREBRAS_API_KEY",
            base_url="https://api.cerebras.ai/v1",
            rate_limit_rpm=25,
            provider_name="cerebras",
        )

        # Get limiter from registry
        registry_limiter = get_rate_limiter("cerebras", 25)

        # Client should use same limiter
        assert client.rate_limiter is registry_limiter

    def test_multiple_clients_share_rate_limiter(self, mock_env_vars):
        """Multiple clients for same provider share rate limiter."""
        from app.services.llm_clients.openai_compatible_client import OpenAICompatibleClient

        client1 = OpenAICompatibleClient(
            model_name="llama-3.3-70b",
            api_key_env_var="CEREBRAS_API_KEY",
            base_url="https://api.cerebras.ai/v1",
            rate_limit_rpm=25,
            provider_name="cerebras",
        )

        client2 = OpenAICompatibleClient(
            model_name="llama-3.3-70b",
            api_key_env_var="CEREBRAS_API_KEY",
            base_url="https://api.cerebras.ai/v1",
            rate_limit_rpm=25,
            provider_name="cerebras",
        )

        assert client1.rate_limiter is client2.rate_limiter
```

#### Step 2.2: Modify OpenAICompatibleClient

Update `backend/app/services/llm_clients/openai_compatible_client.py`:

**Change line 137 from**:
```python
self.rate_limiter = RateLimiter(rpm=rate_limit_rpm)
```

**To**:
```python
from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

# In __init__, replace the RateLimiter instantiation:
self.rate_limiter = get_rate_limiter(
    provider_name=provider_name,
    rpm=rate_limit_rpm
)
```

Also remove the direct import of `RateLimiter` if no longer needed elsewhere in the file.

#### Step 2.3: Run Tests - Verify GREEN

```bash
pytest tests/unit/services/llm_clients/test_openai_compatible_client.py -v
```

---

### Phase 3: Update ArticleSummarizationService (RED → GREEN → REFACTOR)

#### Step 3.1: Write Tests FIRST

Add to `backend/tests/unit/services/test_article_summarization_service.py`:

```python
class TestParallelSummarization:
    """Tests for parallel article summarization (F112)."""

    @pytest.fixture
    def mock_llm_client(self):
        """Mock LLM client that returns summaries."""
        client = AsyncMock()
        client.chat_completion = AsyncMock(return_value={
            "content": "Test summary",
            "tokens_input": 100,
            "tokens_output": 50,
        })
        return client

    @pytest.fixture
    def mock_config_selector(self, session):
        """Mock LLM config selector."""
        selector = AsyncMock()
        selector.select_config = AsyncMock(return_value=MagicMock(
            provider_name="openai_compatible",
            model_name="llama-3.3-70b",
            api_key_env_var="CEREBRAS_API_KEY",
            additional_parameters={
                "base_url": "https://api.cerebras.ai/v1",
                "rate_limit_rpm": 25,
                "provider_name": "cerebras",
            },
        ))
        return selector

    @pytest.mark.asyncio
    async def test_summarize_articles_parallel_execution(
        self, session, mock_llm_client
    ):
        """Articles should be summarized in parallel."""
        # Setup: Create episode with 5 articles needing summarization
        # ...

        service = ArticleSummarizationService(session, llm_client=mock_llm_client)

        start_time = time.time()
        result = await service.summarize_articles_for_episode(
            episode_id=episode.episode_id,
            podcast=podcast,
            max_concurrent=5,
        )
        duration = time.time() - start_time

        # All 5 should be summarized
        assert result["summary_count"] == 5

        # Should complete faster than sequential (5 * delay)
        # If mock has 0.1s delay, parallel should be ~0.1s, not 0.5s
        assert mock_llm_client.chat_completion.call_count == 5

    @pytest.mark.asyncio
    async def test_summarize_articles_respects_max_concurrent(
        self, session, mock_llm_client
    ):
        """max_concurrent parameter limits parallel execution."""
        # Add delay to mock to detect concurrency
        call_times = []

        async def delayed_response(*args, **kwargs):
            call_times.append(time.time())
            await asyncio.sleep(0.1)
            return {"content": "Summary", "tokens_input": 100, "tokens_output": 50}

        mock_llm_client.chat_completion = delayed_response

        service = ArticleSummarizationService(session, llm_client=mock_llm_client)

        await service.summarize_articles_for_episode(
            episode_id=episode.episode_id,
            podcast=podcast,
            max_concurrent=2,  # Only 2 at a time
        )

        # With 5 articles and max_concurrent=2:
        # - Batch 1: articles 0,1 start at t=0
        # - Batch 2: articles 2,3 start at t=0.1
        # - Batch 3: article 4 starts at t=0.2
        # Verify timing shows batched execution
        # ...

    @pytest.mark.asyncio
    async def test_summarize_articles_handles_partial_failure(
        self, session, mock_llm_client
    ):
        """Partial failures don't block other articles."""
        call_count = 0

        async def sometimes_fail(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise Exception("LLM Error")
            return {"content": "Summary", "tokens_input": 100, "tokens_output": 50}

        mock_llm_client.chat_completion = sometimes_fail

        service = ArticleSummarizationService(session, llm_client=mock_llm_client)

        result = await service.summarize_articles_for_episode(
            episode_id=episode.episode_id,
            podcast=podcast,
        )

        # 4 succeed, 1 fails
        assert result["summary_count"] == 4
        assert result.get("error_count", 0) == 1

    @pytest.mark.asyncio
    async def test_summarize_articles_uses_llm_config_selector(
        self, session, mock_config_selector
    ):
        """Service should use LLM config selector when no client provided."""
        with patch(
            "app.services.article_summarization_service.LLMConfigSelector",
            return_value=mock_config_selector,
        ):
            with patch(
                "app.services.article_summarization_service.create_llm_client"
            ) as mock_create:
                mock_create.return_value = AsyncMock(
                    chat_completion=AsyncMock(return_value={
                        "content": "Summary",
                        "tokens_input": 100,
                        "tokens_output": 50,
                    })
                )

                service = ArticleSummarizationService(session)  # No client provided

                await service.summarize_articles_for_episode(
                    episode_id=episode.episode_id,
                    podcast=podcast,
                )

                # Should have called config selector with correct context
                mock_config_selector.select_config.assert_called_with(
                    usage_context="article_summarization"
                )
```

#### Step 3.2: Implement Parallel Summarization

Modify `backend/app/services/article_summarization_service.py`:

1. Add imports at top:
```python
import asyncio
from app.services.llm_client_factory import create_llm_client
from app.services.llm_config_selector import LLMConfigSelector
```

2. Update `__init__` to support LLM config selection:
```python
def __init__(
    self,
    session: AsyncSession,
    llm_client: Any = None,
) -> None:
    self.session = session
    self._llm_client = llm_client  # Renamed to private
    self._llm_client_initialized = llm_client is not None
    self.prompt_service = PromptTemplateService(session)
    self.config_service = ConfigService(session)
```

3. Add method to get/create LLM client:
```python
async def _get_llm_client(self) -> Any:
    """Get or create LLM client using config selector."""
    if not self._llm_client_initialized:
        config_selector = LLMConfigSelector(self.session)
        config = await config_selector.select_config(
            usage_context="article_summarization"
        )
        if config:
            self._llm_client = create_llm_client(config)
        else:
            # Fallback to Ollama for backwards compatibility
            from app.services.llm_clients.ollama_client import OllamaClient
            self._llm_client = OllamaClient(
                model_name="gemma3:12b",
                api_endpoint=settings.OLLAMA_URL,
            )
        self._llm_client_initialized = True
    return self._llm_client
```

4. Rewrite `summarize_articles_for_episode` for parallel execution:
```python
async def summarize_articles_for_episode(
    self,
    episode_id: int,
    podcast: Podcast,
    max_concurrent: int = 5,
) -> dict[str, Any]:
    """
    Summarize all articles linked to an episode IN PARALLEL.

    Args:
        episode_id: Episode ID
        podcast: Podcast with description_llm and content_areas
        max_concurrent: Maximum concurrent summarization tasks

    Returns:
        Dict with summary_count, skipped_count, and error_count
    """
    # Get articles...
    # Build list of (classification, article) tuples needing summarization
    # Create semaphore for concurrency control
    # Use asyncio.gather with return_exceptions=True
    # Process results
    # Commit and return counts
```

#### Step 3.3: Run All Tests

```bash
# Unit tests
pytest tests/unit/services/test_article_summarization_service.py -v

# All unit tests
pytest tests/unit/ -v

# Integration tests (if any)
pytest tests/integration/services/test_parallel_summarization.py -v
```

---

### Phase 4: Create Seed Data

Create `database/seed/023_f112_article_summarization_config.sql`:

```sql
-- F112: LLM Configuration for Article Summarization
-- Enables parallel article summarization with rate-limited providers

INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    api_key_env_var,
    additional_parameters,
    priority,
    is_active
) VALUES (
    'Cerebras llama-3.3-70b - Article Summarization',
    'openai_compatible',
    'llama-3.3-70b',
    'article_summarization',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras", "max_retries": 3}',
    0,
    true
) ON CONFLICT (config_name) DO UPDATE SET
    provider_name = EXCLUDED.provider_name,
    model_name = EXCLUDED.model_name,
    usage_context = EXCLUDED.usage_context,
    additional_parameters = EXCLUDED.additional_parameters,
    is_active = EXCLUDED.is_active;
```

---

## 3. Verification Checklist

After implementation, verify:

- [ ] All unit tests pass: `pytest tests/unit/ -v`
- [ ] All integration tests pass: `pytest tests/integration/ -v`
- [ ] Test coverage ≥ 90% for new code
- [ ] No linting errors: `ruff check app/`
- [ ] No type errors: `mypy app/`
- [ ] Seed data is idempotent (can run multiple times)

---

## 4. Implementation Report

After completing implementation, create `docs/reports/F112-implementation-report.md` with:

1. **Summary**: What was implemented
2. **Files Changed**: List of all files created/modified
3. **Test Results**: Screenshot or output of test runs
4. **Performance Comparison**: Before/after timing if possible
5. **Issues Encountered**: Any blockers or deviations from design
6. **Notes for Reviewer**: Anything the code reviewer should know

---

## 5. Coding Standards Reminders

- **Async/Await**: All database and LLM operations must be async
- **Type Hints**: All functions must have complete type hints
- **Docstrings**: All public functions need docstrings
- **Structured Logging**: Use `structlog` with key-value pairs
- **Error Handling**: Never swallow exceptions silently
- **No TODOs**: Complete implementations only
