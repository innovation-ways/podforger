import { Show, SimpleShowLayout, TextField, BooleanField, NumberField, ArrayField, ChipField } from 'react-admin';

export const CasterShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="caster_name" label="Name" />
      <TextField source="caster_bio" label="Biography" />
      <ChipField source="role" />
      <TextField source="voice_provider" label="Voice Provider" />
      <TextField source="voice_filename" label="Voice Filename" />
      <NumberField source="voice_speed" label="Voice Speed (%)" />
      <NumberField source="voice_pitch" label="Voice Pitch (%)" />
      <TextField source="language_code" label="Language" />
      <TextField source="personality_traits" />
      <ArrayField source="expertise_areas">
        <ChipField source="$self" />
      </ArrayField>
      <BooleanField source="is_active" label="Active" />
    </SimpleShowLayout>
  </Show>
);
