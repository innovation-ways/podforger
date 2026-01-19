# Implementation Prompt: F110 - OpenAI-Compatible LLM Client

**Feature ID**: F110
**Design Document**: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
**Target Agent**: AI Backend Implementation Agent
**Created**: 2026-01-19
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - New integration with external LLM providers
- **Agent**: Backend Implementation Agent
- **TDD Requirement**: All code must be test-driven
- **Coverage Target**: 85%+ test coverage

**Reference Documents**:
- Design Document: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
- Backend Implementation Agent: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`
- Existing LLM Clients: `backend/app/services/llm_clients/`

---

## Mission

You are an **AI Backend Implementation Agent** tasked with implementing the OpenAI-Compatible LLM Client for PodForger. This client enables connection to Cerebras, Groq, and any other OpenAI-compatible API provider.

**Your Goal**: Implement a robust, rate-limited LLM client with automatic fallback and Langfuse observability.

---

## Required Reading (Before Implementation)

Read these documents completely:

1. **Design Document**: `docs/design/DD-F110-OpenAI-Compatible-LLM-Client.md`
2. **CLAUDE.md**: PodForger coding guidelines
3. **Existing OpenAI Client**: `backend/app/services/llm_clients/openai_client.py`
4. **LLM Config Selector**: `backend/app/services/llm_config_selector.py`
5. **LLM Client Factory**: `backend/app/services/llm_client_factory.py`
6. **LLM Models**: `backend/app/models/llm.py`

---

## Implementation Requirements

### Files to Create

1. **`backend/app/services/llm_clients/openai_compatible_client.py`**
   - Main OpenAI-compatible client implementation
   - Built-in rate limiting with token bucket
   - Exponential backoff on 429 errors
   - Langfuse integration for tracing
   - Health check endpoint

2. **`backend/app/services/llm_clients/rate_limiter.py`**
   - Token bucket rate limiter class
   - Async-safe with asyncio.Lock

3. **`database/seed/022_f110_openai_compatible_providers.sql`**
   - Seed data for Cerebras and Groq configurations
   - Configuration for rate limiting

### Files to Modify

1. **`backend/app/services/llm_clients/__init__.py`**
   - Export `OpenAICompatibleClient`

2. **`backend/app/services/llm_client_factory.py`**
   - Add `openai_compatible` provider support

3. **`backend/app/models/llm.py`**
   - Add `OPENAI_COMPATIBLE = "openai_compatible"` to LLMProvider enum

4. **`backend/.env.example`**
   - Add `CEREBRAS_API_KEY` and `GROQ_API_KEY` placeholders

### Test Files to Create

1. **`backend/tests/unit/services/llm_clients/test_openai_compatible_client.py`**
   - Unit tests with mocked API responses
   - Test rate limiting behavior
   - Test exponential backoff
   - Test JSON mode

2. **`backend/tests/unit/services/llm_clients/test_rate_limiter.py`**
   - Unit tests for token bucket algorithm

3. **`backend/tests/integration/services/test_openai_compatible_integration.py`**
   - Integration tests for provider fallback
   - Tests with real database configurations

---

## Test-Driven Development (TDD) - MANDATORY

### Phase 1: RED - Write Failing Tests First

Write tests BEFORE implementation. Start with these test cases:

#### Test Case 1: Successful Chat Completion (Mocked)
```python
@pytest.mark.asyncio
async def test_chat_completion_success():
    """Test successful chat completion with mocked HTTP response"""
    # Mock the httpx response
    mock_response = MockResponse(
        status_code=200,
        json_data={
            "choices": [{"message": {"content": '{"result": "test"}'}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50}
        }
    )

    with patch('httpx.AsyncClient.post', return_value=mock_response):
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.test.com/v1",
            rate_limit_rpm=25,
            provider_name="test"
        )

        result = await client.chat_completion([
            {"role": "user", "content": "test prompt"}
        ])

        assert result["content"] == '{"result": "test"}'
        assert result["tokens_input"] == 100
        assert result["tokens_output"] == 50
