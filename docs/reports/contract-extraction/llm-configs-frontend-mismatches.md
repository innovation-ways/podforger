# LLM Configurations API - Frontend Compliance Report

**Generated**: 2025-11-14
**Contract**: `api-contracts/v1/llm-configs-api.yaml`
**Frontend Scanned**: `frontend/src/admin/resources/llmConfigs/`
**Status**: ❌ **FAILING** - Multiple critical field name and type mismatches

---

## Executive Summary

### Compliance Status: ❌ FAILING

- **Total Endpoints in Contract**: 12
- **Frontend Files Found**: 5
- **CRITICAL Issues (Field Name Mismatches)**: 9
- **HIGH Issues (Missing Required Fields)**: 3
- **MEDIUM Issues (Type Mismatches)**: 1
- **Overall Risk**: 🔴 **HIGH** - API calls will fail due to field name mismatches

### Critical Findings

1. **Field Naming Convention Mismatch**: Frontend uses snake_case, contract requires camelCase
2. **Field Name Discrepancies**: Several fields have completely different names (e.g., `provider` vs `providerName`)
3. **Missing Required Fields**: Frontend forms missing `configName` (required by API)
4. **Type Mismatch**: `usage_contexts` is array in frontend, but `usageContext` is string in backend/contract

---

## Detailed Issue Analysis

### CRITICAL Issues (Field Name Mismatches)

#### Issue #1: `provider` → `providerName`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests with 400 Bad Request
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:6`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:6`
- `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx:5,19`

**Current Frontend Code**:
```typescript
// LLMConfigCreate.tsx:6
<SelectInput source="provider" choices={[
  { id: 'openai', name: 'OpenAI' },
  { id: 'anthropic', name: 'Anthropic' },
  { id: 'ollama', name: 'Ollama' },
]} validate={required()} />
```

**Contract Schema**:
```yaml
providerName:
  type: string
  enum: [openai, anthropic, ollama]
  description: LLM provider name
```

**Required Fix**:
```typescript
// Change all occurrences of source="provider" to source="providerName"
<SelectInput source="providerName" choices={[
  { id: 'openai', name: 'OpenAI' },
  { id: 'anthropic', name: 'Anthropic' },
  { id: 'ollama', name: 'Ollama' },
]} validate={required()} />
```

---

#### Issue #2: `model_name` → `modelName`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:11`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:11`
- `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx:20`

**Current Frontend Code**:
```typescript
<TextInput source="model_name" validate={required()} fullWidth />
```

**Required Fix**:
```typescript
<TextInput source="modelName" validate={required()} fullWidth />
```

---

#### Issue #3: `api_endpoint_url` → `apiEndpoint`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests + field name is completely different!
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:12`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:12`

**Current Frontend Code**:
```typescript
<TextInput source="api_endpoint_url" validate={required()} fullWidth />
```

**Backend Field**: `api_endpoint` (snake_case)
**Contract Field**: `apiEndpoint` (camelCase)

**Required Fix**:
```typescript
<TextInput source="apiEndpoint" fullWidth />
// Note: Also remove validate={required()} - this field is optional
```

---

#### Issue #4: `api_key` → `apiKeyEnvVar`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests + field name is completely different!
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:13`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:13`

**Current Frontend Code**:
```typescript
<PasswordInput source="api_key" fullWidth />
```

**Backend Field**: `api_key_env_var` (snake_case)
**Contract Field**: `apiKeyEnvVar` (camelCase)
**Field Purpose**: Environment variable NAME, not the actual API key!

**Required Fix**:
```typescript
<TextInput
  source="apiKeyEnvVar"
  fullWidth
  label="API Key Environment Variable"
  helperText="Name of environment variable containing API key (e.g., OPENAI_API_KEY)"
  placeholder="OPENAI_API_KEY"
/>
// Note: Changed from PasswordInput to TextInput - this stores the env var NAME, not the key itself
```

---

#### Issue #5: `usage_contexts` → `usageContext` (Type Mismatch!)

**Severity**: 🔴 CRITICAL
**Impact**: Backend expects single string, frontend sends array!
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:14-23`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:14-23`

**Current Frontend Code** (WRONG - Array):
```typescript
<ArrayInput source="usage_contexts" validate={required()}>
  <SimpleFormIterator>
    <SelectInput label="Usage Context" choices={[
      { id: 'topic_generation', name: 'Topic Generation' },
      { id: 'classification', name: 'Classification' },
      { id: 'script_generation', name: 'Script Generation' },
      { id: 'topic_research', name: 'Topic Research' },
    ]} />
  </SimpleFormIterator>
</ArrayInput>
```

