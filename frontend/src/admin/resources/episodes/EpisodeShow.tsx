/**
 * Episode Show Component - Detail View
 */

import React from "react";
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ReferenceField,
  FunctionField,
  TopToolbar,
  EditButton,
  ListButton,
} from "react-admin";
import { Chip } from "@mui/material";

const STATUS_COLORS: Record<string, any> = {
  pending: "default",
  generating_content: "info",
  generating_topics: "info",
  writing_script: "info",
  generating_audio: "info",
  processing_audio: "info",
  concatenating_audio: "info",
  completed: "success",
  failed: "error",
  cancelled: "warning",
  archived: "default",
};

const STATUS_LABELS: Record<string, string> = {
  pending: "Pending",
  generating_content: "Generating Content",
  generating_topics: "Generating Topics",
  writing_script: "Writing Script",
  generating_audio: "Generating Audio",
  processing_audio: "Processing Audio",
  concatenating_audio: "Concatenating Audio",
  completed: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
  archived: "Archived",
};

const StatusBadge = ({ record }: any) => {
  if (!record) return null;
  const status = record.status;
  const color = STATUS_COLORS[status] || "default";
  const label = STATUS_LABELS[status] || status;
  return <Chip label={label} color={color} />;
};

const ShowActions = () => (
  <TopToolbar>
    <ListButton />
    <EditButton />
  </TopToolbar>
);

export const EpisodeShow = () => (
  <Show actions={<ShowActions />}>
    <SimpleShowLayout>
      <TextField source="id" label="Episode ID" />
      <ReferenceField source="podcastId" reference="podcasts" label="Podcast">
        <TextField source="title" />
      </ReferenceField>
      <TextField source="episodeNumber" label="Episode #" />
      <TextField source="title" />
      <TextField source="description" />
      <FunctionField
        label="Status"
        render={(record: any) => <StatusBadge record={record} />}
      />
      <TextField source="audioFilePath" label="Audio File" />
      <TextField source="durationSeconds" label="Duration (seconds)" />
      <TextField source="fileSizeBytes" label="File Size (bytes)" />
      <DateField source="createdAt" label="Created" showTime />
      <DateField source="updatedAt" label="Updated" showTime />
    </SimpleShowLayout>
  </Show>
);