```

#### Test Case 2: Rate Limiter Token Bucket
```python
@pytest.mark.asyncio
async def test_rate_limiter_blocks_when_exhausted():
    """Test rate limiter blocks requests when tokens exhausted"""
    limiter = RateLimiter(rpm=2)  # 2 requests per minute

    # Consume all tokens
    assert await limiter.acquire(timeout=0.1) is True
    assert await limiter.acquire(timeout=0.1) is True

    # Third request should fail (no tokens)
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(limiter.acquire(), timeout=0.1)
```

#### Test Case 3: Exponential Backoff on 429
```python
@pytest.mark.asyncio
async def test_exponential_backoff_on_rate_limit():
    """Test exponential backoff when receiving 429 errors"""
    # First 2 calls return 429, third succeeds
    call_count = 0
    async def mock_request():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise RateLimitError("Rate limited")
        return {"content": "success", "tokens_input": 10, "tokens_output": 5}

    # Verify backoff timing and eventual success
    pass
```

#### Test Case 4: JSON Response Format
```python
@pytest.mark.asyncio
async def test_json_response_format_requested():
    """Test that JSON response format is properly configured"""
    # Verify request includes response_format: {"type": "json_object"}
    pass
```

#### Test Case 5: Health Check
```python
@pytest.mark.asyncio
async def test_health_check_success():
    """Test health check returns healthy status"""
    pass

@pytest.mark.asyncio
async def test_health_check_failure():
    """Test health check handles provider errors"""
    pass
```

#### Test Case 6: Langfuse Integration
```python
@pytest.mark.asyncio
async def test_langfuse_trace_created():
    """Test Langfuse trace is created for requests"""
    # Mock Langfuse client, verify trace() and generation() called
    pass
```

Run tests to verify they fail:
```bash
pytest backend/tests/unit/services/llm_clients/test_openai_compatible_client.py -v
# Should show failures - no implementation yet
```

---

### Phase 2: GREEN - Implement Minimal Code

Implement the following classes:

#### RateLimiter Class
```python
# backend/app/services/llm_clients/rate_limiter.py

import asyncio
import time
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)


class RateLimiter:
    """
    Token bucket rate limiter for API requests.

    Implements a simple token bucket algorithm where:
    - Bucket has a maximum of `rpm` tokens
    - Tokens refill at rate of `rpm` per minute
    - Each request consumes 1 token
    """

    def __init__(self, rpm: int) -> None:
        """
        Initialize rate limiter.

        Args:
            rpm: Maximum requests per minute
        """
        self.rpm = rpm
        self.tokens = float(rpm)
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, timeout: Optional[float] = 60.0) -> bool:
        """
        Acquire a token, blocking if necessary.

        Args:
            timeout: Maximum time to wait for a token (seconds)

        Returns:
            True if token acquired

        Raises:
            asyncio.TimeoutError: If timeout exceeded
        """
        start_time = time.monotonic()

        while True:
            async with self._lock:
                self._refill()
                if self.tokens >= 1:
                    self.tokens -= 1
                    return True

            # Calculate wait time
            elapsed = time.monotonic() - start_time
            if timeout is not None and elapsed >= timeout:
                raise asyncio.TimeoutError("Rate limit timeout")

            # Wait for token refill
            wait_time = 60.0 / self.rpm
            remaining_timeout = None if timeout is None else timeout - elapsed
            await asyncio.sleep(min(wait_time, remaining_timeout or wait_time))

    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self.last_refill

        # Calculate tokens to add
        tokens_to_add = (elapsed / 60.0) * self.rpm
        self.tokens = min(self.rpm, self.tokens + tokens_to_add)
        self.last_refill = now

    def available_tokens(self) -> int:
        """Return number of available tokens."""
        return int(self.tokens)
```

#### OpenAICompatibleClient Class
```python
# backend/app/services/llm_clients/openai_compatible_client.py

import os
import random
import time
from typing import Any, Optional

import structlog
from openai import AsyncOpenAI, RateLimitError as OpenAIRateLimitError

from app.services.llm_clients.rate_limiter import RateLimiter

logger = structlog.get_logger(__name__)


class RateLimitExceededError(Exception):
    """Raised when rate limit exceeded after max retries."""
    pass


class ProviderError(Exception):
    """Raised when provider returns non-retryable error."""
    pass