**Backend Field**: `usage_context` (string, snake_case)
**Contract Field**: `usageContext` (string, camelCase)

**Required Fix**:
```typescript
<SelectInput
  source="usageContext"
  choices={[
    { id: 'classification', name: 'Classification' },
    { id: 'topic_generation', name: 'Topic Generation' },
    { id: 'script_generation', name: 'Script Generation' },
    { id: 'content_extraction', name: 'Content Extraction' },
    { id: 'default', name: 'Default' },
  ]}
  validate={required()}
  defaultValue="default"
/>
// Note: Changed from ArrayInput to SelectInput - single value only
```

---

#### Issue #6: `max_tokens` → `maxTokens`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:25`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:25`
- `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx:22`

**Current Frontend Code**:
```typescript
<NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} defaultValue={4096} />
```

**Required Fix**:
```typescript
<NumberInput source="maxTokens" validate={[minValue(1), maxValue(100000)]} defaultValue={2500} />
// Note: Updated validation to match contract (1-100000) and default to match backend
```

---

#### Issue #7: `cost_per_1k_input_tokens` → `costPer1kInputTokens`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:26`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:26`

**Current Frontend Code**:
```typescript
<NumberInput source="cost_per_1k_input_tokens" step={0.000001} />
```

**Required Fix**:
```typescript
<NumberInput source="costPer1kInputTokens" step={0.01} defaultValue={0.0} />
```

---

#### Issue #8: `cost_per_1k_output_tokens` → `costPer1kOutputTokens`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:27`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:27`

**Current Frontend Code**:
```typescript
<NumberInput source="cost_per_1k_output_tokens" step={0.000001} />
```

**Required Fix**:
```typescript
<NumberInput source="costPer1kOutputTokens" step={0.01} defaultValue={0.0} />
```

---

#### Issue #9: `enabled` → `isActive`

**Severity**: 🔴 CRITICAL
**Impact**: Backend will reject requests
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx:29`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx:29`
- `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx:10-13,24`

**Current Frontend Code**:
```typescript
<BooleanInput source="enabled" defaultValue={true} />
```

**Required Fix**:
```typescript
<BooleanInput source="isActive" defaultValue={true} />
```

**List Filters Update**:
```typescript
// In LLMConfigList.tsx
const llmConfigFilters = [
  <SelectInput source="providerName" choices={[...]} key="provider" />,
  <SelectInput source="isActive" choices={[
    { id: 'true', name: 'Active' },
    { id: 'false', name: 'Inactive' },
  ]} key="isActive" />,
];
```

---

### HIGH Issues (Missing Required Fields)

#### Issue #10: Missing `configName` (REQUIRED)

**Severity**: 🟠 HIGH
**Impact**: Backend will reject create requests (400 Bad Request - missing required field)
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx`

**Contract Schema**:
```yaml
configName:
  type: string
  minLength: 1
  maxLength: 100
  description: Human-readable configuration name
  required: true
```

**Required Addition**:
```typescript
// Add to LLMConfigCreate.tsx after line 5
<TextInput
  source="configName"
  validate={required()}
  fullWidth
  label="Configuration Name"
  helperText="Human-readable name for this configuration (e.g., 'OpenAI GPT-4 for Scripts')"
/>
```

---

#### Issue #11: Missing `isDefaultForContext`

**Severity**: 🟠 HIGH
**Impact**: Cannot set default configurations via frontend
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx`

**Contract Schema**:
```yaml
isDefaultForContext:
  type: boolean
  default: false
  description: Whether this is the default configuration for the usage context
```

**Required Addition**:
```typescript
// Add to forms
<BooleanInput
  source="isDefaultForContext"
  defaultValue={false}
  label="Set as Default for Context"
  helperText="Only one configuration can be default per usage context"
/>
```

---

#### Issue #12: Missing `additionalParameters`

**Severity**: 🟡 MEDIUM
**Impact**: Cannot configure provider-specific parameters (e.g., topP, frequencyPenalty)
**Files Affected**:
- `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx`
- `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx`

**Contract Schema**:
```yaml
additionalParameters:
  type: object
  nullable: true
  description: Provider-specific additional parameters (JSON object)
```

**Recommended Addition** (Optional):
```typescript
import { JsonInput } from 'react-admin';

// Add to forms
<JsonInput
  source="additionalParameters"
  label="Additional Parameters (JSON)"
  helperText="Provider-specific parameters (e.g., {\"topP\": 1.0, \"frequencyPenalty\": 0.0})"
/>
```

---

### MEDIUM Issues

