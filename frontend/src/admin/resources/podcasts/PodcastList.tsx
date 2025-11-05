import { List, Datagrid, TextField, ChipField, ShowButton } from 'react-admin';

export const PodcastList = () => (
  <List sort={{ field: 'title', order: 'ASC' }}>
    <Datagrid rowClick="show">
      <TextField source="title" />
      <TextField source="description" />
      <ChipField source="language" />
      <ChipField source="category" />
      <ShowButton />
    </Datagrid>
  </List>
);
