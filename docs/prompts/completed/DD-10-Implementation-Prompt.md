# Implementation Prompt: LLM Configuration Management API (DD-10)

**For AI Developer**

You are tasked with implementing the **LLM Configuration Management API** as specified in `docs/design/DD-10-LLM-Configuration-Management-API.md`.

---

## Your Assignment

Implement a complete, production-ready LLM configuration management system that:

1. Supports **3 LLM providers** (OpenAI, Anthropic, Ollama)
2. Manages **usage contexts** (classification, topic_generation, script_generation, content_extraction)
3. Enforces **default configuration** per context (exactly one default allowed)
4. Tracks **LLM costs** per configuration (EUR per 1K tokens)
5. Implements **priority-based fallback** logic
6. Provides **REST API** for CRUD operations

**Time Estimate**: 16 hours

---

## Required Reading (IN ORDER)

You MUST read these documents before starting implementation:

1. **`docs/prompts/QUICK-START.md`** - TDD methodology, quality standards, workflow
2. **`CLAUDE.md`** - Project philosophy, AI-first development, quality gates
3. **`docs/db_datamodel.md`** - Database schema (lines 247-292 for `llm_configurations` table)
4. **`docs/design/DD-10-LLM-Configuration-Management-API.md`** - Complete design specification (THIS IS YOUR BLUEPRINT)

**IMPORTANT**: The design document contains all the details you need. Read it thoroughly.

---

## Phase 1: Dependencies (30 minutes)

### Install Required Packages

```bash
# Add to pyproject.toml if not present
poetry add pydantic-settings  # For environment variable validation
```

### Verify Database Schema

```bash
# Confirm llm_configurations table exists
psql -d podforger -c "\d llm_configurations"
```

**Expected Output**: Should show table with fields:
- `llm_config_id`, `config_name`, `provider_name`, `model_name`
- `api_endpoint`, `api_key_env_var`, `temperature`, `max_tokens`
- `usage_context`, `is_default_for_context`, `priority`
- `cost_per_1k_input_tokens`, `cost_per_1k_output_tokens`
- `is_active`, `created_date`, `updated_at`

**No migrations needed** - schema already exists.

---

## Phase 2: TDD - Write Tests FIRST (5 hours)

**CRITICAL**: Write ALL 26 tests BEFORE implementing any services or endpoints.

### Unit Tests: LLMConfigService (16 tests)

**File**: `tests/unit/test_llm_config_service.py`

**Test List**:
1. `test_create_llm_config_valid` - Create valid LLM config
2. `test_create_llm_config_invalid_provider` - Reject invalid provider
3. `test_create_llm_config_invalid_usage_context` - Reject invalid usage context
4. `test_create_llm_config_invalid_temperature` - Reject temperature outside 0.0-2.0
5. `test_create_llm_config_duplicate_name` - Reject duplicate config name
6. `test_create_llm_config_default_enforcement` - Prevent multiple defaults per context
7. `test_update_llm_config` - Update existing config
8. `test_update_llm_config_remove_default` - Clear default status
9. `test_get_llm_config_by_id` - Retrieve config by ID
10. `test_get_llm_config_by_name` - Retrieve config by name
11. `test_list_llm_configs_all` - List all active configs
12. `test_list_llm_configs_by_provider` - Filter by provider
13. `test_list_llm_configs_by_context` - Filter by usage context
14. `test_get_default_for_context` - Get default config for context
15. `test_get_configs_by_priority` - Order configs by priority
16. `test_deactivate_llm_config` - Soft delete config

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_llm_config_service.py -v
```

### Integration Tests: API Endpoints (6 tests)

**File**: `tests/integration/test_llm_config_api.py`

**Test List**:
1. `test_create_llm_config_endpoint` - POST /api/v1/admin/llm-configs
2. `test_list_llm_configs_endpoint` - GET /api/v1/admin/llm-configs
3. `test_get_llm_config_detail_endpoint` - GET /api/v1/admin/llm-configs/{id}
4. `test_update_llm_config_endpoint` - PUT /api/v1/admin/llm-configs/{id}
5. `test_delete_llm_config_endpoint` - DELETE /api/v1/admin/llm-configs/{id}
6. `test_set_default_config_endpoint` - POST /api/v1/admin/llm-configs/{id}/set-default

**Run tests** (they should FAIL):
```bash
pytest tests/integration/test_llm_config_api.py -v
```

### Security Tests (4 tests)

**File**: `tests/security/test_llm_config_security.py`

**Test List**:
1. `test_unauthorized_access_denied` - Require authentication
2. `test_non_admin_access_denied` - Require system_admin role
3. `test_api_key_not_exposed` - Never return api_key_env_var values in responses
4. `test_default_enforcement_race_condition` - Prevent concurrent default creation

**Run tests** (they should FAIL):
```bash
pytest tests/security/test_llm_config_security.py -v
```

### Expected Test Status After Phase 2

```
tests/unit/test_llm_config_service.py::test_create_llm_config_valid FAILED
tests/unit/test_llm_config_service.py::test_create_llm_config_invalid_provider FAILED
... (all 26 tests should FAIL)

