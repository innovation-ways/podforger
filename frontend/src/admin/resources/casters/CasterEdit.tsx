/**
 * ✅ UPDATED: Using camelCase field names from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 *
 * F105: Added profilePic field for caster profile pictures
 */

import { Edit, SimpleForm, TextInput, SelectInput, BooleanInput, NumberInput, ArrayInput, SimpleFormIterator, required, maxLength } from 'react-admin';

export const CasterEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="casterName" validate={[required(), maxLength(200)]} fullWidth label="Name" />
      <TextInput source="casterBio" multiline rows={3} validate={required()} fullWidth label="Biography" />
      <SelectInput source="role" choices={[
        { id: 'host', name: 'Host' },
        { id: 'guest', name: 'Guest' },
      ]} validate={required()} />
      {/* F105: Profile picture filename field */}
      <TextInput
        source="profilePic"
        label="Profile Picture Filename"
        fullWidth
        helperText="Filename in /assets/caster_pics/ (e.g., john_smith.png). Leave empty for default avatar."
      />
      <TextInput source="voiceProvider" validate={required()} fullWidth label="Voice Provider" defaultValue="VibeVoice" />
      <TextInput source="voiceFilename" validate={required()} fullWidth label="Voice Filename" />
      <NumberInput source="voiceSpeed" defaultValue={100} label="Voice Speed (%)" />
      <NumberInput source="voicePitch" defaultValue={100} label="Voice Pitch (%)" />
      <TextInput source="languageCode" defaultValue="en" label="Language Code" />
      <TextInput source="personalityTraits" label="Personality Traits" multiline rows={5} validate={maxLength(1000)} fullWidth />
      <ArrayInput source="expertiseAreas" label="Expertise Areas">
        <SimpleFormIterator>
          <TextInput source="" label="Expertise Area" />
        </SimpleFormIterator>
      </ArrayInput>
      <BooleanInput source="isActive" label="Active" defaultValue={true} />
    </SimpleForm>
  </Edit>
);
