import { Create, SimpleForm, TextInput, SelectInput, BooleanInput, required, maxLength, regex } from 'react-admin';

const urlRegex = /^https?:\/\/.+/;

export const RSSSourceCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(200)]} fullWidth />
      <TextInput source="feed_url" validate={[required(), regex(urlRegex, 'Must be a valid URL')]} fullWidth />
      <SelectInput source="category" choices={[
        { id: 'Technology', name: 'Technology' },
        { id: 'Business', name: 'Business' },
        { id: 'Science', name: 'Science' },
        { id: 'Health', name: 'Health' },
        { id: 'Politics', name: 'Politics' },
        { id: 'Entertainment', name: 'Entertainment' },
        { id: 'Sports', name: 'Sports' },
        { id: 'Other', name: 'Other' },
      ]} />
      <TextInput source="description" multiline rows={3} fullWidth />
      <SelectInput source="fetch_frequency" choices={[
        { id: 'hourly', name: 'Hourly' },
        { id: 'every_6_hours', name: 'Every 6 Hours' },
        { id: 'daily', name: 'Daily' },
      ]} defaultValue="daily" validate={required()} />
      <BooleanInput source="enabled" defaultValue={true} />
    </SimpleForm>
  </Create>
);
