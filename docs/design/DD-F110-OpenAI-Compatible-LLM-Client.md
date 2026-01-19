# F110 - OpenAI-Compatible LLM Client

**Feature ID**: F110
**Version**: 1.0
**Last Updated**: 2026-01-19
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (new integration with external service)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - New integration with external LLM providers
- **Agent Responsible**: Design Architect Agent (Phase 1 - Workflow A)
- **Contract-First Development**: No new API endpoints, internal service addition only
- **Expected Outputs**:
  - This design document
  - New LLM client implementation
  - Seed SQL for llm_configurations + podforger_config
  - Unit tests with mocked API responses
  - Integration tests

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Current LLM Clients: `backend/app/services/llm_clients/`
- LLM Config Selector: `backend/app/services/llm_config_selector.py`
- Migration Strategy: `docs/LLM_PROVIDER_MIGRATION_STRATEGY.md`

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

PodForger currently supports three LLM providers: Ollama (local), OpenAI, and Anthropic. For production scaling, we need support for cost-effective cloud LLM providers that offer **free tiers** suitable for indie developers.

F110 adds a **generic OpenAI-compatible client** that can connect to any provider implementing the OpenAI Chat Completions API standard. This includes:

- **Cerebras** - 1M tokens/day free tier, ~30 RPM limit
- **Groq** - 500K-1M tokens/day free tier
- **Together AI** - Pay-as-you-go with competitive pricing
- **DeepInfra** - Pay-as-you-go with cheap pricing
- **Any future OpenAI-compatible provider**

The implementation provides:
- **Single client** supporting multiple providers via `base_url` configuration
- **Rate limiting** with token bucket algorithm to stay within provider limits
- **Exponential backoff** on 429 (rate limit) errors
- **Automatic fallback** to next priority provider when rate limited
- **Provider health checks** for monitoring availability
- **Langfuse integration** for observability (mandatory)
- **Easy reversion** to local Ollama via database configuration change

### Feature ID
- **ID**: F110
- **Phase**: Phase 5 (Production Readiness)
- **Priority**: HIGH (enables production deployment)
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - Existing LLM infrastructure (llm_configurations table, LLMConfigSelector)
  - Langfuse integration (existing)
- **Blocks**:
  - Production deployment with cloud LLM

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [ ] Database (PostgreSQL) - Seed data only, no schema changes
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Migration Strategy**: `docs/LLM_PROVIDER_MIGRATION_STRATEGY.md`
- **Pricing Research**: `docs/reports/LLM_API_PROVIDERS_PRICING_RESEARCH_2025.md`
- **Current LLM Clients**: `backend/app/services/llm_clients/`
- **LLM Config Selector**: `backend/app/services/llm_config_selector.py`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No database schema changes (existing llm_configurations table is sufficient)

The existing `llm_configurations` table already supports:
- `provider` field for provider name
- `model_name` field for model identifier
- `api_key_env_var` field for environment variable name
- `usage_context` field for context-based selection
- `priority` field for fallback ordering
- `is_active` field for enabling/disabling

New providers are added via **seed data only**.

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No API endpoint changes

This feature is purely internal. The existing episode generation and classification services will automatically use the new provider when configured with higher priority.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Seed data for new LLM provider configurations

---

### 4.1 Seed SQL File

#### File Details
- **File Name**: `022_f110_openai_compatible_providers.sql`
- **Location**: `database/seed/`

#### Provider Isolation Strategy

**Problem**: Classification generates ~20+ LLM requests per episode. If classification and script generation share the same provider, classification could exhaust the rate limit and starve script generation.

**Solution**: Use different primary providers for different usage contexts:

| Usage Context | Primary Provider | Model | Fallback Provider |
|---------------|-----------------|-------|-------------------|
| `classification` | **Groq** (priority 10) | llama-3.1-8b-instant | Cerebras (priority 20) |
| `content_extraction` | **Groq** (priority 10) | llama-3.1-8b-instant | Cerebras (priority 20) |
| `script_generation` | **Cerebras** (priority 10) | llama-3.3-70b | Groq (priority 20) |
| `topic_generation` | **Cerebras** (priority 10) | llama-3.3-70b | Groq (priority 20) |
| `default` | **Cerebras** (priority 10) | llama-3.3-70b | Groq (priority 20) |

**Benefits**:
- **No resource competition** - Each provider has separate free tier limits
- **Optimal model selection** - Fast 8B model for classification, quality 70B for scripts
- **Built-in redundancy** - Each provider is the other's fallback
- **Both free tiers** - Groq (~500K tokens/day) + Cerebras (~1M tokens/day)

#### Seed SQL Content
```sql
-- F110: OpenAI-Compatible LLM Provider Configurations
-- Description: Adds Cerebras and Groq with provider isolation by usage context
-- Strategy: Groq for high-volume classification, Cerebras for quality script generation
-- Idempotent: Can be run multiple times safely

-- =============================================================================
-- GROQ as PRIMARY for classification/extraction (high volume, fast model)
-- =============================================================================
INSERT INTO llm_configurations (
    provider, model_name, api_key_env_var, usage_context, priority,
    model_config, cost_per_1k_input, cost_per_1k_output, is_active
)
VALUES
    -- Groq PRIMARY for classification (priority 10)
    ('openai_compatible', 'llama-3.1-8b-instant', 'GROQ_API_KEY', 'classification', 10,
     '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
     0.0, 0.0, false),
    -- Groq PRIMARY for content_extraction (priority 10)
    ('openai_compatible', 'llama-3.1-8b-instant', 'GROQ_API_KEY', 'content_extraction', 10,
     '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
     0.0, 0.0, false)
ON CONFLICT (provider, model_name, usage_context) DO UPDATE
SET model_config = EXCLUDED.model_config,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    cost_per_1k_input = EXCLUDED.cost_per_1k_input,
    cost_per_1k_output = EXCLUDED.cost_per_1k_output;

-- =============================================================================
-- CEREBRAS as PRIMARY for script/topic generation (quality model)
-- =============================================================================
INSERT INTO llm_configurations (
    provider, model_name, api_key_env_var, usage_context, priority,
    model_config, cost_per_1k_input, cost_per_1k_output, is_active
)
VALUES
    -- Cerebras PRIMARY for script_generation (priority 10)
    ('openai_compatible', 'llama-3.3-70b', 'CEREBRAS_API_KEY', 'script_generation', 10,
     '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
     0.0, 0.0, false),
    -- Cerebras PRIMARY for topic_generation (priority 10)
    ('openai_compatible', 'llama-3.3-70b', 'CEREBRAS_API_KEY', 'topic_generation', 10,
     '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
     0.0, 0.0, false),
    -- Cerebras PRIMARY for default (priority 10)
    ('openai_compatible', 'llama-3.3-70b', 'CEREBRAS_API_KEY', 'default', 10,
     '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
     0.0, 0.0, false)
ON CONFLICT (provider, model_name, usage_context) DO UPDATE
SET model_config = EXCLUDED.model_config,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    cost_per_1k_input = EXCLUDED.cost_per_1k_input,
    cost_per_1k_output = EXCLUDED.cost_per_1k_output;

-- =============================================================================
-- CEREBRAS as FALLBACK for classification/extraction (priority 20)
-- =============================================================================
INSERT INTO llm_configurations (
    provider, model_name, api_key_env_var, usage_context, priority,
    model_config, cost_per_1k_input, cost_per_1k_output, is_active
)
VALUES
    ('openai_compatible', 'llama3.1-8b', 'CEREBRAS_API_KEY', 'classification', 20,
     '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
     0.0, 0.0, false),
    ('openai_compatible', 'llama3.1-8b', 'CEREBRAS_API_KEY', 'content_extraction', 20,
     '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
     0.0, 0.0, false)
ON CONFLICT (provider, model_name, usage_context) DO UPDATE
SET model_config = EXCLUDED.model_config,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    cost_per_1k_input = EXCLUDED.cost_per_1k_input,
    cost_per_1k_output = EXCLUDED.cost_per_1k_output;

-- =============================================================================
-- GROQ as FALLBACK for script/topic generation (priority 20)
-- =============================================================================
INSERT INTO llm_configurations (
    provider, model_name, api_key_env_var, usage_context, priority,
    model_config, cost_per_1k_input, cost_per_1k_output, is_active
)
VALUES
    ('openai_compatible', 'llama-3.3-70b-versatile', 'GROQ_API_KEY', 'script_generation', 20,
     '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
     0.0, 0.0, false),
    ('openai_compatible', 'llama-3.3-70b-versatile', 'GROQ_API_KEY', 'topic_generation', 20,
     '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
     0.0, 0.0, false),
    ('openai_compatible', 'llama-3.3-70b-versatile', 'GROQ_API_KEY', 'default', 20,
     '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
     0.0, 0.0, false)
ON CONFLICT (provider, model_name, usage_context) DO UPDATE
SET model_config = EXCLUDED.model_config,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    cost_per_1k_input = EXCLUDED.cost_per_1k_input,
    cost_per_1k_output = EXCLUDED.cost_per_1k_output;

-- =============================================================================
-- Rate limiting and 429 error handling configuration
-- =============================================================================
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('llm', 'openai_compatible_default_rpm', '25', 'integer',
     'Default rate limit (requests per minute) for OpenAI-compatible providers. Set below actual limit (30) for safety margin.', true),
    ('llm', 'openai_compatible_backoff_base', '2.0', 'float',
     'Base for exponential backoff on 429 rate limit errors. Wait time = base^attempt + jitter', true),
    ('llm', 'openai_compatible_backoff_max_retries', '3', 'integer',
     'Maximum retries on 429 before falling back to next provider', true),
    ('llm', 'openai_compatible_health_check_interval', '300', 'integer',
     'Interval in seconds between provider health checks', true),
    ('llm', 'openai_compatible_backoff_jitter_max', '1.0', 'float',
     'Maximum jitter (seconds) added to backoff to prevent thundering herd', true)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;
```