Total: 26 failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

## Phase 3: Implement LLMConfigService (4 hours)

**File**: `backend/services/llm_config_service.py`

### Implementation Checklist

- [ ] Class: `LLMConfigService`
- [ ] Method: `create_llm_config()` - Create new config with validation
- [ ] Method: `update_llm_config()` - Update existing config
- [ ] Method: `get_llm_config()` - Get config by ID
- [ ] Method: `get_llm_config_by_name()` - Get config by name
- [ ] Method: `list_llm_configs()` - List configs with filtering
- [ ] Method: `get_default_for_context()` - Get default config for usage context
- [ ] Method: `get_configs_by_priority()` - Get configs ordered by priority
- [ ] Method: `deactivate_llm_config()` - Soft delete config
- [ ] Validation: Provider name (openai, anthropic, ollama)
- [ ] Validation: Usage context (classification, topic_generation, script_generation, content_extraction, default)
- [ ] Validation: Temperature (0.0-2.0)
- [ ] Validation: Max tokens (>0)
- [ ] Validation: Default enforcement (one per context)
- [ ] Logging: All operations with structlog
- [ ] Type hints: All functions have type annotations
- [ ] Docstrings: All public methods documented

### Validation Examples from Design Document

**Provider Validation**:
```python
VALID_PROVIDERS = {"openai", "anthropic", "ollama"}
if provider_name not in VALID_PROVIDERS:
    raise ValueError(f"Invalid provider: {provider_name}")
```

**Temperature Validation**:
```python
if not (0.0 <= temperature <= 2.0):
    raise ValueError("Temperature must be between 0.0 and 2.0")
```

**Default Enforcement**:
```python
if is_default_for_context:
    existing_default = await self.get_default_for_context(usage_context)
    if existing_default:
        raise ValueError(f"Default already exists for context '{usage_context}'")
```

### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_llm_config_service.py -v
```

**Expected Output**:
```
tests/unit/test_llm_config_service.py::test_create_llm_config_valid PASSED
tests/unit/test_llm_config_service.py::test_create_llm_config_invalid_provider PASSED
... (all 16 unit tests should PASS)

Total: 16 passed, 0 failed
```

---

## Phase 4: Implement Pydantic Models (1 hour)

**File**: `backend/schemas/llm_config.py`

### Models to Implement

- [ ] `LLMConfigCreate` - Request model for creating configs
- [ ] `LLMConfigUpdate` - Request model for updating configs
- [ ] `LLMConfigResponse` - Response model for single config
- [ ] `LLMConfigListResponse` - Response model for config list
- [ ] Field validation with Pydantic

### Example from Design Document

```python
class LLMConfigCreate(BaseModel):
    config_name: str = Field(..., min_length=1, max_length=100)
    provider_name: str = Field(..., description="openai, anthropic, or ollama")
    model_name: str = Field(..., min_length=1, max_length=100)
    api_endpoint: Optional[str] = Field(None, max_length=255)
    api_key_env_var: Optional[str] = Field(None, max_length=100)
    temperature: float = Field(0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(2500, gt=0)
    usage_context: str = Field("default", max_length=100)
    is_default_for_context: bool = Field(False)
    priority: int = Field(1, ge=1)
    cost_per_1k_input_tokens: float = Field(0.0, ge=0.0)
    cost_per_1k_output_tokens: float = Field(0.0, ge=0.0)
```

**IMPORTANT**: Never expose `api_key_env_var` values in responses. Return field names only.

---

## Phase 5: Implement API Endpoints (3 hours)

**File**: `backend/api/routes/llm_configs.py`

### Endpoints to Implement

- [ ] `POST /api/v1/admin/llm-configs` - Create LLM config
- [ ] `GET /api/v1/admin/llm-configs` - List LLM configs (with filtering)
- [ ] `GET /api/v1/admin/llm-configs/{llm_config_id}` - Get LLM config detail
- [ ] `PUT /api/v1/admin/llm-configs/{llm_config_id}` - Update LLM config
- [ ] `DELETE /api/v1/admin/llm-configs/{llm_config_id}` - Delete LLM config (soft delete)
- [ ] `POST /api/v1/admin/llm-configs/{llm_config_id}/set-default` - Set as default for context

### Security Requirements

**All endpoints require**:
- JWT authentication
- `system_admin` role

**Role Check Example**:
```python
@router.post("/api/v1/admin/llm-configs")
async def create_llm_config(
    config_data: LLMConfigCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session)
):
    # Check system_admin role
    if current_user.role != "system_admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    # Create config
    service = LLMConfigService(session)
    config = await service.create_llm_config(**config_data.dict())
    return config
