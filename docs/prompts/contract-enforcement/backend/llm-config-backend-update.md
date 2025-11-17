# AI Agent Prompt: Update LLM Configurations API Pydantic Models

**Contract**: `api-contracts/v1/llm-configs-api.yaml`
**Target Files**: 1 backend schema file
**Task**: Add camelCase aliases to 4 Pydantic models (~39 fields)
**Standard**: OpenAPI contract uses camelCase, Pydantic internal uses snake_case

---

## Objective

Update the LLM Configurations API Pydantic models to support camelCase field names (as defined in the OpenAPI contract) while maintaining internal snake_case for database compatibility.

**Key Requirements**:
- ✅ Add `Field(alias="camelCase")` to all snake_case fields
- ✅ Add `model_config = ConfigDict(populate_by_name=True)` to all models
- ✅ Maintain backward compatibility (accepts both snake_case and camelCase)
- ✅ Preserve all existing validation logic (4 security validators)
- ✅ Update model_config dictionary syntax to ConfigDict
- ✅ Maintain all existing imports and dependencies

---

## File to Update

### File: `backend/app/schemas/llm_config.py` (4 models, 39 fields)

**Location**: `/home/user/podforger/backend/app/schemas/llm_config.py`

**Models to Update**:
1. LLMConfigCreate - 12 fields with aliases, 4 validators to preserve
2. LLMConfigUpdate - 12 fields with aliases, 4 validators to preserve
3. LLMConfigResponse - 15 fields with aliases
4. LLMConfigList - 2 fields with aliases

---

## Import Requirements

Ensure these imports are present in the schema file:

```python
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional
from datetime import datetime
```

---

## Model 1: LLMConfigCreate

**Changes Required**: Add aliases to 12 fields, preserve 4 validators

**Current Implementation** (Lines 12-148):
```python
class LLMConfigCreate(BaseModel):
    """Schema for creating LLM configuration."""

    model_config = ConfigDict(protected_namespaces=())

    config_name: str = Field(..., min_length=1, max_length=100)
    provider_name: str = Field(..., pattern="^(openai|anthropic|ollama)$")
    model_name: str = Field(..., min_length=1, max_length=100)
    api_endpoint: str | None = Field(None, max_length=255)
    api_key_env_var: str | None = Field(None, max_length=100)

    # ... validators here (4 total) ...

    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2500, ge=1, le=100000)
    additional_parameters: dict | None = None
    usage_context: str = Field(default="default", max_length=100)
    is_default_for_context: bool = Field(default=False)
    priority: int = Field(default=1, ge=1)
    cost_per_1k_input_tokens: float = Field(default=0.0, ge=0.0)
    cost_per_1k_output_tokens: float = Field(default=0.0, ge=0.0)
```

**Updated Implementation**:
```python
from pydantic import BaseModel, Field, ConfigDict, field_validator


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

### Fields Updated: 12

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

**Changes Required**: Add aliases to 12 fields, preserve 4 validators (must handle None)

**Updated Implementation**:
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

    # ✅ IMPORTANT: Keep all validators unchanged - MUST handle None values
    @field_validator("api_key_env_var")
    @classmethod
    def validate_env_var_name(cls, v: str | None) -> str | None:
        """Validate environment variable name to prevent path traversal attacks."""
        if v is None:
            return v
        # ... (same validation logic as LLMConfigCreate) ...
        return v

    @field_validator("api_endpoint")
    @classmethod
    def validate_api_endpoint(cls, v: str | None) -> str | None:
        """Validate API endpoint to prevent path traversal and shell injection attacks."""
        if v is None:
            return v
        # ... (same validation logic as LLMConfigCreate) ...
        return v

    @field_validator("model_name")
    @classmethod
    def validate_model_name(cls, v: str | None) -> str | None:
        """Validate model name to prevent shell injection attacks."""
        if v is None:
            return v
        # ... (same validation logic as LLMConfigCreate) ...
        return v

    @field_validator("config_name")
    @classmethod
    def validate_config_name(cls, v: str | None) -> str | None:
        """Validate config name to prevent SQL injection and shell injection attacks."""
        if v is None:
            return v
        # ... (same validation logic as LLMConfigCreate) ...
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

**Changes Required**: Add aliases to 15 fields

**Updated Implementation**:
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

## Model 4: LLMConfigList

**Changes Required**: Add aliases to 2 fields

```python
class LLMConfigList(BaseModel):
    """Schema for paginated list of LLM configurations."""

    model_config = ConfigDict(populate_by_name=True)

    items: list[LLMConfigResponse]  # ← Uses updated LLMConfigResponse
    total_count: int = Field(..., alias="totalCount")  # ← NEW: camelCase alias
    page: int
    page_size: int = Field(..., alias="pageSize")  # ← NEW: camelCase alias