#### Seed Data Testing
- [ ] Seed file is idempotent (uses ON CONFLICT)
- [ ] Seed file tested manually
- [ ] Seed file can be run multiple times without errors
- [ ] Seed data appears correctly in database
- [ ] Configurations are `is_active = false` by default (opt-in activation)

---

### 4.2 Environment Variables

**New Environment Variables**:

| Variable Name | Required | Default | Description |
|---------------|----------|---------|-------------|
| CEREBRAS_API_KEY | No | - | API key for Cerebras (enable configs to use) |
| GROQ_API_KEY | No | - | API key for Groq (enable configs to use) |

**Configuration Documentation**:
- [ ] Add to `.env.example`
- [ ] Document in deployment guide

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/llm_clients/test_openai_compatible_client.py`

**Test Cases Required**:

#### Test Case 1: Successful Chat Completion
```python
@pytest.mark.asyncio
async def test_chat_completion_success():
    """Test successful chat completion with mocked response"""
    # Arrange
    mock_response = {
        "choices": [{"message": {"content": '{"result": "test"}'}}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 50}
    }

    with patch.object(httpx.AsyncClient, 'post', return_value=mock_response):
        client = OpenAICompatibleClient(
            model_name="llama3.1-8b",
            api_key_env_var="TEST_API_KEY",
            base_url="https://api.cerebras.ai/v1",
            rate_limit_rpm=25
        )

        # Act
        result = await client.chat_completion([
            {"role": "user", "content": "test"}
        ])

        # Assert
        assert result["content"] == '{"result": "test"}'
        assert result["tokens_input"] == 100
        assert result["tokens_output"] == 50
