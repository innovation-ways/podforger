# AI Agent Prompt: Update LLM Configs API Backend Pydantic Models

**Contract**: `api-contracts/v1/llm-configs-api.yaml`

## Key Field Mappings
- `llm_config_id` → `llmConfigId`
- `config_name` → `configName`
- `model_name` → `modelName`
- `api_key_env_var` → `apiKeyEnvVar`
- `max_tokens` → `maxTokens`
- `usage_context` → `usageContext`
- `cost_per_1k_input_tokens` → `costPer1kInputTokens`
- `cost_per_1k_output_tokens` → `costPer1kOutputTokens`
- `is_active` → `isActive`
- `created_date` → `createdDate`

## Files to Update
- `backend/app/schemas/llm_config.py`

## Reference
- **Report**: `docs/reports/contract-extraction/llm-configs-backend-updates.md`
