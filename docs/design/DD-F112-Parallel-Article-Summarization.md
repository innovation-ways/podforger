# DD-F112: Parallel Article Summarization with Global Rate Limiter Registry

**Feature ID**: F112
**Status**: Design Complete
**Created**: 2026-01-20
**Workflow**: B (Fast Track) - Backend-only optimization, no DB/API changes

---

## 1. Overview

### 1.1 Problem Statement

Article summarization during episode generation currently runs **sequentially**, taking ~27.6 seconds for 5 articles (measured in Episode 747). This is 9.3% of total episode generation time.

Additionally, the current rate limiter implementation creates **per-instance** rate limiters, which fails to protect against concurrent episode generation overwhelming LLM providers.

### 1.2 Solution Summary

1. **Global Rate Limiter Registry**: Shared rate limiters keyed by provider name
2. **Parallel Summarization**: Use `asyncio.gather()` with rate-limited concurrent execution
3. **LLM Config Integration**: Replace hardcoded `OllamaClient` with proper LLM config selector

### 1.3 Expected Improvements

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| Summarization time (5 articles) | ~27.6s | ~6-8s | 3-4x faster |
| Concurrent episode safety | None | Protected | Rate limit compliance |
| Provider flexibility | Hardcoded Ollama | Configurable | Any provider |

---

## 2. Technical Design

### 2.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                  Global Rate Limiter Registry               │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │ cerebras        │  │ groq            │  ...             │
│  │ RPM: 25         │  │ RPM: 30         │                  │
│  │ Tokens: [bucket]│  │ Tokens: [bucket]│                  │
│  └─────────────────┘  └─────────────────┘                  │
└─────────────────────────────────────────────────────────────┘
              ↑                    ↑
              │                    │
    ┌─────────┴─────────┐  ┌──────┴──────────┐
    │ Episode A         │  │ Episode B        │
    │ - Summarize Art 1 │  │ - Summarize Art 1│
    │ - Summarize Art 2 │  │ - Summarize Art 2│
    │ - Summarize Art 3 │  │ - Summarize Art 3│
    └───────────────────┘  └──────────────────┘
              │                    │
              └────────┬───────────┘
                       ↓
              All share same token bucket
              (provider-level rate limiting)
```

### 2.2 Component Design

#### 2.2.1 Rate Limiter Registry (`rate_limiter_registry.py`)

**Location**: `backend/app/services/llm_clients/rate_limiter_registry.py`

**Purpose**: Singleton registry that manages shared rate limiters per LLM provider.

**Interface**:
```python
def get_rate_limiter(provider_name: str, rpm: int) -> RateLimiter:
    """
    Get or create a shared rate limiter for the given provider.

    Args:
        provider_name: Unique provider identifier (e.g., "cerebras", "groq")
        rpm: Requests per minute limit (used only on first creation)

    Returns:
        Shared RateLimiter instance for this provider

    Thread Safety:
        Uses asyncio.Lock for safe concurrent access
    """

def reset_all_limiters() -> None:
    """Reset all rate limiters (for testing)."""

def get_limiter_stats() -> dict[str, dict]:
    """Get stats for all registered limiters (for monitoring)."""
```

**Implementation Notes**:
- Module-level dictionary for limiter storage
- `asyncio.Lock` for thread-safe registry access
- First caller sets RPM; subsequent callers reuse existing limiter
- Warning logged if RPM mismatch detected (config inconsistency)

#### 2.2.2 OpenAICompatibleClient Updates

**Location**: `backend/app/services/llm_clients/openai_compatible_client.py`

**Changes**:
1. Import `get_rate_limiter` from registry
2. Replace `self.rate_limiter = RateLimiter(rpm=rate_limit_rpm)` with shared limiter
3. Add `provider_name` to limiter key for uniqueness

**Before**:
```python
# Line 137
self.rate_limiter = RateLimiter(rpm=rate_limit_rpm)
```

**After**:
```python
from app.services.llm_clients.rate_limiter_registry import get_rate_limiter

