# LLM Configurations API - Backend Pydantic Updates

**Generated**: 2025-11-14
**File**: `backend/app/schemas/llm_config.py`
**Required Changes**: Add Field(alias="...") to 3 Pydantic models for camelCase support
**Status**: Ready for implementation

---

## Executive Summary

To enable the frontend to use **camelCase** field names while maintaining backward compatibility with existing snake_case usage, we need to add Pydantic field aliases to all LLM configuration schemas.

**Key Changes**:
1. Add `Field(alias="camelCase")` to all snake_case fields
2. Add `model_config = ConfigDict(populate_by_name=True)` to enable dual naming support
3. Maintain all existing validation logic

**Benefits**:
- ✅ Frontend can send camelCase (matches contract)
- ✅ Backend still works internally with snake_case
- ✅ Backward compatible with existing code
- ✅ Contract becomes single source of truth
- ✅ Type generation produces correct TypeScript types

---

## Models Requiring Updates

### Overview

| Model | Lines | Fields Requiring Aliases | Validators to Preserve |
|-------|-------|--------------------------|------------------------|
| LLMConfigCreate | 12-148 | 12 fields | 4 custom validators |
| LLMConfigUpdate | 150-292 | 12 fields | 4 custom validators |
| LLMConfigResponse | 294-316 | 15 fields | None (read-only) |

**Total Changes**: 3 models, 39 field alias additions, 8 validator preservations

---

## Model 1: LLMConfigCreate

### Current Implementation (Lines 12-148)

```python
class LLMConfigCreate(BaseModel):
    """Schema for creating LLM configuration."""

    model_config = ConfigDict(protected_namespaces=())

    config_name: str = Field(..., min_length=1, max_length=100)
    provider_name: str = Field(..., pattern="^(openai|anthropic|ollama)$")
    model_name: str = Field(..., min_length=1, max_length=100)
    api_endpoint: str | None = Field(None, max_length=255)
    api_key_env_var: str | None = Field(
        None,
        max_length=100,
        description="Environment variable name (uppercase alphanumeric + underscore, must start with letter)",
    )

    @field_validator("api_key_env_var")
    @classmethod
    def validate_env_var_name(cls, v: str | None) -> str | None:
        # ... (validation logic) ...

    @field_validator("api_endpoint")
    @classmethod
    def validate_api_endpoint(cls, v: str | None) -> str | None:
        # ... (validation logic) ...

    @field_validator("model_name")
    @classmethod
    def validate_model_name(cls, v: str) -> str:
        # ... (validation logic) ...

    @field_validator("config_name")
    @classmethod
    def validate_config_name(cls, v: str) -> str:
        # ... (validation logic) ...

    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2500, ge=1, le=100000)
    additional_parameters: dict | None = None
    usage_context: str = Field(default="default", max_length=100)
    is_default_for_context: bool = Field(default=False)
    priority: int = Field(default=1, ge=1)
    cost_per_1k_input_tokens: float = Field(default=0.0, ge=0.0)
    cost_per_1k_output_tokens: float = Field(default=0.0, ge=0.0)
```

### Updated Implementation (With camelCase Aliases)

