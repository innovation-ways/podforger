# AI Agent Prompt: Update Frontend for LLM Configurations API Contract Compliance

**Contract**: `api-contracts/v1/llm-configs-api.yaml`
**Generated Types**: `frontend/src/types/api/llm-configs.generated.ts`
**Task**: Fix all snake_case field name mismatches, add missing required fields, fix type mismatches
**Standard**: OpenAPI contract uses camelCase, frontend must match

---

## Objective

Update the frontend code to use camelCase field names (as defined in the OpenAPI contract) and replace all manual type definitions with auto-generated types from the contract.

**Key Requirements**:
- ✅ Import and use generated types from `@/types/api/llm-configs.generated`
- ✅ Replace all `snake_case` field names with `camelCase`
- ✅ Add missing required fields (`configName`, `isDefaultForContext`)
- ✅ Fix type mismatches (`usage_contexts` array → `usageContext` string)
- ✅ Update all API calls to use correct field names
- ✅ Update React-Admin source attributes
- ✅ Maintain all existing functionality

---

## Generated Types Location

After running the type generation script, types are available at:
```typescript
import {
  LLMConfigCreateRequest,
  LLMConfigUpdateRequest,
  LLMConfigResponse,
  LLMConfigList,
  ErrorResponse
} from '@/types/api/llm-configs.generated';
```

---

## Files to Update

### Summary
- **3 React-Admin resource files** (LLMConfigList, LLMConfigCreate, LLMConfigEdit)
- **1 dataProvider file** (query parameters and ID mapping)
- **Total changes**: ~30 field name conversions + 3 missing fields + 1 type fix

---

## Critical Issues Overview

### CRITICAL Field Name Mismatches (9 issues)
1. `provider` → `providerName`
2. `model_name` → `modelName`
3. `api_endpoint_url` → `apiEndpoint` (field name completely different!)
4. `api_key` → `apiKeyEnvVar` (field name completely different + input type change!)
5. `usage_contexts` (array) → `usageContext` (string) - **TYPE MISMATCH!**
6. `max_tokens` → `maxTokens`
7. `cost_per_1k_input_tokens` → `costPer1kInputTokens`
8. `cost_per_1k_output_tokens` → `costPer1kOutputTokens`
9. `enabled` → `isActive`

### HIGH Missing Fields (2 issues)
10. Missing `configName` (REQUIRED - will cause 400 Bad Request)
11. Missing `isDefaultForContext` (Cannot set default configs via frontend)

### MEDIUM Additional Field
12. Missing `additionalParameters` (Optional JSON field for provider-specific parameters)

---

## File 1: `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx`

**Issues**:
- Lines 5, 10-13, 19, 20, 22, 24: Multiple snake_case field names

### Current Code (problematic sections):

**Lines 5, 10-13 - Filters**:
```typescript
const llmConfigFilters = [
  <SelectInput source="provider" choices={[  // ❌ WRONG
    { id: 'openai', name: 'OpenAI' },
    { id: 'anthropic', name: 'Anthropic' },
    { id: 'ollama', name: 'Ollama' },
  ]} key="provider" />,
  <SelectInput source="enabled" choices={[  // ❌ WRONG
    { id: 'true', name: 'Active' },
    { id: 'false', name: 'Inactive' },
  ]} key="enabled" />,
];
```

**Lines 19, 20, 22, 24 - List columns**:
```typescript
<List filters={llmConfigFilters}>
  <Datagrid rowClick="edit">
    <TextField source="id" />
    <TextField source="provider" label="Provider" />  {/* ❌ WRONG */}
    <TextField source="model_name" label="Model" />  {/* ❌ WRONG */}
    <TextField source="usage_context" label="Usage Context" />  {/* ❌ WRONG */}
    <NumberField source="max_tokens" label="Max Tokens" />  {/* ❌ WRONG */}
    <NumberField source="priority" label="Priority" />
    <BooleanField source="enabled" label="Active" />  {/* ❌ WRONG */}
    <EditButton />
    <DeleteButton />
  </Datagrid>
</List>
```

### Required Fix:

```typescript
import { LLMConfigResponse } from '@/types/api/llm-configs.generated';

const llmConfigFilters = [
  <SelectInput
    source="providerName"  // ✅ CORRECT
    choices={[
      { id: 'openai', name: 'OpenAI' },
      { id: 'anthropic', name: 'Anthropic' },
      { id: 'ollama', name: 'Ollama' },
    ]}
    key="provider"
  />,
  <SelectInput
    source="isActive"  // ✅ CORRECT
    choices={[
      { id: 'true', name: 'Active' },
      { id: 'false', name: 'Inactive' },
    ]}
    key="isActive"
  />,
];

export const LLMConfigList = () => (
  <List filters={llmConfigFilters}>
    <Datagrid rowClick="edit">
      <TextField source="id" />
      <TextField source="configName" label="Configuration Name" />  {/* ✅ NEW - show config name */}
      <TextField source="providerName" label="Provider" />  {/* ✅ CORRECT */}
      <TextField source="modelName" label="Model" />  {/* ✅ CORRECT */}
      <TextField source="usageContext" label="Usage Context" />  {/* ✅ CORRECT */}
      <NumberField source="maxTokens" label="Max Tokens" />  {/* ✅ CORRECT */}
      <NumberField source="priority" label="Priority" />
      <BooleanField source="isActive" label="Active" />  {/* ✅ CORRECT */}
      <BooleanField source="isDefaultForContext" label="Default" />  {/* ✅ NEW - show if default */}
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**Changes**:
- `provider` → `providerName` (2 places: filter and column)
- `model_name` → `modelName`
- `usage_context` → `usageContext`
- `max_tokens` → `maxTokens`
- `enabled` → `isActive` (2 places: filter and column)
- Added `configName` column (display the config name)
- Added `isDefaultForContext` column (show if config is default)

---

## File 2: `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx`

**Issues**:
- Line 6: `provider` → `providerName`
- Line 11: `model_name` → `modelName`
- Line 12: `api_endpoint_url` → `apiEndpoint` (field name mismatch)
- Line 13: `api_key` (PasswordInput) → `apiKeyEnvVar` (TextInput) (field name + input type mismatch!)
- Lines 14-23: `usage_contexts` (ArrayInput) → `usageContext` (SelectInput) (TYPE MISMATCH!)
- Line 25: `max_tokens` → `maxTokens`
- Line 26: `cost_per_1k_input_tokens` → `costPer1kInputTokens`
- Line 27: `cost_per_1k_output_tokens` → `costPer1kOutputTokens`
- Line 29: `enabled` → `isActive`
- **MISSING**: `configName` field (REQUIRED!)
- **MISSING**: `isDefaultForContext` field
- **MISSING**: `additionalParameters` field (optional)

### Current Code (problematic):

```typescript
export const LLMConfigCreate = () => (
  <Create>
    <SimpleForm>
      <SelectInput source="provider" choices={[  // ❌ WRONG
        { id: 'openai', name: 'OpenAI' },
        { id: 'anthropic', name: 'Anthropic' },
        { id: 'ollama', name: 'Ollama' },
      ]} validate={required()} />

      <TextInput source="model_name" validate={required()} fullWidth />  {/* ❌ WRONG */}
      <TextInput source="api_endpoint_url" validate={required()} fullWidth />  {/* ❌ WRONG */}
      <PasswordInput source="api_key" fullWidth />  {/* ❌ WRONG - field name AND type! */}

      {/* ❌ WRONG - Array instead of single value! */}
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

      <NumberInput source="temperature" step={0.1} defaultValue={0.3} />
      <NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} defaultValue={4096} />  {/* ❌ WRONG */
      <NumberInput source="cost_per_1k_input_tokens" step={0.000001} />  {/* ❌ WRONG */}
      <NumberInput source="cost_per_1k_output_tokens" step={0.000001} />  {/* ❌ WRONG */}
      <NumberInput source="priority" defaultValue={1} validate={minValue(1)} />
      <BooleanInput source="enabled" defaultValue={true} />  {/* ❌ WRONG */}
    </SimpleForm>
  </Create>
);
```

### Required Fix:

```typescript
import { LLMConfigCreateRequest } from '@/types/api/llm-configs.generated';
import { JsonInput } from 'react-admin';