```

### Run Integration Tests (should PASS now)

```bash
pytest tests/integration/test_llm_config_api.py -v
```

**Expected Output**:
```
tests/integration/test_llm_config_api.py::test_create_llm_config_endpoint PASSED
tests/integration/test_llm_config_api.py::test_list_llm_configs_endpoint PASSED
... (all 6 integration tests should PASS)

Total: 6 passed, 0 failed
```

---

## Phase 6: Security Implementation (1.5 hours)

### Security Checklist

- [ ] JWT authentication on all endpoints
- [ ] `system_admin` role enforcement
- [ ] API key sanitization (never return values)
- [ ] Default enforcement with transaction locks
- [ ] Input validation with Pydantic
- [ ] SQL injection prevention (SQLAlchemy ORM only)
- [ ] Structured logging (no sensitive data in logs)

### API Key Sanitization

**Example**:
```python
def _config_to_dict(self, config: LLMConfiguration) -> Dict:
    """Convert config to dict, sanitizing api_key_env_var."""
    return {
        "llm_config_id": config.llm_config_id,
        "config_name": config.config_name,
        "provider_name": config.provider_name,
        "model_name": config.model_name,
        "api_endpoint": config.api_endpoint,
        "api_key_env_var": config.api_key_env_var,  # Field name, not value
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        # ... other fields
        # NEVER: "api_key_value": os.getenv(config.api_key_env_var)
    }
```

### Run Security Tests (should PASS now)

```bash
pytest tests/security/test_llm_config_security.py -v
```

**Expected Output**:
```
tests/security/test_llm_config_security.py::test_unauthorized_access_denied PASSED
tests/security/test_llm_config_security.py::test_non_admin_access_denied PASSED
tests/security/test_llm_config_security.py::test_api_key_not_exposed PASSED
tests/security/test_llm_config_security.py::test_default_enforcement_race_condition PASSED

Total: 4 passed, 0 failed
```

---

## Phase 7: Observability (1 hour)

### Metrics to Implement

**File**: `backend/metrics/llm_config_metrics.py`

```python
from prometheus_client import Counter, Histogram

# LLM config operations
llm_config_operations_total = Counter(
    "llm_config_operations_total",
    "Total LLM config operations",
    ["operation", "provider", "status"]
)

# LLM config API requests
llm_config_api_requests_total = Counter(
    "llm_config_api_requests_total",
    "Total LLM config API requests",
    ["endpoint", "method", "status_code"]
)

# LLM config API response time
llm_config_api_response_time_seconds = Histogram(
    "llm_config_api_response_time_seconds",
    "LLM config API response time in seconds",
    ["endpoint", "method"]
)
```

### Logging to Implement

**All operations must log**:
```python
logger.info(
    "llm_config_created",
    config_id=config.llm_config_id,
    config_name=config.config_name,
    provider_name=config.provider_name,
    usage_context=config.usage_context,
    is_default=config.is_default_for_context,
    user_id=current_user.user_id
)
```

**NEVER log**:
- API key values
- Environment variable values
- Sensitive configuration data

---

## Phase 8: Testing & Validation (1.5 hours)

### Run Full Test Suite

```bash
# All tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected output:
# Total: 26 passed, 0 failed
# Coverage: 80%+ for backend/services/llm_config_service.py
# Coverage: 80%+ for backend/api/routes/llm_configs.py
```

### Verify Coverage

```bash
pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html
# Verify 80%+ coverage for:
#   - backend/services/llm_config_service.py
#   - backend/api/routes/llm_configs.py
#   - backend/schemas/llm_config.py
```

### Manual Testing

```bash
# Start development server
uvicorn backend.main:app --reload