```python
from pydantic import BaseModel, ConfigDict, Field, field_validator


class LLMConfigCreate(BaseModel):
    """Schema for creating LLM configuration.

    Supports both snake_case (internal) and camelCase (API contract) field names.
    """

    model_config = ConfigDict(
        protected_namespaces=(),
        populate_by_name=True,  # ← NEW: Enable dual naming support
    )

    # Field with alias pattern: internal_name = Field(..., alias="camelCaseName")
    config_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        alias="configName",  # ← NEW: camelCase alias
        description="Human-readable configuration name",
    )

    provider_name: str = Field(
        ...,
        pattern="^(openai|anthropic|ollama)$",
        alias="providerName",  # ← NEW: camelCase alias
        description="LLM provider name",
    )

    model_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        alias="modelName",  # ← NEW: camelCase alias
        description="Model identifier",
    )

    api_endpoint: str | None = Field(
        None,
        max_length=255,
        alias="apiEndpoint",  # ← NEW: camelCase alias
        description="API endpoint URL (optional, provider default used if not specified)",
    )

    api_key_env_var: str | None = Field(
        None,
        max_length=100,
        alias="apiKeyEnvVar",  # ← NEW: camelCase alias
        description="Environment variable name (uppercase alphanumeric + underscore, must start with letter)",
    )

    # ✅ IMPORTANT: Keep all validators unchanged - they still reference snake_case field names
    @field_validator("api_key_env_var")
    @classmethod
    def validate_env_var_name(cls, v: str | None) -> str | None:
        """Validate environment variable name to prevent path traversal attacks."""
        if v is None:
            return v

        # SECURITY FIRST: Reject suspicious patterns (path traversal, shell injection)
        suspicious_patterns = ["..", "/", "\\", "$", "`", "(", ")", "{", "}", "[", "]"]
        if any(pattern in v for pattern in suspicious_patterns):
            raise ValueError(
                "Environment variable name contains invalid characters. "
                "Only uppercase letters, numbers, and underscores are allowed."
            )

        # Check format: must start with uppercase letter
        if not v[0].isupper() or not v[0].isalpha():
            raise ValueError(
                "Environment variable name must start with an uppercase letter. "
                "Only uppercase letters, numbers, and underscores are allowed."
            )

        # Check all characters are valid
        if not all(c.isupper() or c.isdigit() or c == "_" for c in v):
            raise ValueError(
                "Environment variable name contains invalid characters. "
                "Only uppercase letters, numbers, and underscores are allowed."
            )

        return v

    @field_validator("api_endpoint")
    @classmethod
    def validate_api_endpoint(cls, v: str | None) -> str | None:
        """Validate API endpoint to prevent path traversal and shell injection attacks."""
        if v is None:
            return v

        # Detect path traversal patterns
        if ".." in v:
            raise ValueError(
                "API endpoint contains invalid path traversal pattern '..' "
            )

        # Detect absolute path patterns (Unix and Windows)
        if v.startswith("/") and not v.startswith("http://") and not v.startswith("https://"):
            raise ValueError(
                "API endpoint contains invalid absolute path starting with '/' "
            )

        # Detect Windows absolute paths
        if "\\" in v:
            raise ValueError(
                "API endpoint contains invalid backslash character '\\' "
            )

        # Detect shell injection patterns
        shell_patterns = ["`", "$(", "${", "|", ";", "&", "(", ")", "{", "}"]
        for pattern in shell_patterns:
            if pattern in v:
                raise ValueError(
                    f"API endpoint contains invalid shell metacharacter '{pattern}' "
                )

        return v

    @field_validator("model_name")
    @classmethod
    def validate_model_name(cls, v: str) -> str:
        """Validate model name to prevent shell injection attacks."""
        # Detect shell injection patterns
        shell_patterns = ["`", "$(", "${", "|", ";", "&", "(", ")", "{", "}", "../", "..\\"]
        for pattern in shell_patterns:
            if pattern in v:
                raise ValueError(
                    f"Model name contains invalid character pattern '{pattern}' "
                )

        # Detect path traversal
        if v.startswith("/") or v.startswith("\\"):
            raise ValueError(
                "Model name contains invalid absolute path pattern "
            )

        return v

    @field_validator("config_name")
    @classmethod
    def validate_config_name(cls, v: str) -> str:
        """Validate config name to prevent SQL injection and shell injection attacks."""
        # Detect path traversal patterns
        if ".." in v:
            raise ValueError(
                "Config name contains invalid path traversal pattern '..' "
            )

        # Detect absolute paths
        if v.startswith("/") or v.startswith("\\"):
            raise ValueError(
                "Config name contains invalid absolute path pattern "
            )

        # Detect shell injection patterns
        shell_patterns = ["`", "$(", "${", "|", "&", "{", "}"]
        for pattern in shell_patterns:
            if pattern in v:
                raise ValueError(
                    f"Config name contains invalid character pattern '{pattern}' "
                )

        return v

    # Continue with remaining fields
    temperature: float = Field(
        default=0.3,
        ge=0.0,
        le=2.0,
        description="LLM temperature parameter (0.0 = deterministic, 2.0 = very random)",
    )

    max_tokens: int = Field(
        default=2500,
        ge=1,
        le=100000,
        alias="maxTokens",  # ← NEW: camelCase alias
        description="Maximum tokens in LLM response",
    )

    additional_parameters: dict | None = Field(
        None,
        alias="additionalParameters",  # ← NEW: camelCase alias
        description="Provider-specific additional parameters (JSON object)",
    )

    usage_context: str = Field(
        default="default",
        max_length=100,
        alias="usageContext",  # ← NEW: camelCase alias
        description="Usage context for this configuration",
    )

    is_default_for_context: bool = Field(
        default=False,
        alias="isDefaultForContext",  # ← NEW: camelCase alias
        description="Whether this is the default configuration for the usage context",
    )

    priority: int = Field(
        default=1,
        ge=1,
        description="Priority for selection (1 = highest priority)",
    )

    cost_per_1k_input_tokens: float = Field(
        default=0.0,
        ge=0.0,
        alias="costPer1kInputTokens",  # ← NEW: camelCase alias
        description="Cost per 1000 input tokens in USD",
    )

    cost_per_1k_output_tokens: float = Field(
        default=0.0,
        ge=0.0,
        alias="costPer1kOutputTokens",  # ← NEW: camelCase alias
        description="Cost per 1000 output tokens in USD",
    )