#### Issue #13: DataProvider Uses snake_case Query Parameters

**Severity**: 🟡 MEDIUM
**Impact**: Query parameters may not work correctly with backend
**File**: `frontend/src/admin/dataProvider.ts:80-81`

**Current Code**:
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // ❌ snake_case
  sort_order: order,  // ❌ snake_case
  ...params.filter,
};
```

**Backend Expects** (from admin endpoint):
- `sort_field` (snake_case) - Currently OK
- `sort_order` (snake_case) - Currently OK
- `page` (no underscore) - OK
- `limit` (no underscore) - OK

**Note**: This is currently working because the admin endpoint uses snake_case. However, for consistency with the contract (camelCase), this should eventually be updated if backend adopts camelCase for query parameters.

---

#### Issue #14: ID Field Mapping Uses snake_case

**Severity**: 🟡 MEDIUM
**Impact**: Works currently, but inconsistent with camelCase standard
**File**: `frontend/src/admin/dataProvider.ts:50`

**Current Code**:
```typescript
const idFieldMap: Record<string, string> = {
  // ...
  'llm-configs': 'llm_config_id',  // ❌ snake_case
  // ...
};
```

**Contract Field**: `llmConfigId` (camelCase)

**Future Fix** (after backend adaptation):
```typescript
const idFieldMap: Record<string, string> = {
  // ...
  'llm-configs': 'llmConfigId',  // ✅ camelCase
  // ...
};
```

---

## Impact Assessment

### Current State

**Frontend → Backend Communication**: ❌ **BROKEN**

| Operation | Current Status | Reason |
|-----------|---------------|--------|
| Create LLM Config | ❌ FAILS | Missing required field `configName`, all field names wrong |
| Update LLM Config | ❌ FAILS | All field names wrong |
| List LLM Configs | ⚠️ PARTIAL | Display works, filters use wrong field names |
| Get LLM Config | ⚠️ PARTIAL | Display works, but shows wrong field names |
| Delete LLM Config | ✅ WORKS | Delete doesn't require body |

### Example Failure Scenario

**User Action**: Admin clicks "Create" in LLM Configs, fills form, clicks "Save"

**Frontend Sends**:
```json
{
  "provider": "openai",
  "model_name": "gpt-4",
  "api_endpoint_url": "https://api.openai.com/v1",
  "api_key": "OPENAI_API_KEY",
  "usage_contexts": ["script_generation"],
  "temperature": 0.7,
  "max_tokens": 4000,
  "cost_per_1k_input_tokens": 0.03,
  "cost_per_1k_output_tokens": 0.06,
  "priority": 1,
  "enabled": true
}
```

**Backend Expects** (snake_case):
```json
{
  "config_name": "...",  // ❌ MISSING!
  "provider_name": "openai",  // ❌ Frontend sent "provider"
  "model_name": "gpt-4",  // ✅ OK
  "api_endpoint": "...",  // ❌ Frontend sent "api_endpoint_url"
  "api_key_env_var": "...",  // ❌ Frontend sent "api_key"
  "usage_context": "...",  // ❌ Frontend sent array "usage_contexts"
  "temperature": 0.7,  // ✅ OK
  "max_tokens": 4000,  // ✅ OK
  "additional_parameters": null,
  "is_default_for_context": false,
  "priority": 1,  // ✅ OK
  "cost_per_1k_input_tokens": 0.03,  // ✅ OK
  "cost_per_1k_output_tokens": 0.06  // ✅ OK
}
```

**Backend Response**: `400 Bad Request`
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "config_name"],
      "msg": "Field required"
    },
    {
      "type": "missing",
      "loc": ["body", "provider_name"],
      "msg": "Field required"
    },
    {
      "type": "extra_forbidden",
      "loc": ["body", "provider"],
      "msg": "Extra inputs are not permitted"
    }
  ]
}
```

---

## Recommendations

### Immediate Actions (CRITICAL Fixes)

#### Phase 1: Frontend Field Name Updates (Required Before API Works)

**Files to Update**:
1. `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx`
2. `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx`
3. `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx`

**Search and Replace Operations**:

```bash
# In all LLM config files:
sed -i 's/source="provider"/source="providerName"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="model_name"/source="modelName"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="api_endpoint_url"/source="apiEndpoint"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="api_key"/source="apiKeyEnvVar"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="max_tokens"/source="maxTokens"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="cost_per_1k_input_tokens"/source="costPer1kInputTokens"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="cost_per_1k_output_tokens"/source="costPer1kOutputTokens"/g' frontend/src/admin/resources/llmConfigs/*.tsx
sed -i 's/source="enabled"/source="isActive"/g' frontend/src/admin/resources/llmConfigs/*.tsx
```