class OpenAICompatibleClient:
    """
    Generic client for OpenAI-compatible APIs.

    Supports Cerebras, Groq, Together AI, DeepInfra, and any provider
    implementing the OpenAI Chat Completions API standard.

    Features:
    - Custom base_url for any compatible provider
    - Built-in rate limiting with token bucket algorithm
    - Exponential backoff on 429 errors
    - Langfuse tracing for observability
    - Health check endpoint
    """

    def __init__(
        self,
        model_name: str,
        api_key_env_var: str,
        base_url: str,
        rate_limit_rpm: int = 25,
        provider_name: str = "unknown",
        langfuse_client: Optional[Any] = None,
        max_retries: int = 3,
        backoff_base: float = 2.0,
    ) -> None:
        """
        Initialize OpenAI-compatible client.

        Args:
            model_name: Model identifier (e.g., 'llama3.1-8b')
            api_key_env_var: Environment variable containing API key
            base_url: Provider API base URL
            rate_limit_rpm: Requests per minute limit
            provider_name: Human-readable provider name for logging
            langfuse_client: Optional Langfuse client for tracing
            max_retries: Maximum retries on rate limit errors
            backoff_base: Base for exponential backoff calculation
        """
        self.model_name = model_name
        self.base_url = base_url
        self.provider_name = provider_name
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.langfuse = langfuse_client

        # Get API key
        api_key = os.getenv(api_key_env_var)
        if not api_key:
            raise ValueError(f"API key not found: {api_key_env_var}")

        # Initialize OpenAI client with custom base URL
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
        )

        # Initialize rate limiter
        self.rate_limiter = RateLimiter(rpm=rate_limit_rpm)

        logger.info(
            "Initialized OpenAI-compatible client",
            provider=provider_name,
            model=model_name,
            base_url=base_url,
            rate_limit_rpm=rate_limit_rpm,
        )

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2500,
        response_format: str = "json",
    ) -> dict[str, Any]:
        """
        Call chat completion API with rate limiting and backoff.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            response_format: 'json' for JSON mode, 'text' for plain text

        Returns:
            Dict with 'content', 'tokens_input', 'tokens_output'

        Raises:
            RateLimitExceededError: If rate limit exceeded after max retries
            ProviderError: If provider returns non-retryable error
        """
        # Acquire rate limit token
        await self.rate_limiter.acquire()

        # Create Langfuse trace if available
        trace = None
        generation = None
        if self.langfuse:
            trace = self.langfuse.trace(
                name=f"llm-{self.provider_name}",
                metadata={
                    "provider": self.provider_name,
                    "model": self.model_name,
                    "base_url": self.base_url,
                }
            )
            generation = trace.generation(
                name="chat_completion",
                model=self.model_name,
                input=messages,
            )

        try:
            result = await self._request_with_backoff(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format,
            )

            # End Langfuse generation
            if generation:
                generation.end(
                    output=result["content"],
                    usage={
                        "input": result["tokens_input"],
                        "output": result["tokens_output"],
                    }
                )

            return result

        except Exception as e:
            if generation:
                generation.end(status_message=str(e), level="ERROR")
            raise

    async def _request_with_backoff(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        response_format: str,
    ) -> dict[str, Any]:
        """Make request with exponential backoff on rate limit."""
        last_error = None

        for attempt in range(self.max_retries):
            try:
                return await self._make_request(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            except OpenAIRateLimitError as e:
                last_error = e
                if attempt == self.max_retries - 1:
                    logger.warning(
                        "Max retries exceeded on rate limit",
                        provider=self.provider_name,
                        model=self.model_name,
                        attempts=self.max_retries,
                    )
                    raise RateLimitExceededError(
                        f"Rate limit exceeded after {self.max_retries} retries"
                    ) from e

                # Exponential backoff with jitter
                wait_time = (self.backoff_base ** attempt) + random.uniform(0, 1)
                logger.info(
                    "Rate limited, backing off",
                    provider=self.provider_name,
                    attempt=attempt + 1,
                    wait_time=wait_time,
                )
                await asyncio.sleep(wait_time)

        raise RateLimitExceededError("Unexpected: exited retry loop") from last_error

    async def _make_request(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        max_tokens: int,
        response_format: str,
    ) -> dict[str, Any]:
        """Make single API request."""
        kwargs: dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}

        start_time = time.monotonic()
        response = await self.client.chat.completions.create(**kwargs)
        latency_ms = int((time.monotonic() - start_time) * 1000)

        logger.debug(
            "LLM request completed",
            provider=self.provider_name,
            model=self.model_name,
            latency_ms=latency_ms,
            tokens_input=response.usage.prompt_tokens,
            tokens_output=response.usage.completion_tokens,
        )

        return {
            "content": response.choices[0].message.content,
            "tokens_input": response.usage.prompt_tokens,
            "tokens_output": response.usage.completion_tokens,
        }

    async def health_check(self) -> dict[str, Any]:
        """
        Check provider health with a minimal request.

        Returns:
            Dict with 'healthy', 'latency_ms', 'provider', 'error' (if unhealthy)
        """
        try:
            start_time = time.monotonic()
            await self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1,
            )
            latency_ms = int((time.monotonic() - start_time) * 1000)

            return {
                "healthy": True,
                "latency_ms": latency_ms,
                "provider": self.provider_name,
            }
        except Exception as e:
            return {
                "healthy": False,
                "latency_ms": None,
                "provider": self.provider_name,
                "error": str(e),
            }
