/**
 * Episodes List - Full CRUD with state management
 */

import React from "react";
import {
  List,
  Datagrid,
  TextField,
  DateField,
  FunctionField,
  Filter,
  SelectInput,
  ReferenceInput,
  ChipField,
  BulkDeleteButton,
  TopToolbar,
  CreateButton,
  ExportButton,
  EditButton,
  ShowButton,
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

const EpisodeFilters = (props: any) => (
  <Filter {...props}>
    <ReferenceInput source="podcastId" reference="podcasts" alwaysOn>
      <SelectInput optionText="title" />
    </ReferenceInput>
    <SelectInput
      source="status"
      choices={Object.entries(STATUS_LABELS).map(([value, label]) => ({
        id: value,
        name: label,
      }))}
      alwaysOn
    />
  </Filter>
);

const StatusBadge = ({ record }: any) => {
  if (!record) return null;
  const status = record.status;
  const color = STATUS_COLORS[status] || "default";
  const label = STATUS_LABELS[status] || status;
  return <Chip label={label} color={color} size="small" />;
};

const ListActions = () => (
  <TopToolbar>
    <CreateButton />
    <ExportButton />
  </TopToolbar>
);

export const EpisodeList = () => (
  <List
    filters={<EpisodeFilters />}
    sort={{ field: "episodeNumber", order: "DESC" }}
    perPage={25}
    actions={<ListActions />}
  >
    <Datagrid rowClick="show" bulkActionButtons={<BulkDeleteButton />}>
      <TextField source="id" label="ID" />
      <TextField source="episodeNumber" label="Episode #" />
      <TextField source="title" label="Title" />
      <FunctionField
        label="Status"
        render={(record: any) => <StatusBadge record={record} />}
      />
      <FunctionField
        source="durationSeconds"
        label="Duration"
        render={(record: any) => {
          if (!record.durationSeconds) return 'N/A';
          const minutes = Math.floor(record.durationSeconds / 60);
          const seconds = record.durationSeconds % 60;
          return `${minutes}:${seconds.toString().padStart(2, '0')}`;
        }}
      />
      <DateField source="createdAt" label="Created" showTime />
      <DateField source="updatedAt" label="Updated" showTime />
      <EditButton />
      <ShowButton />
    </Datagrid>
  </List>
);