```

### Field Changes Summary

| Field Name (snake_case) | Alias Added (camelCase) | Validators Preserved |
|-------------------------|-------------------------|----------------------|
| config_name | configName | ✅ validate_config_name |
| provider_name | providerName | ❌ None |
| model_name | modelName | ✅ validate_model_name |
| api_endpoint | apiEndpoint | ✅ validate_api_endpoint |
| api_key_env_var | apiKeyEnvVar | ✅ validate_env_var_name |
| temperature | *(no underscore)* | ❌ None |
| max_tokens | maxTokens | ❌ None |
| additional_parameters | additionalParameters | ❌ None |
| usage_context | usageContext | ❌ None |
| is_default_for_context | isDefaultForContext | ❌ None |
| priority | *(no underscore)* | ❌ None |
| cost_per_1k_input_tokens | costPer1kInputTokens | ❌ None |
| cost_per_1k_output_tokens | costPer1kOutputTokens | ❌ None |

---

## Model 2: LLMConfigUpdate

### Current Implementation (Lines 150-292)

```python
class LLMConfigUpdate(BaseModel):
    """Schema for updating LLM configuration (partial update)."""

    model_config = ConfigDict(protected_namespaces=())

    config_name: str | None = Field(None, min_length=1, max_length=100)
    provider_name: str | None = Field(None, pattern="^(openai|anthropic|ollama)$")
    # ... (all fields optional with | None)