# Create admin user (if not exists)
# Obtain JWT token

# Test endpoint
curl -X POST http://localhost:8000/api/v1/admin/llm-configs \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "config_name": "GPT-4 Turbo",
    "provider_name": "openai",
    "model_name": "gpt-4-turbo",
    "api_endpoint": "https://api.openai.com/v1",
    "api_key_env_var": "OPENAI_API_KEY",
    "temperature": 0.3,
    "max_tokens": 2500,
    "usage_context": "classification",
    "is_default_for_context": true,
    "priority": 1,
    "cost_per_1k_input_tokens": 0.01,
    "cost_per_1k_output_tokens": 0.03
  }'

# Expected response: 201 Created with config details
```

---

## Phase 9: Code Review & Quality (30 minutes)

### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have docstrings
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] No hardcoded values (use environment variables)
- [ ] Consistent naming (snake_case for Python)

**Testing**:
- [ ] 80%+ test coverage verified
- [ ] All 26 tests passing
- [ ] No skipped tests
- [ ] Edge cases covered (invalid inputs, race conditions)

**Security**:
- [ ] JWT authentication enforced
- [ ] `system_admin` role enforced
- [ ] API keys never exposed
- [ ] SQL injection prevented (ORM only)
- [ ] Input validation comprehensive

**Observability**:
- [ ] Prometheus metrics implemented
- [ ] Structured logging implemented
- [ ] No sensitive data in logs
- [ ] All operations logged

### Run Linting

```bash
ruff check backend/
black --check backend/
mypy backend/
```

**Fix all issues before proceeding.**

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ 6 API endpoints implemented and working
- ✅ LLMConfigService with 8 methods implemented
- ✅ Multi-provider support (OpenAI, Anthropic, Ollama)
- ✅ Usage context management (classification, topic_generation, script_generation, content_extraction)
- ✅ Default enforcement (one per context)
- ✅ Priority-based fallback logic

**Testing**:
- ✅ 26 tests passing (16 unit + 6 integration + 4 security)
- ✅ 80%+ test coverage verified
- ✅ No skipped tests
- ✅ Edge cases covered

**Security**:
- ✅ JWT authentication working
- ✅ `system_admin` role enforcement working
- ✅ API keys never exposed in responses
- ✅ Default enforcement race condition prevented

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ Prometheus metrics implemented

**Documentation**:
- ✅ API endpoints documented (OpenAPI auto-generated)
- ✅ Service methods documented (docstrings)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation
2. **Don't expose API keys**: Return field names only, never values
3. **Don't allow multiple defaults**: Enforce one default per usage context
4. **Don't skip role validation**: All endpoints require `system_admin` role
5. **Don't use raw SQL**: Use SQLAlchemy ORM only
6. **Don't log sensitive data**: Never log API key values or environment variable values
7. **Don't skip validation**: Validate provider, usage context, temperature, max_tokens
8. **Don't allow duplicate names**: Enforce unique constraint on `config_name`

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Dependencies | 0.5h |
| 2 | TDD - Write Tests FIRST | 5h |
| 3 | Implement LLMConfigService | 4h |
| 4 | Implement Pydantic Models | 1h |
| 5 | Implement API Endpoints | 3h |
| 6 | Security Implementation | 1.5h |
| 7 | Observability | 1h |
| 8 | Testing & Validation | 1.5h |
| 9 | Code Review & Quality | 0.5h |
| **Total** | | **18h** |

**Note**: This estimate assumes you follow TDD rigorously and don't skip steps.

---

## References

- **Design Document**: `docs/design/DD-10-LLM-Configuration-Management-API.md` (complete specification)
- **Database Schema**: `docs/db_datamodel.md` (lines 247-292)
- **TDD Methodology**: `CLAUDE.md` + `docs/prompts/QUICK-START.md`

---

**Remember**: Quality over speed. A well-tested, properly implemented feature is worth more than a rushed, broken one.

Good luck! 🚀
