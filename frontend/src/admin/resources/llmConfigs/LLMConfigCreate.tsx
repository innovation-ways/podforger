import { Create, SimpleForm, TextInput, SelectInput, NumberInput, BooleanInput, required, minValue, maxValue } from 'react-admin';

export const LLMConfigCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput
        source="configName"
        validate={required()}
        fullWidth
        label="Configuration Name"
        helperText="Human-readable name (e.g., 'OpenAI GPT-4 for Scripts')"
      />

      <SelectInput
        source="providerName"
        choices={[
          { id: 'openai', name: 'OpenAI' },
          { id: 'anthropic', name: 'Anthropic' },
          { id: 'ollama', name: 'Ollama' },
        ]}
        validate={required()}
        label="Provider"
      />

      <TextInput
        source="modelName"
        validate={required()}
        fullWidth
        label="Model Name"
        helperText="Model identifier (e.g., 'gpt-4', 'claude-3-opus')"
      />

      <TextInput
        source="apiEndpoint"
        fullWidth
        label="API Endpoint URL"
        helperText="Optional - provider default used if not specified"
        placeholder="https://api.openai.com/v1"
      />

      <TextInput
        source="apiKeyEnvVar"
        fullWidth
        label="API Key Environment Variable"
        helperText="Name of environment variable containing API key (e.g., OPENAI_API_KEY)"
        placeholder="OPENAI_API_KEY"
      />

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
        validate={[minValue(0.0), maxValue(2.0)]}
        defaultValue={0.3}
        step={0.1}
        min={0.0}
        max={2.0}
        label="Temperature"
        helperText="0.0 = deterministic, 2.0 = very random"
      />

      <NumberInput
        source="maxTokens"
        validate={[minValue(1), maxValue(100000)]}
        defaultValue={2500}
        label="Max Tokens"
        helperText="Maximum tokens in LLM response (1-100000)"
      />

      <BooleanInput
        source="isDefaultForContext"
        defaultValue={false}
        label="Set as Default for Context"
        helperText="Only one configuration can be default per usage context"
      />

      <NumberInput
        source="priority"
        validate={[minValue(1)]}
        defaultValue={1}
        label="Priority"
        helperText="1 = highest priority"
      />

      <NumberInput
        source="costPer1kInputTokens"
        step={0.01}
        defaultValue={0.0}
        label="Cost per 1K Input Tokens (USD)"
      />

      <NumberInput
        source="costPer1kOutputTokens"
        step={0.01}
        defaultValue={0.0}
        label="Cost per 1K Output Tokens (USD)"
      />

      <BooleanInput
        source="isActive"
        defaultValue={true}
        label="Active"
      />
    </SimpleForm>
  </Create>
);
