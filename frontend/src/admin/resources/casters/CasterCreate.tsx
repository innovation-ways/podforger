import { Create, SimpleForm, TextInput, SelectInput, BooleanInput, NumberInput, ArrayInput, SimpleFormIterator, required, maxLength } from 'react-admin';

export const CasterCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="caster_name" validate={[required(), maxLength(200)]} fullWidth label="Name" />
      <TextInput source="caster_bio" multiline rows={3} validate={required()} fullWidth label="Biography" />
      <SelectInput source="role" choices={[
        { id: 'host', name: 'Host' },
        { id: 'guest', name: 'Guest' },
      ]} validate={required()} defaultValue="host" />
      <TextInput source="voice_provider" validate={required()} fullWidth label="Voice Provider" defaultValue="VibeVoice" />
      <TextInput source="voice_filename" validate={required()} fullWidth label="Voice Filename" />
      <NumberInput source="voice_speed" defaultValue={100} label="Voice Speed (%)" />
      <NumberInput source="voice_pitch" defaultValue={100} label="Voice Pitch (%)" />
      <TextInput source="language_code" defaultValue="en" label="Language Code" />
      <TextInput source="personality_traits" multiline rows={5} validate={maxLength(1000)} fullWidth />
      <ArrayInput source="expertise_areas">
        <SimpleFormIterator>
          <TextInput source="" label="Expertise Area" />
        </SimpleFormIterator>
      </ArrayInput>
      <BooleanInput source="is_active" defaultValue={true} />
    </SimpleForm>
  </Create>
);