export const LLMConfigCreate = () => (
  <Create>
    <SimpleForm>
      {/* ✅ NEW - REQUIRED FIELD */}
      <TextInput
        source="configName"
        validate={required()}
        fullWidth
        label="Configuration Name"
        helperText="Human-readable name (e.g., 'OpenAI GPT-4 for Scripts')"
      />

      <SelectInput
        source="providerName"  // ✅ CORRECT
        choices={[
          { id: 'openai', name: 'OpenAI' },
          { id: 'anthropic', name: 'Anthropic' },
          { id: 'ollama', name: 'Ollama' },
        ]}
        validate={required()}
      />

      <TextInput
        source="modelName"  // ✅ CORRECT
        validate={required()}
        fullWidth
        label="Model Name"
        helperText="Model identifier (e.g., 'gpt-4', 'claude-3-opus')"
      />

      <TextInput
        source="apiEndpoint"  // ✅ CORRECT (changed from api_endpoint_url)
        fullWidth
        label="API Endpoint URL"
        helperText="Optional - provider default used if not specified"
        placeholder="https://api.openai.com/v1"
      />

      {/* ✅ CORRECT - Changed from PasswordInput to TextInput, field name changed */}
      <TextInput
        source="apiKeyEnvVar"
        fullWidth
        label="API Key Environment Variable"
        helperText="Name of environment variable containing API key (e.g., OPENAI_API_KEY)"
        placeholder="OPENAI_API_KEY"
      />

      {/* ✅ CORRECT - Changed from ArrayInput to SelectInput (single value!) */}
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
        label="Usage Context"
        helperText="When should this configuration be used?"
      />

      <NumberInput
        source="temperature"
        step={0.1}
        min={0.0}
        max={2.0}
        defaultValue={0.3}
        label="Temperature"
        helperText="0.0 = deterministic, 2.0 = very random"
      />

      <NumberInput
        source="maxTokens"  // ✅ CORRECT
        validate={[minValue(1), maxValue(100000)]}
        defaultValue={2500}  // ✅ Updated to match backend default
        label="Max Tokens"
        helperText="Maximum tokens in LLM response (1-100000)"
      />

      {/* ✅ NEW - Optional JSON field for provider-specific parameters */}
      <JsonInput
        source="additionalParameters"
        label="Additional Parameters (JSON)"
        helperText='Provider-specific parameters (e.g., {"topP": 1.0, "frequencyPenalty": 0.0})'
      />

      {/* ✅ NEW - Required for setting default config */}
      <BooleanInput
        source="isDefaultForContext"
        defaultValue={false}
        label="Set as Default for Context"
        helperText="Only one configuration can be default per usage context"
      />

      <NumberInput
        source="priority"
        defaultValue={1}
        validate={minValue(1)}
        label="Priority"
        helperText="1 = highest priority"
      />

      <NumberInput
        source="costPer1kInputTokens"  // ✅ CORRECT
        step={0.01}
        defaultValue={0.0}
        label="Cost per 1K Input Tokens (USD)"
      />

      <NumberInput
        source="costPer1kOutputTokens"  // ✅ CORRECT
        step={0.01}
        defaultValue={0.0}
        label="Cost per 1K Output Tokens (USD)"
      />

      <BooleanInput
        source="isActive"  // ✅ CORRECT
        defaultValue={true}
        label="Active"
      />
    </SimpleForm>
  </Create>
);
```

**Changes**:
- **ADDED**: `configName` (REQUIRED - was missing!)
- `provider` → `providerName`
- `model_name` → `modelName`
- `api_endpoint_url` → `apiEndpoint` (also removed `required()` validation - it's optional)
- `api_key` (PasswordInput) → `apiKeyEnvVar` (TextInput) with helper text explaining it's the env var NAME
- `usage_contexts` (ArrayInput) → `usageContext` (SelectInput) - **TYPE FIX!**
- Updated `usageContext` choices to match contract enum
- `max_tokens` → `maxTokens` + updated validation range (1-100000) and default (2500)
- **ADDED**: `additionalParameters` (Optional JSON field)
- **ADDED**: `isDefaultForContext` (Required for setting default configs)
- `cost_per_1k_input_tokens` → `costPer1kInputTokens`
- `cost_per_1k_output_tokens` → `costPer1kOutputTokens`
- `enabled` → `isActive`

---

## File 3: `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx`

**Issues**: Same as LLMConfigCreate.tsx

### Required Fix:

**Apply the EXACT same changes as LLMConfigCreate.tsx**, but wrapped in `<Edit>` instead of `<Create>`:

```typescript
import { LLMConfigUpdateRequest } from '@/types/api/llm-configs.generated';
import { JsonInput } from 'react-admin';

