/**
 * Episode Create Component
 */

import React from "react";
import {
  Create,
  SimpleForm,
  ReferenceInput,
  SelectInput,
  TextInput,
  NumberInput,
  required,
} from "react-admin";

const STATUS_CHOICES = [
  { id: "pending", name: "Pending" },
  { id: "generating_content", name: "Generating Content" },
];

export const EpisodeCreate = () => (
  <Create>
    <SimpleForm>
      <ReferenceInput source="podcastId" reference="podcasts">
        <SelectInput optionText="title" validate={required()} />
      </ReferenceInput>
      <NumberInput source="episodeNumber" label="Episode Number (auto-assigned if empty)" />
      <TextInput source="title" fullWidth />
      <SelectInput source="status" choices={STATUS_CHOICES} defaultValue="pending" />
    </SimpleForm>
  </Create>
);
