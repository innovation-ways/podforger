import { Create, SimpleForm, TextInput, SelectInput, NumberInput, BooleanInput, ArrayInput, SimpleFormIterator, PasswordInput, required, minValue, maxValue } from 'react-admin';

export const LLMConfigCreate = () => (
  <Create>
    <SimpleForm>
      <SelectInput source="provider" choices={[
        { id: 'openai', name: 'OpenAI' },
        { id: 'anthropic', name: 'Anthropic' },
        { id: 'ollama', name: 'Ollama' },
      ]} validate={required()} />
      <TextInput source="model_name" validate={required()} fullWidth />
      <TextInput source="api_endpoint_url" validate={required()} fullWidth />
      <PasswordInput source="api_key" fullWidth />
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
      <NumberInput source="temperature" validate={[minValue(0.0), maxValue(2.0)]} defaultValue={0.7} step={0.1} />
      <NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} defaultValue={4096} />
      <NumberInput source="cost_per_1k_input_tokens" step={0.000001} />
      <NumberInput source="cost_per_1k_output_tokens" step={0.000001} />
      <NumberInput source="priority" validate={[minValue(1), maxValue(10)]} defaultValue={5} />
      <BooleanInput source="enabled" defaultValue={true} />
    </SimpleForm>
  </Create>
);
