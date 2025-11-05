# DD-10 Code Review Prompt: LLM Configuration Management API

## Role & Context

**Elite Code Review Agent** reviewing **LLM Configuration Management API** for PodForger. Ensure multi-provider LLM support (OpenAI, Anthropic, Ollama), usage context assignments, priority fallback, and cost tracking.

## Required Reading

1. `docs/design/DD-10-LLM-Configuration-Management-API.md`
2. `docs/db_datamodel.md` - llm_configurations table
3. `docs/prompts/DD-10-Implementation-Prompt.md`

## Review Checklist

### 1. LLM Configuration Service (2 hours)

**LLM Config Service** (`backend/services/llm_config_service.py`):
- [ ] create_llm_config(config_name, provider_name, model_name, **kwargs)
- [ ] update_config(config_id, **kwargs)
- [ ] delete_config(config_id) - soft delete (is_active=false)
- [ ] list_configs(page, per_page, filter_provider, filter_context)
- [ ] get_config_by_id(config_id)
- [ ] get_default_for_context(usage_context) - priority-based

**Provider Validation**:
- [ ] VALID_PROVIDERS = {"openai", "anthropic", "ollama"}
- [ ] Reject invalid providers with clear error

**Usage Context Validation**:
- [ ] VALID_CONTEXTS = {"classification", "topic_generation", "script_generation", "content_extraction", "default"}
- [ ] Reject invalid contexts

**Tests**:
- [ ] test_create_llm_config_valid()
- [ ] test_invalid_provider_rejected()
- [ ] test_invalid_context_rejected()
- [ ] test_get_default_for_context()
- [ ] test_priority_fallback()
- [ ] test_update_config()
- [ ] test_soft_delete_config()

### 2. Priority-Based Fallback (1.5 hours)

**Fallback Logic**:
- [ ] get_default_for_context(usage_context) returns config with:
  1. Matching usage_context
  2. is_default_for_context=true OR highest priority (priority 1 = highest)
  3. is_active=true
  4. Ordered by priority ASC

**Default Enforcement**:
- [ ] Only ONE config can be is_default_for_context=true per usage_context
- [ ] Attempting to set duplicate default raises error
- [ ] When setting new default, clear old default (transaction)

**Tests**:
- [ ] test_single_default_per_context()
- [ ] test_priority_ordering()
- [ ] test_inactive_configs_excluded()
- [ ] test_fallback_to_next_priority()
- [ ] test_default_enforcement_transaction()

### 3. Cost Tracking (1 hour)

**Cost Fields**:
- [ ] cost_per_1k_input_tokens: FLOAT (EUR)
- [ ] cost_per_1k_output_tokens: FLOAT (EUR)
- [ ] Both default to 0.0

**Cost Calculation** (in LLM usage logs):
- [ ] input_cost = (tokens_input / 1000) * cost_per_1k_input_tokens
- [ ] output_cost = (tokens_output / 1000) * cost_per_1k_output_tokens
- [ ] total_cost = input_cost + output_cost

**Tests**:
- [ ] test_cost_tracking_fields()
- [ ] test_cost_calculation_accuracy()

### 4. LLM Configuration API Endpoints (1 hour)

**Endpoints**:
- [ ] POST /admin/llm-configs - create config
- [ ] GET /admin/llm-configs - list with pagination and filtering
- [ ] GET /admin/llm-configs/{id} - config details
- [ ] PUT /admin/llm-configs/{id} - update config
- [ ] DELETE /admin/llm-configs/{id} - soft delete
- [ ] GET /admin/llm-configs/context/{context} - get default for context

**Request/Response Schemas**:
- [ ] LLMConfigCreate: config_name, provider_name, model_name, temperature, max_tokens, usage_context, is_default_for_context, priority, cost_per_1k_input_tokens, cost_per_1k_output_tokens
- [ ] LLMConfigUpdate: all fields optional
- [ ] LLMConfigResponse: all fields including id, is_active, created_at

**Validation**:
- [ ] Temperature: 0.0 to 2.0
- [ ] max_tokens: > 0
- [ ] priority: ≥ 1
- [ ] cost fields: ≥ 0.0

**Authorization**:
- [ ] All endpoints require system_admin role
- [ ] 403 for non-admin

**Tests**:
- [ ] test_create_config_endpoint()
- [ ] test_list_configs_endpoint()
- [ ] test_get_default_for_context_endpoint()
- [ ] test_update_config_endpoint()
- [ ] test_delete_config_endpoint()
- [ ] test_non_admin_access_denied()

### 5. Provider-Specific Configuration (1 hour)

