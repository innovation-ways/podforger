/**
 * Episode Edit Component
 */

import React from "react";
import {
  Edit,
  SimpleForm,
  TextInput,
  SelectInput,
  required,
} from "react-admin";

const STATUS_CHOICES = [
  { id: "pending", name: "Pending" },
  { id: "generating_content", name: "Generating Content" },
  { id: "generating_topics", name: "Generating Topics" },
  { id: "writing_script", name: "Writing Script" },
  { id: "generating_audio", name: "Generating Audio" },
  { id: "processing_audio", name: "Processing Audio" },
  { id: "concatenating_audio", name: "Concatenating Audio" },
  { id: "completed", name: "Completed" },
  { id: "failed", name: "Failed" },
  { id: "cancelled", name: "Cancelled" },
  { id: "archived", name: "Archived" },
];

export const EpisodeEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="title" fullWidth />
      <TextInput source="description" multiline rows={4} fullWidth />
      <SelectInput source="status" choices={STATUS_CHOICES} validate={required()} />
    </SimpleForm>
  </Edit>
);