```

#### Test Case 2: Rate Limit Handling (429 Response)
```python
@pytest.mark.asyncio
async def test_rate_limit_backoff():
    """Test exponential backoff on 429 rate limit error"""
    # Should retry with exponential backoff, then succeed
    pass
```

#### Test Case 3: Rate Limiter Token Bucket
```python
@pytest.mark.asyncio
async def test_rate_limiter_enforces_rpm():
    """Test that rate limiter prevents exceeding RPM limit"""
    # Rapidly fire requests, verify rate limiting kicks in
    pass
```

#### Test Case 4: JSON Mode
```python
@pytest.mark.asyncio
async def test_json_response_format():
    """Test JSON response format is properly requested"""
    pass
```

#### Test Case 5: Provider Health Check
```python
@pytest.mark.asyncio
async def test_health_check_success():
    """Test provider health check returns healthy status"""
    pass

@pytest.mark.asyncio
async def test_health_check_failure():
    """Test provider health check handles failures gracefully"""
    pass
```

#### Test Case 6: Langfuse Integration
```python
@pytest.mark.asyncio
async def test_langfuse_tracing():
    """Test that Langfuse trace is created for each request"""
    pass
```

**Additional Test Cases**:
- [ ] Test with valid input (happy path)
- [ ] Test with invalid API key (401 error)
- [ ] Test with server error (500 error)
- [ ] Test rate limiter token bucket algorithm
- [ ] Test exponential backoff timing
- [ ] Test max retries exceeded scenario
- [ ] Test JSON mode vs text mode
- [ ] Test health check endpoint

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/services/test_openai_compatible_integration.py`

**Test Cases Required**:
- [ ] Test LLMConfigSelector selects openai_compatible provider
- [ ] Test fallback to next provider on rate limit
- [ ] Test graceful degradation to Ollama
- [ ] Test with real database configurations

---

### 5.3 Graceful Degradation Tests

**Test File**: `backend/tests/integration/services/test_llm_fallback_integration.py`

**Test Cases Required (Reflecting Provider Isolation)**:

For **classification** (Groq primary, Cerebras fallback):
- [ ] Test Groq 429 with retry success
- [ ] Test Groq 429 x3 -> falls back to Cerebras
- [ ] Test Groq + Cerebras unavailable -> falls back to Ollama

For **script_generation** (Cerebras primary, Groq fallback):
- [ ] Test Cerebras 429 with retry success
- [ ] Test Cerebras 429 x3 -> falls back to Groq
- [ ] Test Cerebras + Groq unavailable -> falls back to Ollama

General:
- [ ] Test fallback preserves request parameters
- [ ] Test fallback logs warning for monitoring
- [ ] Test AllProvidersFailedError when all providers fail

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: API keys stored in environment variables
- [x] **Input Validation**: Validate model_config JSON schema
- [x] **Output Sanitization**: Parse JSON responses safely

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| base_url | Must be valid HTTPS URL |
| rate_limit_rpm | Integer 1-1000 |
| provider_name | Alphanumeric, max 50 chars |
| messages | Non-empty list, valid message format |

---

### 6.2 Security Checklist

- [x] **API Keys**: Stored in environment variables, never logged
- [x] **HTTPS Only**: All provider URLs must use HTTPS
- [x] **No Secrets in Code**: Configuration via database + env vars
- [ ] **Rate Limiting**: Prevents abuse of provider APIs
- [ ] **Error Handling**: Don't expose API keys in error messages

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| API Response Time (p95) | < 30s | Provider dependent |
| Rate Limit Compliance | 100% | No 429 errors in steady state |
| Fallback Time | < 5s | Time to switch providers |
| Health Check Latency | < 2s | Simple ping request |

---

### 7.1 Rate Limiting Strategy

**Token Bucket Algorithm**:
- Bucket size: `rate_limit_rpm` tokens
- Refill rate: 1 token per `60/rate_limit_rpm` seconds
- Acquire 1 token per request
- Block (with timeout) if bucket empty

