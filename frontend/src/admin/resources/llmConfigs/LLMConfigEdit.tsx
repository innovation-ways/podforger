import { Edit, SimpleForm, TextInput, SelectInput, NumberInput, BooleanInput, ArrayInput, SimpleFormIterator, PasswordInput, required, minValue, maxValue } from 'react-admin';

export const LLMConfigEdit = () => (
  <Edit>
    <SimpleForm>
      <SelectInput source="provider" choices={[
        { id: 'openai', name: 'OpenAI' },
        { id: 'anthropic', name: 'Anthropic' },
        { id: 'ollama', name: 'Ollama' },
      ]} validate={required()} />
      <TextInput source="model_name" validate={required()} fullWidth />
      <TextInput source="api_endpoint_url" validate={required()} fullWidth />
      <PasswordInput source="api_key" fullWidth helperText="Leave blank to keep current API key" />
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
      <NumberInput source="temperature" validate={[minValue(0.0), maxValue(2.0)]} step={0.1} />
      <NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} />
      <NumberInput source="cost_per_1k_input_tokens" step={0.000001} />
      <NumberInput source="cost_per_1k_output_tokens" step={0.000001} />
      <NumberInput source="priority" validate={[minValue(1), maxValue(10)]} />
      <BooleanInput source="enabled" />
    </SimpleForm>
  </Edit>
);
