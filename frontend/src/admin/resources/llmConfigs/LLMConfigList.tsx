import { List, Datagrid, TextField, NumberField, BooleanField, ChipField, EditButton, DeleteButton, SelectInput } from 'react-admin';
import { LLMTestButton } from './LLMTestButton';

const llmConfigFilters = [
  <SelectInput source="provider" choices={[
    { id: 'openai', name: 'OpenAI' },
    { id: 'anthropic', name: 'Anthropic' },
    { id: 'ollama', name: 'Ollama' },
  ]} key="provider" />,
  <SelectInput source="enabled" choices={[
    { id: 'true', name: 'Enabled' },
    { id: 'false', name: 'Disabled' },
  ]} key="enabled" />,
];

export const LLMConfigList = () => (
  <List filters={llmConfigFilters} sort={{ field: 'priority', order: 'DESC' }}>
    <Datagrid rowClick="edit">
      <ChipField source="provider" />
      <TextField source="model_name" />
      <NumberField source="temperature" />
      <NumberField source="max_tokens" />
      <NumberField source="priority" />
      <BooleanField source="enabled" />
      <LLMTestButton />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