```

### Updated Implementation

```python
class LLMConfigUpdate(BaseModel):
    """Schema for updating LLM configuration (partial update).

    All fields are optional. Supports both snake_case and camelCase field names.
    """

    model_config = ConfigDict(
        protected_namespaces=(),
        populate_by_name=True,  # ← NEW: Enable dual naming support
    )

    config_name: str | None = Field(
        None,
        min_length=1,
        max_length=100,
        alias="configName",  # ← NEW: camelCase alias
    )

    provider_name: str | None = Field(
        None,
        pattern="^(openai|anthropic|ollama)$",
        alias="providerName",  # ← NEW: camelCase alias
    )

    model_name: str | None = Field(
        None,
        min_length=1,
        max_length=100,
        alias="modelName",  # ← NEW: camelCase alias
    )

    api_endpoint: str | None = Field(
        None,
        max_length=255,
        alias="apiEndpoint",  # ← NEW: camelCase alias
    )

    api_key_env_var: str | None = Field(
        None,
        max_length=100,
        alias="apiKeyEnvVar",  # ← NEW: camelCase alias
        description="Environment variable name (uppercase alphanumeric + underscore, must start with letter)",
    )

    # ✅ IMPORTANT: Keep all validators unchanged
    @field_validator("api_key_env_var")
    @classmethod
    def validate_env_var_name(cls, v: str | None) -> str | None:
        """Validate environment variable name to prevent path traversal attacks."""
        # ... (same validation logic as LLMConfigCreate) ...
        return v

    @field_validator("api_endpoint")
    @classmethod
    def validate_api_endpoint(cls, v: str | None) -> str | None:
        """Validate API endpoint to prevent path traversal and shell injection attacks."""
        # ... (same validation logic as LLMConfigCreate) ...
        return v

    @field_validator("model_name")
    @classmethod
    def validate_model_name(cls, v: str | None) -> str | None:
        """Validate model name to prevent shell injection attacks."""
        # ... (same validation logic as LLMConfigCreate, but handle None) ...
        if v is None:
            return v
        # ... (rest of validation) ...
        return v

    @field_validator("config_name")
    @classmethod
    def validate_config_name(cls, v: str | None) -> str | None:
        """Validate config name to prevent SQL injection and shell injection attacks."""
        # ... (same validation logic as LLMConfigCreate, but handle None) ...
        if v is None:
            return v
        # ... (rest of validation) ...
        return v

    temperature: float | None = Field(None, ge=0.0, le=2.0)

    max_tokens: int | None = Field(
        None,
        ge=1,
        le=100000,
        alias="maxTokens",  # ← NEW: camelCase alias
    )

    additional_parameters: dict | None = Field(
        None,
        alias="additionalParameters",  # ← NEW: camelCase alias
    )

    usage_context: str | None = Field(
        None,
        max_length=100,
        alias="usageContext",  # ← NEW: camelCase alias
    )

    is_default_for_context: bool | None = Field(
        None,
        alias="isDefaultForContext",  # ← NEW: camelCase alias
    )

    priority: int | None = Field(None, ge=1)

    cost_per_1k_input_tokens: float | None = Field(
        None,
        ge=0.0,
        alias="costPer1kInputTokens",  # ← NEW: camelCase alias
    )

    cost_per_1k_output_tokens: float | None = Field(
        None,
        ge=0.0,
        alias="costPer1kOutputTokens",  # ← NEW: camelCase alias
    )
```

**Note**: Same field aliases as LLMConfigCreate, all validators must handle `None` values.

---

## Model 3: LLMConfigResponse

### Current Implementation (Lines 294-316)

```python
class LLMConfigResponse(BaseModel):
    """Schema for LLM configuration response."""

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    llm_config_id: int
    config_name: str
    provider_name: str
    model_name: str
    api_endpoint: str | None
    api_key_env_var: str | None
    temperature: float
    max_tokens: int
    additional_parameters: dict | None
    usage_context: str
    is_default_for_context: bool
    priority: int
    cost_per_1k_input_tokens: float
    cost_per_1k_output_tokens: float
    is_active: bool
    created_date: datetime
    updated_date: datetime | None
