# DD-05 Code Review Prompt: Article Classification System

## Role & Context

**Elite Code Review Agent** reviewing the **Article Classification System** for PodForger. Ensure secure multi-LLM integration, relevance classification (0.0-1.0 scores), and robust prompt injection prevention.

## Required Reading

1. `docs/design/DD-05-Article-Classification-System.md`
2. `docs/db_datamodel.md` - classification_jobs, classified_articles, llm_configurations tables
3. `docs/prompts/DD-05-Implementation-Prompt.md`

## Review Checklist

### 1. LLM Configuration Service (1 hour)

- [ ] LLMConfigService with get_config_for_context(context="classification")
- [ ] Priority-based fallback (priority 1 = highest)
- [ ] Support for OpenAI, Anthropic, Ollama providers
- [ ] API key loaded from environment (OPENAI_API_KEY, etc.)
- [ ] Cost tracking: cost_per_1k_input_tokens, cost_per_1k_output_tokens

**Tests**:
- [ ] test_get_default_classification_config()
- [ ] test_priority_fallback()
- [ ] test_multiple_providers()

### 2. Classification Service (2 hours)

**ClassificationService (`backend/services/classification_service.py`)**:
- [ ] classify_article(article_id, podcast_id) method
- [ ] Creates classification_job with status='running'
- [ ] Calls LLM with classification prompt
- [ ] Parses response: score (0.0-1.0), reasoning (text)
- [ ] Stores classified_article with score and reasoning
- [ ] Updates classification_job to 'completed' or 'failed'

**Classification Prompt**:
- [ ] System prompt: explains task, output format (JSON)
- [ ] User prompt: article content + podcast topic focus
- [ ] Output format: {"score": 0.85, "reasoning": "..."}
- [ ] Prompt length limited to avoid token limit issues

**Tests**:
- [ ] test_classify_article_success()
- [ ] test_classification_score_range_validation()
- [ ] test_classification_reasoning_stored()
- [ ] test_classification_job_tracking()

### 3. LLM Provider Integration (2 hours)

**LLM Client (`backend/services/llm_client.py`)**:
- [ ] call_llm(config, prompt) method
- [ ] Provider routing: OpenAI, Anthropic, Ollama
- [ ] Token usage tracking
- [ ] Cost calculation based on llm_configuration
- [ ] Timeout enforcement (30 seconds)
- [ ] Error handling for API failures

**OpenAI Integration**:
- [ ] Uses openai library
- [ ] Model: gpt-3.5-turbo or gpt-4
- [ ] Temperature from llm_configuration
- [ ] max_tokens from llm_configuration

**Anthropic Integration**:
- [ ] Uses anthropic library
- [ ] Model: claude-3-haiku or claude-3-sonnet
- [ ] Proper message formatting

**Ollama Integration**:
- [ ] HTTP requests to local Ollama endpoint
- [ ] Model: llama2, mistral, etc.
- [ ] Fallback to remote if local unavailable

**Tests**:
- [ ] test_openai_call_success()
- [ ] test_anthropic_call_success()
- [ ] test_ollama_call_success()
- [ ] test_llm_call_timeout()
- [ ] test_token_usage_tracking()
- [ ] test_cost_calculation()

### 4. Prompt Injection Prevention (1.5 hours)

**Security Measures**:
- [ ] Article content sanitized (HTML stripped, length limited)
- [ ] System prompt clearly separated from user content
- [ ] LLM instructed to ignore embedded instructions
- [ ] Output format validation (JSON schema)
- [ ] Rejection of non-JSON responses

**Input Validation**:
- [ ] Article content max length: 10,000 characters
- [ ] Podcast focus max length: 500 characters
- [ ] Special character escaping in JSON

**Tests**:
- [ ] test_prompt_injection_attempt_blocked()
- [ ] test_malicious_article_content_sanitized()
- [ ] test_output_format_validation()
- [ ] test_non_json_response_handled()

### 5. Classification Scoring (1 hour)

**Score Interpretation**:
- [ ] 0.0-0.3: Not relevant
- [ ] 0.3-0.6: Somewhat relevant
- [ ] 0.6-0.8: Relevant
- [ ] 0.8-1.0: Highly relevant

**Validation**:
- [ ] Score must be float between 0.0 and 1.0
- [ ] Reasoning must be non-empty string
- [ ] Both fields required in response

**Tests**:
- [ ] test_score_out_of_range_rejected()
- [ ] test_missing_reasoning_rejected()
- [ ] test_score_interpretation_accuracy()

### 6. Batch Classification (1 hour)

**Batch Service**:
- [ ] classify_batch(article_ids, podcast_id) method
- [ ] Enqueues individual classification tasks
- [ ] Progress tracking via classification_jobs
- [ ] Parallel execution (max 5 concurrent)

**Tests**:
- [ ] test_batch_classification_enqueues_tasks()
- [ ] test_batch_progress_tracking()
- [ ] test_concurrent_classification_limit()

### 7. Observability (30 minutes)

**Logging**:
- [ ] Classification started: article_id, podcast_id, llm_config
- [ ] Classification completed: score, reasoning (truncated), tokens_used
- [ ] Classification failed: error_message
- [ ] LLM API call: provider, model, tokens, cost

**Metrics**:
- [ ] classification_total{podcast, status}
- [ ] classification_duration_seconds{podcast} (histogram)
- [ ] classification_score{podcast} (histogram)
- [ ] llm_tokens_used_total{provider, model}
- [ ] llm_cost_euros_total{provider, model}
- [ ] llm_api_errors_total{provider}

### 8. API Endpoints (30 minutes)

**Classification Endpoints**:
- [ ] POST /admin/classify/article/{article_id}/podcast/{podcast_id}
- [ ] POST /admin/classify/batch - batch classification
- [ ] GET /admin/classifications - list with filtering (podcast, score range)
- [ ] GET /admin/classifications/{id} - details with reasoning
- [ ] GET /admin/classification-jobs - job status tracking

### 9. Error Handling (1 hour)

**Error Scenarios**:
- [ ] LLM API timeout → Retry up to 3 times
- [ ] LLM API error (rate limit, auth) → Mark job as failed, don't retry
- [ ] Invalid JSON response → Parse error, mark failed
- [ ] Score out of range → Validation error, mark failed
- [ ] Provider unavailable → Try fallback provider

**Tests**:
- [ ] test_llm_timeout_retry()
- [ ] test_invalid_json_response()
- [ ] test_provider_fallback()

### 10. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_classification_service.py - 15 tests
- [ ] tests/unit/test_llm_client.py - 12 tests
- [ ] tests/unit/test_prompt_injection.py - 8 tests
- [ ] tests/integration/test_classification_api.py - 10 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_classification_service.py -v
pytest tests/unit/test_llm_client.py -v
pytest --cov=backend/services/classification --cov-report=term-missing

# Functional test with real LLM
# 1. Create classification job
# 2. Verify LLM called correctly
# 3. Verify score and reasoning stored
# 4. Verify cost tracking
```

## Success Criteria

1. ✅ Multi-provider LLM support (OpenAI, Anthropic, Ollama)
2. ✅ Classification scores accurate (0.0-1.0)
3. ✅ Prompt injection prevention implemented
4. ✅ Token usage and cost tracking working
5. ✅ Error handling with retry logic
6. ✅ Test coverage ≥80%

**Time**: 5-6 hours