# In __init__
self.rate_limiter = get_rate_limiter(
    provider_name=provider_name,
    rpm=rate_limit_rpm
)
```

#### 2.2.3 ArticleSummarizationService Updates

**Location**: `backend/app/services/article_summarization_service.py`

**Changes**:

1. **Replace OllamaClient with LLM Config Selector**:
```python
from app.services.llm_client_factory import create_llm_client
from app.services.llm_config_selector import LLMConfigSelector

# In __init__ or method
config_selector = LLMConfigSelector(session)
config = await config_selector.select_config(usage_context="article_summarization")
self.llm_client = create_llm_client(config)
```

2. **Add Parallel Execution with Semaphore**:
```python
async def summarize_articles_for_episode(
    self,
    episode_id: int,
    podcast: Podcast,
    max_concurrent: int = 5,  # New parameter
) -> dict[str, Any]:
    """
    Summarize all articles linked to an episode IN PARALLEL.

    Args:
        episode_id: Episode ID
        podcast: Podcast with description_llm and content_areas
        max_concurrent: Maximum concurrent summarization tasks (default: 5)

    Returns:
        Dict with summary_count and skipped_count
    """
```

3. **Implementation Pattern**:
```python
# Create tasks for articles needing summarization
tasks = []
semaphore = asyncio.Semaphore(max_concurrent)

async def summarize_with_semaphore(classification, article):
    async with semaphore:
        return await self.summarize_article(classification, article, podcast)

for ea in episode_articles:
    # ... validation ...
    if not classification.article_summary:
        tasks.append(summarize_with_semaphore(classification, ea.article))

# Execute all in parallel (rate limiter handles throttling)
results = await asyncio.gather(*tasks, return_exceptions=True)

# Process results, handle exceptions
for result in results:
    if isinstance(result, Exception):
        # Log error, continue
    else:
        summary_count += 1
```

### 2.3 Configuration

#### 2.3.1 LLM Configuration for Summarization

Add new LLM configuration for article summarization in `database/seed/`:

```sql
-- database/seed/023_f112_article_summarization_config.sql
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
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}',
    0,
    true
) ON CONFLICT (config_name) DO UPDATE SET
    provider_name = EXCLUDED.provider_name,
    model_name = EXCLUDED.model_name,
    usage_context = EXCLUDED.usage_context,
    additional_parameters = EXCLUDED.additional_parameters;
```

### 2.4 Error Handling

| Scenario | Handling |
|----------|----------|
| Rate limit timeout | Log warning, skip article, continue with others |
| LLM provider error | Log error, mark as exception, continue with others |
| All articles fail | Return `{"summary_count": 0, "error_count": N}` |
| Partial success | Return counts, log individual failures |

### 2.5 Logging

Add structured logging for observability:

```python
logger.info(
    "parallel_summarization_started",
    episode_id=episode_id,
    total_articles=len(tasks),
    max_concurrent=max_concurrent,
)

