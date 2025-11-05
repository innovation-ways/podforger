import { Show, SimpleShowLayout, TextField, NumberField, BooleanField, ChipField, ArrayField } from 'react-admin';

export const LLMConfigShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <ChipField source="provider" />
      <TextField source="model_name" />
      <TextField source="api_endpoint_url" />
      <ArrayField source="usage_contexts">
        <ChipField source="$self" />
      </ArrayField>
      <NumberField source="temperature" />
      <NumberField source="max_tokens" />
      <NumberField source="cost_per_1k_input_tokens" />
      <NumberField source="cost_per_1k_output_tokens" />
      <NumberField source="priority" />
      <BooleanField source="enabled" />
    </SimpleShowLayout>
  </Show>
);