export const LLMConfigEdit = () => (
  <Edit>
    <SimpleForm>
      {/* Same form fields as LLMConfigCreate.tsx */}
      <TextInput
        source="configName"
        validate={required()}
        fullWidth
        label="Configuration Name"
      />

      <SelectInput
        source="providerName"
        choices={[
          { id: 'openai', name: 'OpenAI' },
          { id: 'anthropic', name: 'Anthropic' },
          { id: 'ollama', name: 'Ollama' },
        ]}
        validate={required()}
      />

      <TextInput source="modelName" validate={required()} fullWidth />
      <TextInput source="apiEndpoint" fullWidth />
      <TextInput source="apiKeyEnvVar" fullWidth label="API Key Environment Variable" />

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
        label="Usage Context"
      />

      <NumberInput source="temperature" step={0.1} min={0.0} max={2.0} defaultValue={0.3} />
      <NumberInput source="maxTokens" validate={[minValue(1), maxValue(100000)]} defaultValue={2500} />
      <JsonInput source="additionalParameters" label="Additional Parameters (JSON)" />
      <BooleanInput source="isDefaultForContext" label="Set as Default for Context" />
      <NumberInput source="priority" defaultValue={1} validate={minValue(1)} />
      <NumberInput source="costPer1kInputTokens" step={0.01} defaultValue={0.0} />
      <NumberInput source="costPer1kOutputTokens" step={0.01} defaultValue={0.0} />
      <BooleanInput source="isActive" defaultValue={true} />
    </SimpleForm>
  </Edit>
);
```

---

## File 4: `frontend/src/admin/dataProvider.ts`

**Issues**:
- Line 50: `llm_config_id` ID field mapping (snake_case)
- Lines 80-81: Query parameter names (currently OK for snake_case admin endpoint)

### Issue 4.1: ID Field Mapping

**Current Code** (line 50):
```typescript
const idFieldMap: Record<string, string> = {
  'rss-sources': 'rss_id',
  'casters': 'caster_id',
  'podcasts': 'podcast_id',
  'episodes': 'episode_id',
  'users': 'user_id',
  'llm-configs': 'llm_config_id',  // ❌ WRONG (for future camelCase compliance)
  'task-queue': 'task_id',
  'scheduled-tasks': 'schedule_id',
};
```

**Contract Field**: `llmConfigId` (camelCase in LLMConfigResponse)

**Future Fix** (after backend fully adapted):
```typescript
const idFieldMap: Record<string, string> = {
  // ... other mappings
  'llm-configs': 'llmConfigId',  // ✅ CORRECT (camelCase)
  // ... other mappings
};
```

**Note**: The contract uses `llmConfigId` in the response. However, if the backend returns `id` field directly in the admin endpoints, you might need to use `'id'` instead. Check the actual API response format.

**Alternative** (if backend returns `id` in list):
```typescript
const idFieldMap: Record<string, string> = {
  // Most resources use 'id' field directly
  'llm-configs': 'id',  // If backend returns { id: 123, configName: "...", ... }
};
```

---

### Issue 4.2: Query Parameters (Future Enhancement)

**Current Code** (lines 80-81):
```typescript
const query = {
  page: page,
  limit: perPage,
  sort_field: convertSortField(resource, field),  // Currently OK for admin endpoint
  sort_order: order,  // Currently OK for admin endpoint
  ...params.filter,
};
```

**Admin Endpoint** currently uses:
- `sortField` (camelCase per contract)
- `sortOrder` (camelCase per contract)

**Future Fix** (when backend query params fully adopt camelCase):
```typescript
const query = {
  page: page,
  limit: perPage,
  sortField: convertSortField(resource, field),  // ✅ camelCase
  sortOrder: order,  // ✅ camelCase
  ...params.filter,
};
```

**Note**: Check the contract - admin endpoints use `sortField` and `sortOrder` (camelCase), so this might already need updating!

---

## Search and Replace Commands

To help automate the updates, use these search patterns:

### 1. Find all snake_case field usages (LLM Config-specific):
```bash
cd /home/user/podforger/frontend