**OpenAI Configs**:
- [ ] provider_name: "openai"
- [ ] model_name: "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"
- [ ] api_endpoint: NULL (uses default)
- [ ] api_key_env_var: "OPENAI_API_KEY"

**Anthropic Configs**:
- [ ] provider_name: "anthropic"
- [ ] model_name: "claude-3-haiku-20240307", "claude-3-sonnet-20240229"
- [ ] api_endpoint: NULL
- [ ] api_key_env_var: "ANTHROPIC_API_KEY"

**Ollama Configs**:
- [ ] provider_name: "ollama"
- [ ] model_name: "llama2", "mistral", "codellama"
- [ ] api_endpoint: "http://localhost:11434" (configurable)
- [ ] api_key_env_var: NULL (no auth for local)

**Tests**:
- [ ] test_openai_config_creation()
- [ ] test_anthropic_config_creation()
- [ ] test_ollama_config_with_endpoint()

### 6. Security - API Key Handling (1 hour)

**API Key Security**:
- [ ] API keys NEVER stored in llm_configurations table
- [ ] api_key_env_var stores ENVIRONMENT VARIABLE NAME (e.g., "OPENAI_API_KEY")
- [ ] Actual key loaded from environment at runtime
- [ ] API keys NEVER returned in API responses
- [ ] API keys NEVER logged

**Environment Variable Validation**:
- [ ] Validate env var exists when config is created (or warn)
- [ ] Return error if env var missing at runtime

**Tests**:
- [ ] test_api_key_not_stored()
- [ ] test_api_key_env_var_validation()
- [ ] test_api_key_not_in_response()

### 7. Usage Context Assignment (30 minutes)

**Context Examples**:
- [ ] "classification" - Article relevance classification
- [ ] "topic_generation" - Episode topic discovery
- [ ] "script_generation" - Podcast script writing
- [ ] "content_extraction" - Full article content extraction
- [ ] "default" - Fallback for any unspecified context

**Multi-Context Support**:
- [ ] Same model can be assigned to multiple contexts
- [ ] Different priorities for different contexts

**Tests**:
- [ ] test_context_assignment()
- [ ] test_same_model_multiple_contexts()
- [ ] test_default_context_fallback()

### 8. Pagination & Filtering (30 minutes)

**Pagination**:
- [ ] Default page=1, per_page=20
- [ ] Max per_page=100

**Filtering**:
- [ ] By provider_name (openai, anthropic, ollama)
- [ ] By usage_context
- [ ] By is_active
- [ ] By is_default_for_context

**Sorting**:
- [ ] Default: priority ASC (highest priority first)
- [ ] Alternative: created_at DESC

**Tests**:
- [ ] test_pagination()
- [ ] test_filter_by_provider()
- [ ] test_filter_by_context()
- [ ] test_sorting_by_priority()

### 9. Error Handling (30 minutes)

**Error Scenarios**:
- [ ] Duplicate config_name → 400 Bad Request
- [ ] Invalid provider → 400
- [ ] Invalid usage_context → 400
- [ ] Temperature out of range → 400
- [ ] max_tokens ≤ 0 → 400
- [ ] Duplicate default for context → 400
- [ ] Config not found → 404

**Tests**:
- [ ] test_error_handling_comprehensive()

### 10. Observability (30 minutes)

**Logging**:
- [ ] LLM config created: config_id, provider, model, context
- [ ] LLM config updated: config_id, changes
- [ ] LLM config deleted: config_id
- [ ] Default config retrieved: context, config_id

**Metrics**:
- [ ] llm_configs_total{provider, context, is_active}
- [ ] llm_config_defaults{context} (gauge)

### 11. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_llm_config_service.py - 15 tests
- [ ] tests/integration/test_llm_config_api.py - 12 tests
- [ ] tests/unit/test_llm_config_security.py - 6 tests

**Coverage**: ≥80%

## Review Process

```bash
pytest tests/unit/test_llm_config_service.py -v
pytest tests/integration/test_llm_config_api.py -v
pytest --cov=backend/services/llm_config --cov-report=term-missing

# Functional test
# 1. Create OpenAI config for classification
# 2. Create Anthropic config for script generation
# 3. Set default for classification context
# 4. Retrieve default → Verify correct config returned
# 5. Create second config with higher priority
# 6. Retrieve default → Verify fallback to highest priority
```

## Success Criteria

1. ✅ Multi-provider support (OpenAI, Anthropic, Ollama)
2. ✅ Priority-based fallback working
3. ✅ Usage context assignment functional
4. ✅ Cost tracking fields present
5. ✅ API key security enforced
6. ✅ Default enforcement (one per context)
7. ✅ Test coverage ≥80%

**Time**: 4-5 hours