**Implementation**:
```python
class RateLimiter:
    def __init__(self, rpm: int):
        self.rpm = rpm
        self.tokens = rpm
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, timeout: float = 60.0) -> bool:
        """Acquire a token, blocking if necessary."""
        async with self._lock:
            self._refill()
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            # Wait and retry
            wait_time = 60.0 / self.rpm
            await asyncio.sleep(min(wait_time, timeout))
            return await self.acquire(timeout - wait_time)
```

---

### 7.2 Exponential Backoff

**On 429 Rate Limit Error**:
```python
async def _retry_with_backoff(self, request_fn, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            return await request_fn()
        except RateLimitError:
            if attempt == max_retries - 1:
                raise
            wait_time = (2 ** attempt) + random.uniform(0, 1)
            await asyncio.sleep(wait_time)
```

---

### 7.3 Complete 429 Error Handling Flow

**HTTP 429 Too Many Requests** is handled at multiple levels:

```
Request Flow with 429 Handling
==============================

1. Pre-Request Rate Limiting (Preventive)
   ├─ Token bucket checks available tokens
   ├─ If tokens available → proceed to request
   └─ If no tokens → wait for refill (up to timeout)

2. Request Execution
   └─ Make HTTP request to provider

3. Response Handling
   ├─ 200 OK → Return result
   ├─ 429 Too Many Requests → Enter backoff loop
   │   ├─ Attempt 1: Wait 2^0 + jitter (1-2s) → Retry
   │   ├─ Attempt 2: Wait 2^1 + jitter (2-3s) → Retry
   │   ├─ Attempt 3: Wait 2^2 + jitter (4-5s) → Retry
   │   └─ After 3 failures → Raise RateLimitExceededError
   └─ Other errors → Raise ProviderError

4. Fallback Handling (in calling service)
   ├─ Catch RateLimitExceededError
   ├─ Log warning with provider name
   ├─ Select next priority provider from llm_configurations
   └─ Retry request with fallback provider
```

**Implementation in Calling Services**:
```python
async def classify_with_fallback(self, article: Article, db: AsyncSession) -> dict:
    """Classify article with automatic provider fallback on 429."""
    configs = await self.config_selector.get_configs_by_priority(
        usage_context="classification"
    )

    for config in configs:
        try:
            client = create_llm_client(config)
            return await client.chat_completion(messages=[...])

        except RateLimitExceededError:
            logger.warning(
                "Rate limit exceeded, trying next provider",
                provider=config.model_config.get("provider_name"),
                usage_context="classification",
            )
            continue

        except ProviderError as e:
            logger.error(
                "Provider error, trying next provider",
                provider=config.model_config.get("provider_name"),
                error=str(e),
            )
            continue

    raise AllProvidersFailedError(
        "All LLM providers failed or rate limited for classification"
    )
```

**Expected 429 Handling Scenarios**:

| Scenario | Primary | Backoff Attempts | Fallback | Final Result |
|----------|---------|------------------|----------|--------------|
| Normal operation | Groq | 0 | N/A | Success |
| Groq burst (429) | Groq | 1-3 | N/A | Success after backoff |
| Groq exhausted (429 x3) | Groq | 3 | Cerebras | Success via fallback |
| Both providers down | Groq → Cerebras | 3 each | Ollama | Success via Ollama |
| All providers fail | All | 3 each | None | AllProvidersFailedError |

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create**:
- `backend/app/services/llm_clients/openai_compatible_client.py` - Main client implementation
- `backend/app/services/llm_clients/rate_limiter.py` - Token bucket rate limiter
- `backend/app/services/llm_clients/health_checker.py` - Provider health check service

**Files to Modify**:
- `backend/app/services/llm_clients/__init__.py` - Export new client
- `backend/app/services/llm_client_factory.py` - Add openai_compatible provider support
- `backend/app/models/llm.py` - Add `OPENAI_COMPATIBLE` to LLMProvider enum