```

---

## Testing Requirements

After making the changes, verify that:

### 1. Import Check
```bash
cd /home/user/podforger/backend
python -c "from app.schemas.llm_config import LLMConfigCreate, LLMConfigUpdate, LLMConfigResponse, LLMConfigList; print('All imports successful')"
```

### 2. CamelCase Acceptance Test
```python
from app.schemas.llm_config import LLMConfigCreate, LLMConfigResponse
from datetime import datetime

# Test LLMConfigCreate accepts camelCase
config_data = {
    "configName": "Test Config",
    "providerName": "openai",
    "modelName": "gpt-4",
    "apiEndpoint": "https://api.openai.com/v1",
    "apiKeyEnvVar": "OPENAI_API_KEY",
    "temperature": 0.7,
    "maxTokens": 4000,
    "additionalParameters": {"topP": 1.0},
    "usageContext": "script_generation",
    "isDefaultForContext": True,
    "priority": 1,
    "costPer1kInputTokens": 0.03,
    "costPer1kOutputTokens": 0.06,
}
config = LLMConfigCreate(**config_data)
assert config.config_name == "Test Config"
assert config.provider_name == "openai"
assert config.max_tokens == 4000
print("✅ LLMConfigCreate camelCase acceptance works")
```

### 3. Serialization Test
```python
# Test camelCase serialization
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
data = response.model_dump(by_alias=True)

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

# Check snake_case names are NOT present
assert "llm_config_id" not in data
assert "config_name" not in data
assert "max_tokens" not in data
print("✅ CamelCase serialization works")
```

### 4. Validator Preservation Test
```python
from pydantic import ValidationError

# Test security validators still work
try:
    bad_config = LLMConfigCreate(
        configName="../etc/passwd",  # Path traversal attempt
        providerName="openai",
        modelName="gpt-4"
    )
    assert False, "Should have raised validation error"
except ValidationError as e:
    assert "path traversal" in str(e).lower()
    print("✅ Security validators work correctly")

try:
    bad_env_var = LLMConfigCreate(
        configName="Test",
        providerName="openai",
        modelName="gpt-4",
        apiKeyEnvVar="invalid-lowercase"  # Must be uppercase
    )
    assert False, "Should have raised validation error"
except ValidationError as e:
    assert "uppercase" in str(e).lower()
    print("✅ Env var validator works correctly")
```

---

## Critical Rules

**DO NOT**:
- ❌ Remove or modify existing field validators
- ❌ Change field types or constraints
- ❌ Remove existing methods
- ❌ Modify database field names
- ❌ Change default values
- ❌ Remove backward compatibility (populate_by_name=True is required)

**DO**:
- ✅ Only add `alias="camelCase"` parameters to Field()
- ✅ Only update `model_config` syntax
- ✅ Preserve all existing validation logic
- ✅ Keep all existing imports
- ✅ Maintain exact field order

---

## Summary of Changes

| File | Models Updated | Fields with Aliases | Validators Preserved |
|------|---------------|---------------------|----------------------|
| llm_config.py | 4 | 39 | 8 (4 in Create, 4 in Update) |

**Changes**:
- LLMConfigCreate: 12 fields with aliases, 4 validators
- LLMConfigUpdate: 12 fields with aliases, 4 validators
- LLMConfigResponse: 15 fields with aliases
- LLMConfigList: 2 fields with aliases

---

## Expected Outcome

After applying these changes:

1. ✅ Backend accepts camelCase requests from frontend
2. ✅ Backend returns camelCase responses to frontend
3. ✅ Backend still accepts snake_case (backward compatibility)
4. ✅ Internal code still uses snake_case (database compatibility)
5. ✅ OpenAPI contract matches actual API behavior
6. ✅ TypeScript type generation will produce correct types
7. ✅ No breaking changes (dual support during migration)
8. ✅ All security validators preserved and functional

---

## Validation Command

After making changes, run:
```bash
cd /home/user/podforger/backend
python -m pytest tests/unit/schemas/ -v -k llm_config
python -m pytest tests/integration/api/v1/test_llm_configs.py -v
```

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/llm-configs-api.yaml`
- **Backend Update Spec**: `docs/reports/contract-extraction/llm-configs-backend-updates.md`
- **Frontend Mismatches**: `docs/reports/contract-extraction/llm-configs-frontend-mismatches.md`

---

**Agent Instructions**: Read this entire document, then update the `backend/app/schemas/llm_config.py` file with the exact changes specified above. Preserve all existing code except where explicitly instructed to modify. Pay special attention to preserving all 8 security validators (4 in Create, 4 in Update).
