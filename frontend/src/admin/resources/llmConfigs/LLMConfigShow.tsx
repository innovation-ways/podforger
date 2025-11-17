import { Show, SimpleShowLayout, TextField, NumberField, BooleanField, ChipField } from 'react-admin';

export const LLMConfigShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="llmConfigId" label="ID" />
      <TextField source="configName" label="Configuration Name" />
      <ChipField source="providerName" label="Provider" />
      <TextField source="modelName" label="Model" />
      <TextField source="apiEndpoint" label="API Endpoint" />
      <TextField source="apiKeyEnvVar" label="API Key Environment Variable" />
      <TextField source="usageContext" label="Usage Context" />
      <NumberField source="temperature" />
      <NumberField source="maxTokens" label="Max Tokens" />
      <NumberField source="costPer1kInputTokens" label="Cost per 1K Input Tokens (USD)" />
      <NumberField source="costPer1kOutputTokens" label="Cost per 1K Output Tokens (USD)" />
      <NumberField source="priority" />
      <BooleanField source="isActive" label="Active" />
      <BooleanField source="isDefaultForContext" label="Default for Context" />
    </SimpleShowLayout>
  </Show>
);