---

### 8.2 Key Classes

#### OpenAICompatibleClient
```python
class OpenAICompatibleClient:
    """
    Generic client for OpenAI-compatible APIs (Cerebras, Groq, Together AI, etc.)

    Supports:
    - Custom base_url for any OpenAI-compatible provider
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
        langfuse_client: Optional[Langfuse] = None,
    ) -> None:
        """
        Initialize OpenAI-compatible client.

        Args:
            model_name: Model identifier (e.g., 'llama3.1-8b')
            api_key_env_var: Environment variable containing API key
            base_url: Provider API base URL (e.g., 'https://api.cerebras.ai/v1')
            rate_limit_rpm: Requests per minute limit
            provider_name: Human-readable provider name for logging
            langfuse_client: Optional Langfuse client for tracing
        """
        pass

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
        pass

    async def health_check(self) -> dict[str, Any]:
        """
        Check provider health with a minimal request.

        Returns:
            Dict with 'healthy' (bool), 'latency_ms' (int), 'provider' (str)
        """
        pass
```

#### RateLimiter
```python
class RateLimiter:
    """Token bucket rate limiter for API requests."""

    def __init__(self, rpm: int) -> None:
        """Initialize with requests per minute limit."""
        pass

    async def acquire(self, timeout: float = 60.0) -> bool:
        """Acquire a token, blocking if necessary."""
        pass

    def available_tokens(self) -> int:
        """Return number of available tokens."""
        pass
```

---

### 8.3 LLM Client Factory Update

**Modify `llm_client_factory.py`**:
```python
from app.services.llm_clients.openai_compatible_client import OpenAICompatibleClient

def create_llm_client(config: LLMConfiguration) -> Any:
    """Create LLM client based on configuration."""

    if config.provider == LLMProvider.OPENAI_COMPATIBLE:
        model_config = config.model_config or {}
        return OpenAICompatibleClient(
            model_name=config.model_name,
            api_key_env_var=config.api_key_env_var,
            base_url=model_config.get("base_url", "https://api.openai.com/v1"),
            rate_limit_rpm=model_config.get("rate_limit_rpm", 25),
            provider_name=model_config.get("provider_name", "unknown"),
        )
    elif config.provider == LLMProvider.OLLAMA:
        # existing Ollama client
        pass
    # ... other providers
```

---

### 8.4 LLMProvider Enum Update

**Modify `backend/app/models/llm.py`**:
```python
class LLMProvider(str, enum.Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OPENAI_COMPATIBLE = "openai_compatible"  # NEW
```

---

### 8.5 Langfuse Integration

**All requests traced with Langfuse**:
```python
async def chat_completion(self, messages, ...):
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
        result = await self._make_request(messages, ...)
        generation.end(
            output=result["content"],
            usage={
                "input": result["tokens_input"],
                "output": result["tokens_output"],
            }
        )
        return result
    except Exception as e:
        generation.end(status_message=str(e), level="ERROR")
        raise
```

---

### 8.6 Graceful Degradation Flow

```
Episode Generation Request
        ↓
LLMConfigSelector.select_config("classification")
        ↓
┌─────────────────────────────────────┐
│ Try Cerebras (priority 10)          │
│   → Rate limited? → Try Groq        │
│   → Groq rate limited? → Try Ollama │
│   → All failed? → Raise error       │
└─────────────────────────────────────┘
        ↓
Return LLM Response
```

**Implementation in services**:
```python
async def classify_article(article, db):
    """Classify article with automatic provider fallback."""
    configs = await LLMConfigSelector(db).get_configs_by_priority("classification")

    for config in configs:
        try:
            client = create_llm_client(config)
            return await client.chat_completion(...)
        except RateLimitExceededError:
            logger.warning(f"Rate limited on {config.provider}, trying next")
            continue

    raise AllProvidersFailedError("All LLM providers failed or rate limited")
```

---