# Find all files with snake_case llm config field names
rg "provider[^N]|model_name|api_endpoint_url|api_key[^E]|usage_contexts|max_tokens|cost_per_1k|enabled|llm_config_id" \
   src/admin/resources/llmConfigs/ \
   --type ts -l
```

### 2. Replace patterns (use your editor's find/replace):

**Pattern 1: List/Show Fields**
- Find: `source="provider"`
- Replace: `source="providerName"`

- Find: `source="model_name"`
- Replace: `source="modelName"`

- Find: `source="max_tokens"`
- Replace: `source="maxTokens"`

- Find: `source="enabled"`
- Replace: `source="isActive"`

- Find: `source="usage_context"`
- Replace: `source="usageContext"`

**Pattern 2: Create/Edit Fields**
- Find: `source="api_endpoint_url"`
- Replace: `source="apiEndpoint"`

- Find: `source="api_key"`
- Replace: `source="apiKeyEnvVar"`

- Find: `source="cost_per_1k_input_tokens"`
- Replace: `source="costPer1kInputTokens"`

- Find: `source="cost_per_1k_output_tokens"`
- Replace: `source="costPer1kOutputTokens"`

**Pattern 3: Special Cases (Manual)**
- Replace `<PasswordInput source="apiKeyEnvVar"` with `<TextInput source="apiKeyEnvVar"`
- Replace `<ArrayInput source="usage_contexts">...</ArrayInput>` with `<SelectInput source="usageContext">`
- Add `<TextInput source="configName"` as first field
- Add `<BooleanInput source="isDefaultForContext"`
- Add `<JsonInput source="additionalParameters"`

---

## Testing Requirements

After making the changes, verify that:

### 1. TypeScript Compilation
```bash
cd /home/user/podforger/frontend
npm run typecheck
```

**Expected**: No TypeScript errors related to field names

### 2. Import Check
```bash
# Verify generated types are imported
rg "from '@/types/api/llm-configs.generated'" src/ --type ts
```

**Expected**: At least 3 files importing generated types

### 3. No Snake Case Usage
```bash
# Verify no snake_case field access (llm config fields)
rg "\\.provider[^N]|\\.model_name|\\.api_endpoint_url|\\.api_key[^E]|\\.usage_contexts|\\.max_tokens|\\.cost_per_1k|\\.enabled" \
  src/admin/resources/llmConfigs/ --type ts
