import { List, Datagrid, TextField, NumberField, BooleanField, ChipField, EditButton, DeleteButton, SelectInput } from 'react-admin';
import { LLMTestButton } from './LLMTestButton';

const llmConfigFilters = [
  <SelectInput source="providerName" choices={[
    { id: 'openai', name: 'OpenAI' },
    { id: 'anthropic', name: 'Anthropic' },
    { id: 'ollama', name: 'Ollama' },
  ]} key="providerName" />,
  <SelectInput source="isActive" choices={[
    { id: 'true', name: 'Active' },
    { id: 'false', name: 'Inactive' },
  ]} key="isActive" />,
];

export const LLMConfigList = () => (
  <List filters={llmConfigFilters} sort={{ field: 'priority', order: 'DESC' }}>
    <Datagrid rowClick="edit">
      <TextField source="configName" label="Configuration Name" />
      <ChipField source="providerName" label="Provider" />
      <TextField source="modelName" label="Model" />
      <TextField source="usageContext" label="Usage Context" />
      <NumberField source="temperature" />
      <NumberField source="maxTokens" label="Max Tokens" />
      <NumberField source="priority" />
      <BooleanField source="isActive" label="Active" />
      <BooleanField source="isDefaultForContext" label="Default" />
      <LLMTestButton />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