### 8.7 Configuration Switching (Revert to Ollama)

**To revert to local Ollama**:
1. Disable Cerebras/Groq configs: `UPDATE llm_configurations SET is_active = false WHERE provider = 'openai_compatible'`
2. Enable Ollama configs: `UPDATE llm_configurations SET is_active = true WHERE provider = 'ollama'`
3. No code deployment required

**To enable Cerebras as primary**:
1. Set environment variable: `CEREBRAS_API_KEY=your_key`
2. Enable Cerebras configs: `UPDATE llm_configurations SET is_active = true WHERE provider = 'openai_compatible' AND model_config->>'provider_name' = 'cerebras'`
3. Optionally adjust priorities if needed

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Provider API consistently fails
- [ ] Rate limiting causes unacceptable delays
- [ ] Cost unexpectedly increases
- [ ] Quality of LLM responses degrades

---

### 9.1 Rollback Steps

**Step 1: Disable Cloud Providers (No Deploy Required)**
```sql
-- Disable all OpenAI-compatible providers
UPDATE llm_configurations
SET is_active = false
WHERE provider = 'openai_compatible';

-- Ensure Ollama is enabled
UPDATE llm_configurations
SET is_active = true
WHERE provider = 'ollama';
```

**Step 2: Verify Ollama is Working**
```bash
# Check Ollama service is running
curl http://localhost:11434/api/tags

# Run a test classification
pytest backend/tests/integration/services/test_classification_job_service.py -v
```

**Step 3: Monitor for Issues**
- Check Langfuse for successful Ollama requests
- Monitor episode generation success rate

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Tested: Disable openai_compatible, enable ollama
- [ ] Verified: No code deployment required for provider switch
- [ ] Verified: Episode generation works with Ollama after switch

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] OpenAI-compatible client can connect to Cerebras API
- [ ] OpenAI-compatible client can connect to Groq API
- [ ] Rate limiter enforces configured RPM limit
- [ ] Exponential backoff retries on 429 errors
- [ ] Client falls back to next provider when rate limited
- [ ] Health check endpoint returns provider status
- [ ] Langfuse traces all LLM requests
- [ ] JSON mode properly requests structured output

### Technical Criteria
- [ ] Client uses AsyncOpenAI SDK for HTTP requests
- [ ] Rate limiter uses token bucket algorithm
- [ ] API keys read from environment variables
- [ ] Configuration read from llm_configurations table
- [ ] No hardcoded provider URLs or limits

### Operational Criteria
- [ ] Can switch between providers via database config
- [ ] Can revert to Ollama without code deployment
- [ ] Metrics visible in Langfuse dashboard
- [ ] Warning logs on rate limit / fallback events

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [x] This design document complete
- [ ] Code comments added for rate limiting logic
- [ ] Docstrings added for all public functions
- [ ] Updated backend/CLAUDE.md with new provider pattern

### Database (Seed Data)
- [ ] Seed SQL file created and tested
- [ ] Seed file is idempotent
- [ ] Configurations default to `is_active = false`

### Testing
- [ ] Unit tests with mocked API responses
- [ ] Integration tests for provider fallback
- [ ] Graceful degradation tests
- [ ] Health check tests

### Code Review
- [ ] Implementation report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready
- [ ] Feature works locally with Cerebras API key
- [ ] Feature works locally with Groq API key
- [ ] Rollback procedure documented and tested
- [ ] Can revert to Ollama via config change

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F110-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F110-code-review-prompt.md`
- **Agent Launch**: `docs/prompts/F110-agent-launch.md`
- **Implementation Report**: `docs/reports/F110-implementation-report.md`
- **Code Review Report**: `docs/reports/F110-code-review-report.md`

### Related Features
- **Depends On**: None (uses existing LLM infrastructure)
- **Blocks**: Production deployment with cloud LLM
- **Related**: F103 (Article Summarization uses LLM), F104 (News Segment uses LLM)

---

**Document End**
