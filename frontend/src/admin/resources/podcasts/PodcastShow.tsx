import { Show, SimpleShowLayout, TextField, ChipField, ArrayField, Datagrid, DateField } from 'react-admin';

export const PodcastShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="title" />
      <TextField source="description" />
      <ChipField source="language" />
      <ChipField source="category" />
      <ArrayField source="topic_keywords" label="Topic Keywords">
        <Datagrid bulkActionButtons={false}>
          <TextField source="." label="Keyword" />
        </Datagrid>
      </ArrayField>
      <DateField source="created_at" showTime />
      <DateField source="updated_at" showTime />
    </SimpleShowLayout>
  </Show>
);
