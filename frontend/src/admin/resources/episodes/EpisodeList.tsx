import { List, Datagrid, TextField, ChipField, DateField, ShowButton, SelectInput } from 'react-admin';

const episodeFilters = [
  <SelectInput source="status" choices={[
    { id: 'pending', name: 'Pending' },
    { id: 'generating_content', name: 'Generating Content' },
    { id: 'generating_topics', name: 'Generating Topics' },
    { id: 'writing_script', name: 'Writing Script' },
    { id: 'generating_audio', name: 'Generating Audio' },
    { id: 'processing_audio', name: 'Processing Audio' },
    { id: 'concatenating_audio', name: 'Concatenating Audio' },
    { id: 'completed', name: 'Completed' },
    { id: 'failed', name: 'Failed' },
  ]} key="status" />,
];

export const EpisodeList = () => (
  <List filters={episodeFilters} sort={{ field: 'episode_date', order: 'DESC' }}>
    <Datagrid rowClick="show">
      <TextField source="title" />
      <DateField source="episode_date" />
      <ChipField source="status" />
      <TextField source="total_duration" label="Duration (s)" />
      <ShowButton />
    </Datagrid>
  </List>
);