```

### Updated Implementation

```python
class LLMConfigResponse(BaseModel):
    """Schema for LLM configuration response.

    Returns data in camelCase for API contract compliance.
    """

    model_config = ConfigDict(
        from_attributes=True,
        protected_namespaces=(),
        populate_by_name=True,  # ← NEW: Enable dual naming support
    )

    llm_config_id: int = Field(
        ...,
        alias="llmConfigId",  # ← NEW: camelCase alias
        description="Unique configuration identifier",
    )

    config_name: str = Field(
        ...,
        alias="configName",  # ← NEW: camelCase alias
        description="Human-readable configuration name",
    )

    provider_name: str = Field(
        ...,
        alias="providerName",  # ← NEW: camelCase alias
        description="LLM provider name",
    )

    model_name: str = Field(
        ...,
        alias="modelName",  # ← NEW: camelCase alias
        description="Model identifier",
    )

    api_endpoint: str | None = Field(
        None,
        alias="apiEndpoint",  # ← NEW: camelCase alias
        description="API endpoint URL",
    )

    api_key_env_var: str | None = Field(
        None,
        alias="apiKeyEnvVar",  # ← NEW: camelCase alias
        description="Environment variable name containing API key",
    )

    temperature: float = Field(
        ...,
        description="LLM temperature parameter",
    )

    max_tokens: int = Field(
        ...,
        alias="maxTokens",  # ← NEW: camelCase alias
        description="Maximum tokens in LLM response",
    )

    additional_parameters: dict | None = Field(
        None,
        alias="additionalParameters",  # ← NEW: camelCase alias
        description="Provider-specific additional parameters",
    )

    usage_context: str = Field(
        ...,
        alias="usageContext",  # ← NEW: camelCase alias
        description="Usage context for this configuration",
    )

    is_default_for_context: bool = Field(
        ...,
        alias="isDefaultForContext",  # ← NEW: camelCase alias
        description="Whether this is the default configuration for the usage context",
    )

    priority: int = Field(
        ...,
        description="Priority for selection (1 = highest priority)",
    )

    cost_per_1k_input_tokens: float = Field(
        ...,
        alias="costPer1kInputTokens",  # ← NEW: camelCase alias
        description="Cost per 1000 input tokens in USD",
    )

    cost_per_1k_output_tokens: float = Field(
        ...,
        alias="costPer1kOutputTokens",  # ← NEW: camelCase alias
        description="Cost per 1000 output tokens in USD",
    )

    is_active: bool = Field(
        ...,
        alias="isActive",  # ← NEW: camelCase alias
        description="Whether this configuration is active (soft delete flag)",
    )

    created_date: datetime = Field(
        ...,
        alias="createdDate",  # ← NEW: camelCase alias
        description="Configuration creation timestamp",
    )

    updated_date: datetime | None = Field(
        None,
        alias="updatedDate",  # ← NEW: camelCase alias
        description="Last update timestamp",
    )
```

### Response Field Changes Summary

| Field Name (snake_case) | Alias Added (camelCase) | Type |
|-------------------------|-------------------------|------|
| llm_config_id | llmConfigId | int |
| config_name | configName | str |
| provider_name | providerName | str |
| model_name | modelName | str |
| api_endpoint | apiEndpoint | str \| None |
| api_key_env_var | apiKeyEnvVar | str \| None |
| temperature | *(no underscore)* | float |
| max_tokens | maxTokens | int |
| additional_parameters | additionalParameters | dict \| None |
| usage_context | usageContext | str |
| is_default_for_context | isDefaultForContext | bool |
| priority | *(no underscore)* | int |
| cost_per_1k_input_tokens | costPer1kInputTokens | float |
| cost_per_1k_output_tokens | costPer1kOutputTokens | float |
| is_active | isActive | bool |
| created_date | createdDate | datetime |
| updated_date | updatedDate | datetime \| None |

---

## Model 4: LLMConfigList (No Changes Required)

```python
class LLMConfigList(BaseModel):
    """Schema for paginated list of LLM configurations."""

    items: list[LLMConfigResponse]  # ← Uses updated LLMConfigResponse
    total_count: int = Field(..., alias="totalCount")  # ← NEW: camelCase alias
    page: int
    page_size: int = Field(..., alias="pageSize")  # ← NEW: camelCase alias
```

**Note**: Only needs aliases for `total_count` and `page_size`.

---

## Testing the Changes

### Test 1: Frontend Sends camelCase (New Behavior)

**Request Body** (camelCase):
```json
{
  "configName": "OpenAI GPT-4 for Scripts",
  "providerName": "openai",
  "modelName": "gpt-4",
  "apiEndpoint": "https://api.openai.com/v1",
  "apiKeyEnvVar": "OPENAI_API_KEY",
  "temperature": 0.7,
  "maxTokens": 4000,
  "additionalParameters": {
    "topP": 1.0,
    "frequencyPenalty": 0.0
  },
  "usageContext": "script_generation",
  "isDefaultForContext": true,
  "priority": 1,
  "costPer1kInputTokens": 0.03,
  "costPer1kOutputTokens": 0.06
}
```

**Pydantic Processing**:
```python
# With populate_by_name=True and aliases:
# camelCase → snake_case (internal representation)
config_data = LLMConfigCreate(**request_json)

