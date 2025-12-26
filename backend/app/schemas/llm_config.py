"""
Pydantic schemas for LLM Configuration API.

Defines request/response models with validation for LLM configuration endpoints.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LLMConfigCreate(BaseModel):
    """Schema for creating LLM configuration.

    Supports both snake_case (internal) and camelCase (API contract) field names.
    """

    model_config = ConfigDict(protected_namespaces=(), populate_by_name=True)

    config_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        alias="configName",
        description="Human-readable configuration name",
    )
    provider_name: str = Field(
        ...,
        pattern="^(openai|anthropic|ollama)$",
        alias="providerName",
        description="LLM provider name",
    )
    model_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        alias="modelName",
        description="Model identifier",
    )
    api_endpoint: str | None = Field(
        None,
        max_length=255,
        alias="apiEndpoint",
        description="API endpoint URL (optional, provider default used if not specified)",
    )
    api_key_env_var: str | None = Field(
        None,
        max_length=100,
        alias="apiKeyEnvVar",
        description="Environment variable name (uppercase alphanumeric + underscore, must start with letter)",
    )

    @field_validator("api_key_env_var")
    @classmethod
    def validate_env_var_name(cls, v: str | None) -> str | None:
        """Validate environment variable name to prevent path traversal attacks."""
        if v is None:
            return v

        # SECURITY FIRST: Reject suspicious patterns (path traversal, shell injection)
        # Check this BEFORE format checks to give specific security error messages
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
        alias="maxTokens",
        description="Maximum tokens in LLM response",
    )
    additional_parameters: dict | None = Field(
        None,
        alias="additionalParameters",
        description="Provider-specific additional parameters (JSON object)",
    )
    usage_context: str = Field(
        default="default",
        max_length=100,
        alias="usageContext",
        description="Usage context for this configuration",
    )
    is_default_for_context: bool = Field(
        default=False,
        alias="isDefaultForContext",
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
        alias="costPer1kInputTokens",
        description="Cost per 1000 input tokens in USD",
    )
    cost_per_1k_output_tokens: float = Field(
        default=0.0,
        ge=0.0,
        alias="costPer1kOutputTokens",
        description="Cost per 1000 output tokens in USD",
    )


class LLMConfigUpdate(BaseModel):
    """Schema for updating LLM configuration (partial update).

    All fields are optional. Supports both snake_case and camelCase field names.
    """

    model_config = ConfigDict(protected_namespaces=(), populate_by_name=True)

    config_name: str | None = Field(
        None,
        min_length=1,
        max_length=100,
        alias="configName",
    )
    provider_name: str | None = Field(
        None,
        pattern="^(openai|anthropic|ollama)$",
        alias="providerName",
    )
    model_name: str | None = Field(
        None,
        min_length=1,
        max_length=100,
        alias="modelName",
    )
    api_endpoint: str | None = Field(
        None,
        max_length=255,
        alias="apiEndpoint",
    )
    api_key_env_var: str | None = Field(
        None,
        max_length=100,
        alias="apiKeyEnvVar",
        description="Environment variable name (uppercase alphanumeric + underscore, must start with letter)",
    )

    @field_validator("api_key_env_var")
    @classmethod
    def validate_env_var_name(cls, v: str | None) -> str | None:
        """Validate environment variable name to prevent path traversal attacks."""
        if v is None:
            return v

        # SECURITY FIRST: Reject suspicious patterns (path traversal, shell injection)
        # Check this BEFORE format checks to give specific security error messages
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
    def validate_model_name(cls, v: str | None) -> str | None:
        """Validate model name to prevent shell injection attacks."""
        if v is None:
            return v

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
    def validate_config_name(cls, v: str | None) -> str | None:
        """Validate config name to prevent SQL injection and shell injection attacks."""
        if v is None:
            return v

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

    temperature: float | None = Field(None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(
        None,
        ge=1,
        le=100000,
        alias="maxTokens",
    )
    additional_parameters: dict | None = Field(
        None,
        alias="additionalParameters",
    )
    usage_context: str | None = Field(
        None,
        max_length=100,
        alias="usageContext",
    )
    is_default_for_context: bool | None = Field(
        None,
        alias="isDefaultForContext",
    )
    priority: int | None = Field(None, ge=1)
    is_active: bool | None = Field(
        None,
        alias="isActive",
        description="Whether this configuration is active (soft delete flag)",
    )
    cost_per_1k_input_tokens: float | None = Field(
        None,
        ge=0.0,
        alias="costPer1kInputTokens",
    )
    cost_per_1k_output_tokens: float | None = Field(
        None,
        ge=0.0,
        alias="costPer1kOutputTokens",
    )


class LLMConfigResponse(BaseModel):
    """Schema for LLM configuration response.

    Returns data in camelCase for API contract compliance.
    """

    model_config = ConfigDict(
        from_attributes=True,
        protected_namespaces=(),
        populate_by_name=True,
    )

    llm_config_id: int = Field(
        ...,
        alias="llmConfigId",
        description="Unique configuration identifier",
    )
    config_name: str = Field(
        ...,
        alias="configName",
        description="Human-readable configuration name",
    )
    provider_name: str = Field(
        ...,
        alias="providerName",
        description="LLM provider name",
    )
    model_name: str = Field(
        ...,
        alias="modelName",
        description="Model identifier",
    )
    api_endpoint: str | None = Field(
        None,
        alias="apiEndpoint",
        description="API endpoint URL",
    )
    api_key_env_var: str | None = Field(
        None,
        alias="apiKeyEnvVar",
        description="Environment variable name containing API key",
    )
    temperature: float = Field(
        ...,
        description="LLM temperature parameter",
    )
    max_tokens: int = Field(
        ...,
        alias="maxTokens",
        description="Maximum tokens in LLM response",
    )
    additional_parameters: dict | None = Field(
        None,
        alias="additionalParameters",
        description="Provider-specific additional parameters",
    )
    usage_context: str = Field(
        ...,
        alias="usageContext",
        description="Usage context for this configuration",
    )
    is_default_for_context: bool = Field(
        ...,
        alias="isDefaultForContext",
        description="Whether this is the default configuration for the usage context",
    )
    priority: int = Field(
        ...,
        description="Priority for selection (1 = highest priority)",
    )
    cost_per_1k_input_tokens: float = Field(
        ...,
        alias="costPer1kInputTokens",
        description="Cost per 1000 input tokens in USD",
    )
    cost_per_1k_output_tokens: float = Field(
        ...,
        alias="costPer1kOutputTokens",
        description="Cost per 1000 output tokens in USD",
    )
    is_active: bool = Field(
        ...,
        alias="isActive",
        description="Whether this configuration is active (soft delete flag)",
    )
    created_date: datetime = Field(
        ...,
        alias="createdDate",
        description="Configuration creation timestamp",
    )
    updated_date: datetime | None = Field(
        None,
        alias="updatedDate",
        description="Last update timestamp",
    )


class LLMConfigList(BaseModel):
    """Schema for paginated list of LLM configurations."""

    model_config = ConfigDict(populate_by_name=True)

    items: list[LLMConfigResponse]
    total_count: int = Field(..., alias="totalCount")
    page: int
    page_size: int = Field(..., alias="pageSize")