```

Run tests again to verify they pass:
```bash
pytest backend/tests/unit/services/llm_clients/test_openai_compatible_client.py -v
# Should now pass
```

---

### Phase 3: REFACTOR - Improve Quality

After tests pass:
1. Add comprehensive docstrings
2. Add type hints everywhere
3. Improve error messages
4. Add logging at appropriate levels
5. Ensure code follows PodForger patterns

---

## Integration with Existing Code

### Update LLMProvider Enum

```python
# backend/app/models/llm.py

class LLMProvider(str, enum.Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OPENAI_COMPATIBLE = "openai_compatible"  # ADD THIS
```

### Update LLM Client Factory

```python
# backend/app/services/llm_client_factory.py

from app.services.llm_clients.openai_compatible_client import OpenAICompatibleClient

def create_llm_client(config: LLMConfiguration) -> Any:
    """Create LLM client based on configuration."""

    if config.provider == LLMProvider.OPENAI_COMPATIBLE:
        model_config = config.model_config or {}
        return OpenAICompatibleClient(
            model_name=config.model_name,
            api_key_env_var=config.api_key_env_var,
            base_url=model_config.get("base_url"),
            rate_limit_rpm=model_config.get("rate_limit_rpm", 25),
            provider_name=model_config.get("provider_name", "unknown"),
        )
    # ... existing provider handling
```

---

## Critical Verification Checklist

### Code Quality
- [ ] All tests pass: `pytest backend/tests/unit/services/llm_clients/ -v`
- [ ] Test coverage >= 85%: `pytest --cov=backend/app/services/llm_clients --cov-report=term-missing`
- [ ] No linting errors: `ruff check backend/app/services/llm_clients/`
- [ ] No type errors: `mypy backend/app/services/llm_clients/`
- [ ] Security scan clean: `bandit -r backend/app/services/llm_clients/`

### Functionality
- [ ] Client can make requests to mocked API
- [ ] Rate limiter enforces RPM limit
- [ ] Exponential backoff works on 429 errors
- [ ] JSON response format correctly requested
- [ ] Health check returns status
- [ ] Langfuse traces created (when client provided)

### Integration
- [ ] LLMProvider enum updated
- [ ] LLM client factory handles openai_compatible
- [ ] Seed data created and idempotent
- [ ] Environment variables documented

---

## Forbidden Practices

- NEVER hardcode API keys or base URLs
- NEVER skip rate limiting in production code
- NEVER ignore 429 errors without backoff
- NEVER log API keys or sensitive data
- NEVER use blocking calls (sync) in async context

---

## Output Deliverables

1. **Working Code**: All files listed above
2. **Unit Tests**: Comprehensive tests with mocks
3. **Integration Tests**: Provider fallback tests
4. **Seed Data**: `database/seed/022_f110_openai_compatible_providers.sql`
5. **Implementation Report**: `docs/reports/F110-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:

- All tests pass (100% pass rate)
- Test coverage >= 85%
- No linting/type errors
- No security vulnerabilities
- Seed data is idempotent
- Implementation report is complete

---

**Prompt End**