# Result:
config_data.config_name == "OpenAI GPT-4 for Scripts"  # ✅
config_data.provider_name == "openai"  # ✅
config_data.model_name == "gpt-4"  # ✅
# ... all fields populated correctly
```

**Response** (camelCase):
```json
{
  "llmConfigId": 123,
  "configName": "OpenAI GPT-4 for Scripts",
  "providerName": "openai",
  "modelName": "gpt-4",
  "apiEndpoint": "https://api.openai.com/v1",
  "apiKeyEnvVar": "OPENAI_API_KEY",
  "temperature": 0.7,
  "maxTokens": 4000,
  "additionalParameters": {
    "topP": 1.0,
    "frequencyPenalty": 0.0
  },
  "usageContext": "script_generation",
  "isDefaultForContext": true,
  "priority": 1,
  "costPer1kInputTokens": 0.03,
  "costPer1kOutputTokens": 0.06,
  "isActive": true,
  "createdDate": "2025-11-14T10:30:00Z",
  "updatedDate": null
}
```

---

### Test 2: Backend Internal Code Uses snake_case (Backward Compatibility)

**Service Layer Code** (unchanged):
```python
# backend/app/services/llm_config_service.py
async def create_llm_config(
    self,
    config_name: str,  # ← Still uses snake_case internally
    provider_name: str,
    model_name: str,
    # ... all snake_case parameters
) -> LLMConfiguration:
    config = LLMConfiguration(
        config_name=config_name,  # ← Still uses snake_case
        provider_name=provider_name,
        model_name=model_name,
        # ...
    )
    # ... rest of service logic
```

**API Endpoint Code** (unchanged):
```python
# backend/app/api/v1/llm_configs.py
@router.post("", response_model=LLMConfigResponse)
async def create_llm_config(
    config_data: LLMConfigCreate,  # ← Pydantic handles conversion
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_owner),
) -> LLMConfigResponse:
    service = LLMConfigService(db)

    # ✅ Access fields using snake_case (internal representation)
    config = await service.create_llm_config(
        config_name=config_data.config_name,  # ← snake_case still works
        provider_name=config_data.provider_name,
        model_name=config_data.model_name,
        api_endpoint=config_data.api_endpoint,
        api_key_env_var=config_data.api_key_env_var,
        temperature=config_data.temperature,
        max_tokens=config_data.max_tokens,
        additional_parameters=config_data.additional_parameters,
        usage_context=config_data.usage_context,
        is_default_for_context=config_data.is_default_for_context,
        priority=config_data.priority,
        cost_per_1k_input_tokens=config_data.cost_per_1k_input_tokens,
        cost_per_1k_output_tokens=config_data.cost_per_1k_output_tokens,
    )
    return config
```

**Result**: ✅ No changes required to service layer or database models!

---

### Test 3: Validation Still Works

**Request with Invalid Data**:
```json
{
  "configName": "../etc/passwd",  // ❌ Path traversal attempt
  "providerName": "openai",
  "modelName": "gpt-4",
  "apiKeyEnvVar": "invalid-lowercase"  // ❌ Must be uppercase
}
```

**Validation Result**:
```python
# validate_config_name() catches path traversal
ValueError: "Config name contains invalid path traversal pattern '..'"