**Manual Updates Required**:
1. Replace `ArrayInput` for `usage_contexts` with `SelectInput` for `usageContext` (single value)
2. Add `configName` TextInput (required field)
3. Add `isDefaultForContext` BooleanInput
4. Update choice values to match contract enums
5. Change `api_key` PasswordInput to `apiKeyEnvVar` TextInput with helper text

---

#### Phase 2: Backend Pydantic Model Adaptation (Enable camelCase)

**After frontend fixes**, update backend to accept BOTH snake_case and camelCase:

**File**: `backend/app/schemas/llm_config.py`

```python
from pydantic import Field, ConfigDict

class LLMConfigCreate(BaseModel):
    # Add aliases for all snake_case fields
    config_name: str = Field(..., min_length=1, max_length=100, alias="configName")
    provider_name: str = Field(..., pattern="^(openai|anthropic|ollama)$", alias="providerName")
    model_name: str = Field(..., min_length=1, max_length=100, alias="modelName")
    api_endpoint: str | None = Field(None, max_length=255, alias="apiEndpoint")
    api_key_env_var: str | None = Field(None, max_length=100, alias="apiKeyEnvVar")
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2500, ge=1, le=100000, alias="maxTokens")
    additional_parameters: dict | None = Field(None, alias="additionalParameters")
    usage_context: str = Field(default="default", max_length=100, alias="usageContext")
    is_default_for_context: bool = Field(default=False, alias="isDefaultForContext")
    priority: int = Field(default=1, ge=1)
    cost_per_1k_input_tokens: float = Field(default=0.0, ge=0.0, alias="costPer1kInputTokens")
    cost_per_1k_output_tokens: float = Field(default=0.0, ge=0.0, alias="costPer1kOutputTokens")

    model_config = ConfigDict(populate_by_name=True)
    # populate_by_name=True allows BOTH snake_case and camelCase
```

**Apply same pattern to**:
- `LLMConfigUpdate`
- `LLMConfigResponse`

---

#### Phase 3: Type Generation (After Backend Adaptation)

```bash
# Generate TypeScript types from contract
./scripts/validate-and-generate-types.sh

# This will create: frontend/src/types/api.generated.ts
```

**Generated TypeScript** (Preview):
```typescript
// Auto-generated from api-contracts/v1/llm-configs-api.yaml
export interface LLMConfigCreateRequest {
  configName: string;
  providerName: 'openai' | 'anthropic' | 'ollama';
  modelName: string;
  apiEndpoint?: string | null;
  apiKeyEnvVar?: string | null;
  temperature?: number;
  maxTokens?: number;
  additionalParameters?: Record<string, any> | null;
  usageContext?: string;
  isDefaultForContext?: boolean;
  priority?: number;
  costPer1kInputTokens?: number;
  costPer1kOutputTokens?: number;
}

export interface LLMConfigResponse {
  llmConfigId: number;
  configName: string;
  providerName: 'openai' | 'anthropic' | 'ollama';
  modelName: string;
  apiEndpoint: string | null;
  apiKeyEnvVar: string | null;
  temperature: number;
  maxTokens: number;
  additionalParameters: Record<string, any> | null;
  usageContext: string;
  isDefaultForContext: boolean;
  priority: number;
  costPer1kInputTokens: number;
  costPer1kOutputTokens: number;
  isActive: boolean;
  createdDate: string;
  updatedDate: string | null;
}
```

---

## Testing Checklist

After implementing fixes:

- [ ] **Create LLM Config**: Submit form, verify 201 Created
- [ ] **Request Body Validation**: Check browser DevTools → Network → Request body uses camelCase
- [ ] **Update LLM Config**: Edit existing config, verify 200 OK
- [ ] **List LLM Configs**: Verify list displays correctly
- [ ] **Filter by Provider**: Select provider filter, verify results
- [ ] **Filter by Active Status**: Toggle active filter, verify results
- [ ] **Delete LLM Config**: Delete config, verify 204 No Content
- [ ] **Test Button**: Click test button, verify API call succeeds
- [ ] **Set Default Config**: Enable "Set as Default", verify 409 Conflict if duplicate
- [ ] **Type Safety**: Ensure TypeScript type checking passes with generated types

---

## Migration Path

### Step 1: Update Frontend Forms (Immediate)
- Fix all field names to use camelCase
- Add missing required fields
- Fix type mismatches (array → single value)
- Estimated time: 2-3 hours