logger.info(
    "parallel_summarization_completed",
    episode_id=episode_id,
    summary_count=summary_count,
    skipped_count=skipped_count,
    error_count=error_count,
    duration_seconds=duration,
)
```

---

## 3. Files to Create/Modify

### 3.1 New Files

| File | Purpose |
|------|---------|
| `backend/app/services/llm_clients/rate_limiter_registry.py` | Global rate limiter registry |
| `database/seed/023_f112_article_summarization_config.sql` | LLM config for summarization |
| `backend/tests/unit/services/llm_clients/test_rate_limiter_registry.py` | Unit tests for registry |
| `backend/tests/integration/services/test_parallel_summarization.py` | Integration tests |

### 3.2 Modified Files

| File | Changes |
|------|---------|
| `backend/app/services/llm_clients/openai_compatible_client.py` | Use shared rate limiter from registry |
| `backend/app/services/article_summarization_service.py` | Parallel execution + LLM config selector |
| `backend/app/services/llm_clients/__init__.py` | Export registry functions |

---

## 4. Test Requirements

### 4.1 Unit Tests (`test_rate_limiter_registry.py`)

**Test Cases**:

1. **test_get_rate_limiter_creates_new**
   - First call creates new limiter
   - Returns RateLimiter instance
   - RPM matches requested value

2. **test_get_rate_limiter_returns_existing**
   - Second call returns same instance
   - Verify object identity (`is` comparison)

3. **test_get_rate_limiter_different_providers**
   - Different providers get different limiters
   - Each has correct RPM

4. **test_get_rate_limiter_rpm_mismatch_warning**
   - Request same provider with different RPM
   - Verify warning logged
   - Returns existing limiter (first RPM wins)

5. **test_reset_all_limiters**
   - Create multiple limiters
   - Reset all
   - Next call creates fresh limiter

6. **test_get_limiter_stats**
   - Create limiters with different states
   - Verify stats returned correctly

7. **test_concurrent_access_safety**
   - Multiple coroutines request same provider simultaneously
   - All get same limiter instance
   - No race conditions

### 4.2 Unit Tests (`test_article_summarization_service.py` - additions)

**Test Cases**:

1. **test_summarize_articles_parallel_execution**
   - Mock LLM client
   - 5 articles to summarize
   - Verify all called (check mock call count)
   - Verify parallel execution (timing < sequential)

2. **test_summarize_articles_respects_max_concurrent**
   - Set max_concurrent=2
   - 5 articles
   - Verify max 2 concurrent at any time

3. **test_summarize_articles_handles_partial_failure**
   - Mock LLM to fail for 1 article
   - Verify other 4 succeed
   - Verify error logged

4. **test_summarize_articles_uses_llm_config_selector**
   - Mock config selector
   - Verify correct usage_context passed
   - Verify client created from config

5. **test_summarize_articles_skips_already_summarized**
   - Some articles have summaries
   - Verify skipped (no LLM call)
   - Verify skipped_count correct

### 4.3 Integration Tests (`test_parallel_summarization.py`)

**Test Cases**:

1. **test_parallel_summarization_with_real_db**
   - Create episode with 3 articles (no summaries)
   - Mock LLM client
   - Run summarization
   - Verify all 3 summarized in DB

2. **test_rate_limiter_shared_across_services**
   - Create 2 ArticleSummarizationService instances
   - Both use same provider
   - Verify same rate limiter instance used

3. **test_concurrent_episodes_share_rate_limiter**
   - Simulate 2 episodes generating simultaneously
   - Both use Cerebras provider
   - Verify combined requests don't exceed RPM

---

## 5. Acceptance Criteria

### 5.1 Functional Requirements

- [ ] Articles are summarized in parallel (not sequential)
- [ ] Rate limiting is shared across all client instances for same provider
- [ ] Multiple concurrent episodes respect single provider rate limit
- [ ] LLM provider is configurable via `llm_configurations` table
- [ ] Partial failures don't block other articles

### 5.2 Performance Requirements

- [ ] 5 articles summarized in < 10 seconds (was ~27.6s)
- [ ] No rate limit errors under normal load
- [ ] Memory usage stable (no leaks from concurrent tasks)

### 5.3 Quality Requirements

- [ ] Unit test coverage ≥ 90% for new code
- [ ] Integration tests pass
- [ ] No regressions in existing tests
- [ ] Structured logging for observability

---

## 6. Rollback Plan

This feature has low rollback risk:

1. **Revert Code**: Git revert of changes
2. **No DB Migration**: No schema changes to roll back
3. **Config Optional**: Seed data can be removed if needed
4. **Fallback**: System continues working with sequential summarization

---

## 7. Security Considerations

- [ ] No new API endpoints (no auth changes needed)
- [ ] Rate limiter prevents API abuse
- [ ] LLM API keys remain in environment variables
- [ ] No user input handling changes

---

## 8. Dependencies

| Dependency | Status |
|------------|--------|
| `asyncio` (stdlib) | Available |
| `structlog` | Already used |
| Existing `RateLimiter` class | Reused |
| Existing `LLMConfigSelector` | Reused |
| Existing `create_llm_client` | Reused |

No new external dependencies required.

---

## 9. References

- **Performance Analysis**: `docs/reports/F111-EPISODE-747-PERFORMANCE-ANALYSIS.md`
- **Existing Rate Limiter**: `backend/app/services/llm_clients/rate_limiter.py`
- **LLM Client Factory**: `backend/app/services/llm_client_factory.py`
- **Article Summarization Service**: `backend/app/services/article_summarization_service.py`