# validate_env_var_name() catches invalid format
ValueError: "Environment variable name must start with an uppercase letter"
```

**Result**: ✅ All security validators still work correctly!

---

## Implementation Checklist

### Step 1: Update Pydantic Schemas

- [ ] Open `backend/app/schemas/llm_config.py`
- [ ] Update `LLMConfigCreate` model:
  - [ ] Add `populate_by_name=True` to `model_config`
  - [ ] Add `alias="..."` to all 12 fields
  - [ ] Keep all 4 validators unchanged
- [ ] Update `LLMConfigUpdate` model:
  - [ ] Add `populate_by_name=True` to `model_config`
  - [ ] Add `alias="..."` to all 12 fields
  - [ ] Keep all 4 validators unchanged (ensure they handle `None`)
- [ ] Update `LLMConfigResponse` model:
  - [ ] Add `populate_by_name=True` to `model_config`
  - [ ] Add `alias="..."` to all 15 fields
- [ ] Update `LLMConfigList` model:
  - [ ] Add `alias="totalCount"` to `total_count`
  - [ ] Add `alias="pageSize"` to `page_size`

### Step 2: Verify No Other Code Changes Needed

- [ ] Check service layer: ✅ No changes needed (uses snake_case internally)
- [ ] Check API endpoints: ✅ No changes needed (Pydantic handles conversion)
- [ ] Check database models: ✅ No changes needed (uses snake_case)
- [ ] Check tests: ⚠️ May need updates to test both snake_case and camelCase

### Step 3: Add Tests for camelCase Support

Create `backend/tests/unit/schemas/test_llm_config_camelcase.py`:

```python
"""Test camelCase field name support in LLM config schemas."""

import pytest
from pydantic import ValidationError
from app.schemas.llm_config import LLMConfigCreate, LLMConfigUpdate, LLMConfigResponse


def test_create_with_camelcase():
    """Should accept camelCase field names."""
    data = {
        "configName": "Test Config",
        "providerName": "openai",
        "modelName": "gpt-4",
        "apiEndpoint": "https://api.openai.com/v1",
        "apiKeyEnvVar": "OPENAI_API_KEY",
        "temperature": 0.7,
        "maxTokens": 4000,
        "usageContext": "script_generation",
        "isDefaultForContext": True,
        "priority": 1,
        "costPer1kInputTokens": 0.03,
        "costPer1kOutputTokens": 0.06,
    }

    config = LLMConfigCreate(**data)

    # Internal representation uses snake_case
    assert config.config_name == "Test Config"
    assert config.provider_name == "openai"
    assert config.model_name == "gpt-4"
    assert config.max_tokens == 4000
    assert config.usage_context == "script_generation"


def test_create_with_snake_case():
    """Should still accept snake_case field names (backward compatibility)."""
    data = {
        "config_name": "Test Config",
        "provider_name": "openai",
        "model_name": "gpt-4",
        "api_endpoint": "https://api.openai.com/v1",
        "api_key_env_var": "OPENAI_API_KEY",
        "temperature": 0.7,
        "max_tokens": 4000,
        "usage_context": "script_generation",
        "is_default_for_context": True,
        "priority": 1,
        "cost_per_1k_input_tokens": 0.03,
        "cost_per_1k_output_tokens": 0.06,
    }

    config = LLMConfigCreate(**data)

    assert config.config_name == "Test Config"
    assert config.provider_name == "openai"


def test_create_with_mixed_case():
    """Should accept mixed snake_case and camelCase (last one wins)."""
    data = {
        "config_name": "Old Name",
        "configName": "New Name",  # This should win
        "providerName": "openai",
        "modelName": "gpt-4",
    }

    config = LLMConfigCreate(**data)

    assert config.config_name == "New Name"  # camelCase wins


def test_response_serialization_camelcase():
    """Should serialize response with camelCase field names."""
    # Mock LLMConfiguration database model
    from datetime import datetime

    class MockConfig:
        llm_config_id = 123
        config_name = "Test Config"
        provider_name = "openai"
        model_name = "gpt-4"
        api_endpoint = "https://api.openai.com/v1"
        api_key_env_var = "OPENAI_API_KEY"
        temperature = 0.7
        max_tokens = 4000
        additional_parameters = None
        usage_context = "script_generation"
        is_default_for_context = True
        priority = 1
        cost_per_1k_input_tokens = 0.03
        cost_per_1k_output_tokens = 0.06
        is_active = True
        created_date = datetime(2025, 11, 14, 10, 30, 0)
        updated_date = None

    response = LLMConfigResponse.model_validate(MockConfig())
    data = response.model_dump(by_alias=True)  # Serialize with aliases

    # Check camelCase field names
    assert "llmConfigId" in data
    assert "configName" in data
    assert "providerName" in data
    assert "modelName" in data
    assert "maxTokens" in data
    assert "usageContext" in data
    assert "isDefaultForContext" in data
    assert "costPer1kInputTokens" in data
    assert "isActive" in data
    assert "createdDate" in data

    # Check snake_case names are NOT present
    assert "llm_config_id" not in data
    assert "config_name" not in data
    assert "max_tokens" not in data
