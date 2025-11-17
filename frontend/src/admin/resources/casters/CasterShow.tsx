/**
 * ✅ UPDATED: Using camelCase field names from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 */

import { Show, SimpleShowLayout, TextField, BooleanField, NumberField, ArrayField, ChipField, SingleFieldList } from 'react-admin';

export const CasterShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="casterId" label="ID" />
      <TextField source="casterName" label="Name" />
      <TextField source="casterBio" label="Biography" />
      <ChipField source="role" />
      <TextField source="voiceProvider" label="Voice Provider" />
      <TextField source="voiceFilename" label="Voice Filename" />
      <NumberField source="voiceSpeed" label="Voice Speed (%)" />
      <NumberField source="voicePitch" label="Voice Pitch (%)" />
      <TextField source="languageCode" label="Language" />
      <TextField source="personalityTraits" label="Personality Traits" />
      <ArrayField source="expertiseAreas" label="Expertise Areas">
        <SingleFieldList>
          <ChipField source="$self" />
        </SingleFieldList>
      </ArrayField>
      <BooleanField source="isActive" label="Active" />
    </SimpleShowLayout>
  </Show>
);
