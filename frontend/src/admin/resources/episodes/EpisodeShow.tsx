import { Show, SimpleShowLayout, TextField, ChipField, DateField, NumberField, ArrayField, Datagrid } from 'react-admin';

export const EpisodeShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="title" />
      <TextField source="description" />
      <DateField source="episode_date" />
      <ChipField source="status" />
      <NumberField source="total_duration" label="Total Duration (s)" />
      <TextField source="final_audio_url" label="Audio URL" />

      <ArrayField source="segments" label="Episode Segments">
        <Datagrid bulkActionButtons={false}>
          <NumberField source="order_index" label="Order" />
          <ChipField source="segment_type" label="Type" />
          <TextField source="caster_name" label="Caster" />
          <NumberField source="duration_seconds" label="Duration (s)" />
        </Datagrid>
      </ArrayField>

      <DateField source="created_at" showTime />
      <DateField source="updated_at" showTime />
    </SimpleShowLayout>
  </Show>
);