```

### Step 4: Update FastAPI Response Configuration

Update API endpoints to serialize responses with camelCase:

**File**: `backend/app/api/v1/llm_configs.py`

```python
# No changes needed to endpoint functions!
# FastAPI automatically uses aliases when response_model is specified

@router.post(
    "",
    response_model=LLMConfigResponse,  # ← FastAPI uses aliases automatically
    status_code=status.HTTP_201_CREATED,
)
async def create_llm_config(
    config_data: LLMConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_owner),
) -> LLMConfigResponse:
    # ... implementation unchanged
    return config  # ← FastAPI serializes with camelCase automatically
```

**Note**: FastAPI automatically uses `by_alias=True` when serializing response models, so responses will use camelCase field names.

---

## Verification Steps

### Manual Testing

1. **Start backend server**:
   ```bash
   cd backend
   poetry run uvicorn app.main:app --reload
   ```

2. **Test camelCase create request**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/llm-configs \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TOKEN" \
     -d '{
       "configName": "Test Config",
       "providerName": "openai",
       "modelName": "gpt-4",
       "apiKeyEnvVar": "OPENAI_API_KEY",
       "maxTokens": 4000,
       "usageContext": "script_generation"
     }'
   ```

   **Expected**: `201 Created` with camelCase response

3. **Test snake_case create request** (backward compatibility):
   ```bash
   curl -X POST http://localhost:8000/api/v1/llm-configs \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TOKEN" \
     -d '{
       "config_name": "Test Config",
       "provider_name": "openai",
       "model_name": "gpt-4",
       "api_key_env_var": "OPENAI_API_KEY",
       "max_tokens": 4000,
       "usage_context": "script_generation"
     }'
   ```

   **Expected**: `201 Created` (still works!)

4. **Inspect response format**:
   ```bash
   curl http://localhost:8000/api/v1/llm-configs/123 \
     -H "Authorization: Bearer $TOKEN" | jq
   ```

   **Expected**: Response uses camelCase field names

### Automated Testing

```bash
# Run all LLM config tests
cd backend
poetry run pytest tests/unit/schemas/test_llm_config*.py -v
poetry run pytest tests/integration/test_llm_config_api.py -v
```

---

## Rollback Plan

If issues occur, rollback is simple:

1. **Remove alias parameters** from all Field() declarations
2. **Remove `populate_by_name=True`** from model_config
3. **Commit and redeploy**

**No database migrations or service layer changes required.**

---

## Summary

### Changes Required

**Files to Modify**: 1
- `backend/app/schemas/llm_config.py` (325 lines)

**Lines to Add**: ~50 (alias parameters + model_config updates)

**Lines to Modify**: ~40 (Field() declarations)

**Validators to Preserve**: 8 (4 in Create, 4 in Update)

**Database Changes**: None

**Service Layer Changes**: None

**API Endpoint Changes**: None

### Benefits

✅ **Frontend Compatibility**: Accepts camelCase from contract
✅ **Backward Compatibility**: Still accepts snake_case
✅ **No Breaking Changes**: Existing code works unchanged
✅ **Security Maintained**: All validators preserved
✅ **Type Safety**: Generated TypeScript types match contract
✅ **Single Source of Truth**: Contract drives both frontend and backend

### Estimated Time

- **Schema Updates**: 30-45 minutes
- **Testing**: 1-2 hours
- **Verification**: 30 minutes
- **Total**: 2-3 hours

---

**END OF DOCUMENT**

**Version**: 1.0
**Last Updated**: 2025-11-14
**Next Steps**: Implement changes, run tests, verify with frontend