### Step 2: Update Backend Pydantic Models (Immediate)
- Add Field(alias="camelCase") to all schemas
- Add ConfigDict(populate_by_name=True)
- Test with both snake_case and camelCase inputs
- Estimated time: 1-2 hours

### Step 3: Generate TypeScript Types (After Step 2)
- Run type generation script
- Replace manual types with generated types
- Verify type safety across frontend
- Estimated time: 1 hour

### Step 4: E2E Testing (Final Verification)
- Test all CRUD operations
- Verify frontend-backend communication
- Check error handling and validation
- Estimated time: 2-3 hours

**Total Estimated Time**: 6-9 hours

---

## Success Criteria

✅ **Frontend Forms**:
- All field names use camelCase
- All required fields present
- Type mismatches resolved
- No console errors on form submission

✅ **Backend Communication**:
- Create operation returns 201 Created
- Update operation returns 200 OK
- List operation displays all configs correctly
- Filters work as expected

✅ **Type Safety**:
- TypeScript types generated from contract
- No type errors in frontend code
- Intellisense works correctly

✅ **Contract Compliance**:
- All API calls match contract schemas
- Request bodies validated successfully
- Response bodies parsed correctly

---

## Appendix A: Complete Field Mapping

| Frontend (OLD) | Backend (Current) | Contract (NEW) | Required Change |
|----------------|-------------------|----------------|-----------------|
| provider | provider_name | providerName | Rename + camelCase |
| model_name | model_name | modelName | camelCase only |
| api_endpoint_url | api_endpoint | apiEndpoint | Rename + camelCase |
| api_key | api_key_env_var | apiKeyEnvVar | Rename + camelCase + Change input type |
| usage_contexts (array) | usage_context (string) | usageContext (string) | Rename + camelCase + Type change |
| temperature | temperature | temperature | No change |
| max_tokens | max_tokens | maxTokens | camelCase only |
| cost_per_1k_input_tokens | cost_per_1k_input_tokens | costPer1kInputTokens | camelCase only |
| cost_per_1k_output_tokens | cost_per_1k_output_tokens | costPer1kOutputTokens | camelCase only |
| priority | priority | priority | No change |
| enabled | is_active | isActive | Rename + camelCase |
| *MISSING* | config_name | configName | ADD to frontend |
| *MISSING* | is_default_for_context | isDefaultForContext | ADD to frontend |
| *MISSING* | additional_parameters | additionalParameters | ADD to frontend (optional) |

---

## Appendix B: Files Requiring Updates

### Frontend Files (5 files)

1. **LLMConfigCreate.tsx** (33 lines)
   - Line 6: provider → providerName
   - Line 11: model_name → modelName
   - Line 12: api_endpoint_url → apiEndpoint (remove required validation)
   - Line 13: api_key (PasswordInput) → apiKeyEnvVar (TextInput)
   - Lines 14-23: usage_contexts (ArrayInput) → usageContext (SelectInput)
   - Line 25: max_tokens → maxTokens
   - Line 26: cost_per_1k_input_tokens → costPer1kInputTokens
   - Line 27: cost_per_1k_output_tokens → costPer1kOutputTokens
   - Line 29: enabled → isActive
   - **ADD**: configName field (required)
   - **ADD**: isDefaultForContext field

2. **LLMConfigEdit.tsx** (33 lines)
   - Same changes as LLMConfigCreate.tsx

3. **LLMConfigList.tsx** (31 lines)
   - Line 5: provider filter → providerName
   - Line 10-13: enabled filter → isActive
   - Line 19: provider column → providerName
   - Line 20: model_name column → modelName
   - Line 22: max_tokens column → maxTokens
   - Line 24: enabled column → isActive

4. **dataProvider.ts** (172 lines)
   - Line 50: 'llm_config_id' → 'llmConfigId' (future change)
   - Lines 80-81: sort_field, sort_order → sortField, sortOrder (future change, if backend adopts camelCase query params)

5. **LLMTestButton.tsx** (46 lines)
   - Line 15: URL already correct
   - No changes needed (doesn't send request body)

### Backend Files (1 file)

1. **backend/app/schemas/llm_config.py** (325 lines)
   - Update LLMConfigCreate (lines 12-148): Add Field(alias="...") to all fields
   - Update LLMConfigUpdate (lines 150-292): Add Field(alias="...") to all fields
   - Update LLMConfigResponse (lines 294-316): Add Field(alias="...") to all fields
   - Add `model_config = ConfigDict(populate_by_name=True)` to all three classes

---

**END OF REPORT**

**Document Version**: 1.0
**Last Updated**: 2025-11-14
**Next Review**: After frontend and backend fixes are implemented