```

**Expected**: 0 results (all converted to camelCase)

### 4. React-Admin Source Attributes
```bash
# Find any remaining snake_case in source attributes (llm configs)
rg 'source="[a-z]+_[a-z_]+"' src/admin/resources/llmConfigs/ --type tsx
```

**Expected**: 0 results (all converted to camelCase)

---

## Validation Steps

1. **LLM Config List View**:
   - Navigate to `/admin/llm-configs`
   - List should display without errors
   - All columns should render correctly (configName, providerName, modelName, usageContext, maxTokens, priority, isActive, isDefaultForContext)
   - Filters should work (provider, active status)
   - No console errors about missing fields

2. **LLM Config Creation**:
   - Click "Create" button
   - Form should show all fields including:
     - ✅ configName (required)
     - ✅ providerName (required)
     - ✅ modelName (required)
     - ✅ apiEndpoint (optional)
     - ✅ apiKeyEnvVar (text input with helper text)
     - ✅ usageContext (single select, not array!)
     - ✅ temperature, maxTokens
     - ✅ additionalParameters (JSON input)
     - ✅ isDefaultForContext (checkbox)
     - ✅ priority, costs, isActive
   - Fill form and submit
   - Backend should accept camelCase fields
   - Should receive 201 Created
   - Check network tab - request body should use camelCase

3. **LLM Config Edit**:
   - Click on an existing config
   - Edit form should populate correctly
   - Modify fields and save
   - Should receive 200 OK
   - Changes should persist

4. **Data Provider**:
   - Test pagination (should send `page`, `limit`)
   - Test sorting (should send `sortField`, `sortOrder` per contract)
   - Test filtering (should work correctly)
   - Check network tab - all query params should match contract

5. **Validation Testing**:
   - Try creating config without `configName` (should fail - required field)
   - Try invalid `apiKeyEnvVar` (lowercase) - backend should reject
   - Try path traversal in `configName` (../) - backend should reject
   - Try setting duplicate default for same context - should get 409 Conflict

---

## Critical Rules

**DO NOT**:
- ❌ Change API endpoint URLs
- ❌ Modify authentication logic flow
- ❌ Remove error handling
- ❌ Change React-Admin resource configurations
- ❌ Modify any business logic

**DO**:
- ✅ Only change field names from snake_case to camelCase
- ✅ Add missing required fields (configName, isDefaultForContext)
- ✅ Fix type mismatch (ArrayInput → SelectInput for usageContext)
- ✅ Change PasswordInput to TextInput for apiKeyEnvVar (with helper text)
- ✅ Import and use generated types
- ✅ Remove manual type definitions that duplicate generated types
- ✅ Maintain all existing functionality
- ✅ Keep all error handling intact

---

## Summary of Changes

| File | Changes Required | Fields Updated |
|------|-----------------|----------------|
| LLMConfigList.tsx | Fix source attributes, filters, add missing columns | provider, model_name, usage_context, max_tokens, enabled + ADD configName, isDefaultForContext |
| LLMConfigCreate.tsx | Fix all fields, add missing fields, fix type mismatch | 9 field renames + 3 new fields (configName, isDefaultForContext, additionalParameters) + usage_contexts type fix |
| LLMConfigEdit.tsx | Same as Create | 9 field renames + 3 new fields + type fix |
| dataProvider.ts | Fix ID mapping | llm_config_id → llmConfigId (or 'id') |

**Total Files**: 4
**Total Field Conversions**: ~30+
**Missing Fields Added**: 3
**Type Fixes**: 1 (array → single value)
**Input Type Changes**: 1 (PasswordInput → TextInput)

---

## Expected Outcome

After applying these changes:

1. ✅ Frontend sends camelCase requests to backend
2. ✅ Frontend receives camelCase responses from backend
3. ✅ TypeScript enforces correct field names at compile time
4. ✅ No runtime errors from field name mismatches
5. ✅ Generated types are the single source of truth
6. ✅ Contract changes auto-propagate to frontend via type regeneration
7. ✅ React-Admin components work correctly with camelCase
8. ✅ All required fields present (configName, isDefaultForContext)
9. ✅ Type mismatch fixed (usageContext is single value, not array)
10. ✅ API key field correctly labeled as environment variable name

---

## Reference Documents

- **OpenAPI Contract**: `api-contracts/v1/llm-configs-api.yaml`
- **Generated Types**: `frontend/src/types/api/llm-configs.generated.ts`
- **Frontend Mismatches Report**: `docs/reports/contract-extraction/llm-configs-frontend-mismatches.md`
- **Backend Updates**: `docs/reports/contract-extraction/llm-configs-backend-updates.md`

---

**Agent Instructions**: Read this entire document, then update all 4 frontend files with the exact changes specified above. Use the generated types from `@/types/api/llm-configs.generated` and replace all snake_case field names with camelCase equivalents. Pay special attention to:
1. Adding missing `configName` field (REQUIRED)
2. Fixing `usage_contexts` (ArrayInput) → `usageContext` (SelectInput)
3. Changing `api_key` (PasswordInput) → `apiKeyEnvVar` (TextInput) with helper text
4. Adding `isDefaultForContext` and `additionalParameters` fields
