# DD-F005 Phase 2 Step 4: Episodes CRUD - Frontend Implementation

**Document ID**: `DD-F005-Admin-Phase2-Step4-Episodes-CRUD-Frontend`
**Phase**: 2 - Content Management
**Module**: Episodes CRUD (DEV03)
**Component**: Frontend (React-Admin)
**Developer**: DEV03
**Created**: 2025-11-07
**Last Updated**: 2025-11-07

---

## Table of Contents

1. [Overview](#overview)
2. [TypeScript Types](#typescript-types)
3. [Components Architecture](#components-architecture)
4. [EpisodeList Component](#episodelist-component)
5. [EpisodeEdit Component](#episodeedit-component)
6. [EpisodeCreate Component](#episodecreate-component)
7. [EpisodeShow Component](#episodeshow-component)
8. [StatusBadge Component](#statusbadge-component)
9. [StateTransitionDialog Component](#statetransitiondialog-component)
10. [RetryButton Component](#retrybutton-component)
11. [Bulk Operations](#bulk-operations)
12. [State Management](#state-management)
13. [API Integration](#api-integration)
14. [Testing Strategy](#testing-strategy)
15. [Success Criteria](#success-criteria)

---

## Overview

### Purpose

React-Admin frontend implementation for Episodes CRUD operations within the PodForger admin panel. This module provides a comprehensive interface for:

- Episode list view with status badges and advanced filtering
- Episode state machine visualization and manual transitions
- Retry functionality for failed episodes
- Bulk operations for efficient batch management
- Real-time status tracking with color-coded indicators
- Complete CRUD operations with form validation

### Scope

**In Scope**:
- ✅ 4 main CRUD components (List, Edit, Create, Show)
- ✅ Custom status badge component with 11 state colors
- ✅ State transition dialog with reason input
- ✅ Retry button for failed episodes
- ✅ Bulk operations (cancel, archive, delete)
- ✅ Advanced filtering (podcast, status, date range)
- ✅ Form validation with error handling
- ✅ 15 unit tests with 80%+ coverage

**Out of Scope**:
- ❌ Real-time WebSocket updates
- ❌ Episode audio playback (basic display only)
- ❌ Episode generation workflow UI
- ❌ Advanced analytics dashboards
- ❌ Mobile-specific responsive components

### Goals

1. **User-Friendly Interface**: Intuitive episode management workflow
2. **State Visibility**: Clear visual indicators for all 11 episode states
3. **Manual Control**: Enable admins to manually control episode lifecycle
4. **Error Recovery**: Provide easy retry mechanism for failed episodes
5. **Bulk Efficiency**: Support batch operations for operational efficiency
6. **Data Validation**: Client-side validation before API submission

### Architecture Context

```
┌─────────────────────────────────────────────────────────┐
│           React-Admin Application                       │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Episodes Resource                               │  │
│  │  - EpisodeList (with filters, bulk actions)     │  │
│  │  - EpisodeEdit (with state controls)            │  │
│  │  - EpisodeCreate                                │  │
│  │  - EpisodeShow (detail view)                    │  │
│  └───────────┬──────────────────────────────────────┘  │
│              │                                          │
│  ┌───────────▼──────────────────────────────────────┐  │
│  │  Custom Components                               │  │
│  │  - StatusBadge (11 state colors)                │  │
│  │  - StateTransitionDialog (reason input)         │  │
│  │  - RetryButton (failed episodes only)           │  │
│  │  - EpisodeBulkActions                           │  │
│  └───────────┬──────────────────────────────────────┘  │
│              │                                          │
│  ┌───────────▼──────────────────────────────────────┐  │
│  │  React-Admin DataProvider                        │  │
│  │  - REST API client with auth                    │  │
│  │  - Request/response transformation              │  │
│  └───────────┬──────────────────────────────────────┘  │
└──────────────┼──────────────────────────────────────────┘
               │ HTTP/REST
               ▼
┌─────────────────────────────────────────────────────────┐
│                FastAPI Backend                          │
│              /admin/episodes endpoints                  │
└─────────────────────────────────────────────────────────┘
```

---

## TypeScript Types

### File: `frontend/src/admin/resources/episodes/types.ts`

```typescript
/**
 * TypeScript type definitions for Episodes resource.
 *
 * All interfaces and types for episodes admin components.
 * Matches backend API response schemas.
 */

/**
 * Episode status representing state machine states
 */
export type EpisodeStatus =
  | 'pending'
  | 'generating_content'
  | 'generating_topics'
  | 'writing_script'
  | 'generating_audio'
  | 'processing_audio'
  | 'concatenating_audio'
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'archived';

/**
 * Main Episode interface matching backend response
 */
export interface Episode {
  id: number;
  podcastId: number;
  episodeDate: string; // YYYY-MM-DD format
  status: EpisodeStatus;
  errorMessage: string | null;
  audioFilePath: string | null;
  durationSeconds: number | null;
  fileSizeBytes: number | null;
  createdAt: string; // ISO 8601 timestamp
  updatedAt: string; // ISO 8601 timestamp
}

/**
 * Request payload for creating new episode
 */
export interface EpisodeCreateRequest {
  podcastId: number;
  episodeDate: string; // YYYY-MM-DD
  status?: 'pending' | 'generating_content';
}

/**
 * Request payload for updating episode
 */
export interface EpisodeUpdateRequest {
  episodeDate?: string;
  status?: EpisodeStatus;
  errorMessage?: string | null;
}

/**
 * Request payload for state transitions
 */
export interface StateTransitionRequest {
  newState: EpisodeStatus;
  reason?: string;
}

/**
 * Response for state transition operations
 */
export interface StateTransitionResponse {
  episode: Episode;
  previousState: EpisodeStatus;
  transitionReason: string | null;
}

/**
 * Request payload for bulk state updates
 */
export interface BulkStateUpdateRequest {
  episodeIds: number[];
  newState: EpisodeStatus;
  reason?: string;
}

/**
 * Response for bulk operations
 */
export interface BulkOperationResponse {
  success: boolean;
  affectedCount: number;
  episodeIds: number[];
}

/**
 * Filter parameters for episode list
 */
export interface EpisodeFilters {
  podcastId?: number;
  status?: EpisodeStatus;
  dateFrom?: string;
  dateTo?: string;
}

/**
 * Status choice for dropdown/select inputs
 */
export interface StatusChoice {
  id: EpisodeStatus;
  name: string;
  color: 'default' | 'primary' | 'secondary' | 'error' | 'warning' | 'info' | 'success';
}

/**
 * Props for StatusBadge component
 */
export interface StatusBadgeProps {
  status: EpisodeStatus;
  size?: 'small' | 'medium';
}

/**
 * Props for StateTransitionDialog
 */
export interface StateTransitionDialogProps {
  episode: Episode;
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

/**
 * Props for RetryButton component
 */
export interface RetryButtonProps {
  record?: Episode;
}
```

---

## Components Architecture

### Component Hierarchy

```
EpisodeList (main list view)
├── EpisodeFilters
│   ├── PodcastSelect (ReferenceInput)
│   ├── StatusSelect
│   └── DateRangeInput
├── Datagrid
│   ├── TextField (ID, Date)
│   ├── ReferenceField (Podcast)
│   ├── StatusBadge (custom)
│   ├── EditButton
│   └── RetryButton (conditional)
└── EpisodeBulkActions
    ├── BulkCancelButton
    ├── BulkArchiveButton
    └── BulkDeleteButton

EpisodeEdit (edit form)
├── SimpleForm
│   ├── DateInput (episodeDate)
│   ├── ReferenceInput (podcast, disabled)
│   ├── StatusBadge (current status)
│   ├── StateTransitionButton
│   └── ErrorDisplay (if failed)
└── Toolbar
    ├── SaveButton
    └── DeleteButton

EpisodeCreate (create form)
├── SimpleForm
│   ├── ReferenceInput (podcast)
│   ├── DateInput (episodeDate)
│   └── SelectInput (initial status)
└── Toolbar
    └── SaveButton

EpisodeShow (detail view)
├── SimpleShowLayout
│   ├── TextField (all fields)
│   ├── ReferenceField (podcast)
│   ├── StatusBadge
│   ├── DateField
│   ├── AudioFileDisplay
│   └── ErrorMessageDisplay
└── TopToolbar
    ├── EditButton
    ├── RetryButton (if failed)
    └── DeleteButton
```

### File Structure

```
frontend/src/admin/resources/episodes/
├── types.ts                      # TypeScript type definitions
├── index.ts                      # Export all components
├── EpisodeList.tsx              # Main list component
├── EpisodeEdit.tsx              # Edit form component
├── EpisodeCreate.tsx            # Create form component
├── EpisodeShow.tsx              # Detail view component
├── StatusBadge.tsx              # Status badge component
├── StateTransitionDialog.tsx    # State transition dialog
├── RetryButton.tsx              # Retry button component
├── EpisodeBulkActions.tsx       # Bulk actions component
└── __tests__/                   # Test files
    ├── EpisodeList.test.tsx
    ├── EpisodeEdit.test.tsx
    ├── EpisodeCreate.test.tsx
    ├── EpisodeShow.test.tsx
    └── StatusBadge.test.tsx
```

---

## EpisodeList Component

### File: `frontend/src/admin/resources/episodes/EpisodeList.tsx`

```typescript
/**
 * EpisodeList Component
 *
 * Main list view for episodes with filters, status badges, and bulk actions.
 * Displays episodes in a data grid with pagination and sorting.
 */

import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  ReferenceField,
  ReferenceInput,
  SelectInput,
  DateInput,
  FunctionField,
  EditButton,
  DeleteButton,
  useRecordContext,
  FilterButton,
  CreateButton,
  ExportButton,
  TopToolbar,
} from 'react-admin';
import { Box, Stack } from '@mui/material';
import { StatusBadge } from './StatusBadge';
import { RetryButton } from './RetryButton';
import { EpisodeBulkActions } from './EpisodeBulkActions';
import { Episode, EpisodeStatus } from './types';

/**
 * Status choices for filter dropdown
 */
const statusChoices: Array<{ id: EpisodeStatus; name: string }> = [
  { id: 'pending', name: 'Pending' },
  { id: 'generating_content', name: 'Generating Content' },
  { id: 'generating_topics', name: 'Generating Topics' },
  { id: 'writing_script', name: 'Writing Script' },
  { id: 'generating_audio', name: 'Generating Audio' },
  { id: 'processing_audio', name: 'Processing Audio' },
  { id: 'concatenating_audio', name: 'Concatenating Audio' },
  { id: 'completed', name: 'Completed' },
  { id: 'failed', name: 'Failed' },
  { id: 'cancelled', name: 'Cancelled' },
  { id: 'archived', name: 'Archived' },
];

/**
 * Episode filters for List view
 */
const EpisodeFilters = [
  <ReferenceInput
    key="podcastId"
    source="podcastId"
    reference="podcasts"
    label="Podcast"
    alwaysOn
  >
    <SelectInput optionText="title" />
  </ReferenceInput>,
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={statusChoices}
    alwaysOn
  />,
  <DateInput
    key="dateFrom"
    source="dateFrom"
    label="From Date"
  />,
  <DateInput
    key="dateTo"
    source="dateTo"
    label="To Date"
  />,
];

/**
 * List actions toolbar
 */
const EpisodeListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton />
    <ExportButton />
  </TopToolbar>
);

/**
 * Empty state message
 */
const EpisodeEmpty = () => (
  <Box textAlign="center" m={3}>
    <h3>No episodes yet</h3>
    <p>Create your first episode to get started</p>
  </Box>
);

/**
 * Action buttons column
 */
const EpisodeActionButtons: React.FC = () => {
  const record = useRecordContext<Episode>();

  if (!record) return null;

  return (
    <Stack direction="row" spacing={1}>
      <EditButton />
      <RetryButton record={record} />
      <DeleteButton mutationMode="pessimistic" />
    </Stack>
  );
};

/**
 * Main EpisodeList component
 */
export const EpisodeList: React.FC = () => {
  return (
    <List
      filters={EpisodeFilters}
      actions={<EpisodeListActions />}
      empty={<EpisodeEmpty />}
      sort={{ field: 'episodeDate', order: 'DESC' }}
      perPage={25}
      title="Episodes"
    >
      <Datagrid
        bulkActionButtons={<EpisodeBulkActions />}
        rowClick="show"
        sx={{
          '& .column-status': {
            minWidth: 180,
          },
        }}
      >
        <TextField source="id" label="ID" />

        <ReferenceField
          source="podcastId"
          reference="podcasts"
          label="Podcast"
          link="show"
        >
          <TextField source="title" />
        </ReferenceField>

        <DateField
          source="episodeDate"
          label="Episode Date"
          options={{ year: 'numeric', month: 'short', day: 'numeric' }}
        />

        <FunctionField
          label="Status"
          render={(record: Episode) => (
            <StatusBadge status={record.status} size="small" />
          )}
        />

        <FunctionField
          label="Duration"
          render={(record: Episode) => {
            if (!record.durationSeconds) return '-';
            const minutes = Math.floor(record.durationSeconds / 60);
            const seconds = record.durationSeconds % 60;
            return `${minutes}:${seconds.toString().padStart(2, '0')}`;
          }}
        />

        <DateField
          source="createdAt"
          label="Created"
          showTime
          options={{
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
          }}
        />

        <FunctionField
          label="Actions"
          render={() => <EpisodeActionButtons />}
        />
      </Datagrid>
    </List>
  );
};
```

---

## EpisodeEdit Component

### File: `frontend/src/admin/resources/episodes/EpisodeEdit.tsx`

```typescript
/**
 * EpisodeEdit Component
 *
 * Edit form for episodes with state transition controls and error display.
 * Allows updating episode date and manually transitioning states.
 */

import React, { useState } from 'react';
import {
  Edit,
  SimpleForm,
  DateInput,
  ReferenceField,
  TextField,
  TextInput,
  Toolbar,
  SaveButton,
  DeleteButton,
  useRecordContext,
  useNotify,
  useRefresh,
} from 'react-admin';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Alert,
  Stack,
} from '@mui/material';
import { Sync as SyncIcon } from '@mui/icons-material';
import { StatusBadge } from './StatusBadge';
import { StateTransitionDialog } from './StateTransitionDialog';
import { RetryButton } from './RetryButton';
import { Episode } from './types';

/**
 * Custom toolbar with delete button
 */
const EpisodeEditToolbar: React.FC = () => (
  <Toolbar>
    <SaveButton />
    <DeleteButton mutationMode="pessimistic" />
  </Toolbar>
);

/**
 * Current status display with transition button
 */
const StatusSection: React.FC = () => {
  const record = useRecordContext<Episode>();
  const [dialogOpen, setDialogOpen] = useState(false);
  const refresh = useRefresh();

  if (!record) return null;

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Episode Status
        </Typography>

        <Stack direction="row" spacing={2} alignItems="center" sx={{ mb: 2 }}>
          <StatusBadge status={record.status} size="medium" />

          <Button
            variant="outlined"
            startIcon={<SyncIcon />}
            onClick={() => setDialogOpen(true)}
            size="small"
          >
            Change State
          </Button>

          <RetryButton record={record} />
        </Stack>

        {record.errorMessage && (
          <Alert severity="error" sx={{ mt: 2 }}>
            <Typography variant="subtitle2" gutterBottom>
              Error Details:
            </Typography>
            <Typography variant="body2">
              {record.errorMessage}
            </Typography>
          </Alert>
        )}

        <StateTransitionDialog
          episode={record}
          open={dialogOpen}
          onClose={() => setDialogOpen(false)}
          onSuccess={() => {
            setDialogOpen(false);
            refresh();
          }}
        />
      </CardContent>
    </Card>
  );
};

/**
 * Audio file information display
 */
const AudioSection: React.FC = () => {
  const record = useRecordContext<Episode>();

  if (!record || !record.audioFilePath) return null;

  const fileSizeMB = record.fileSizeBytes
    ? (record.fileSizeBytes / (1024 * 1024)).toFixed(2)
    : '-';

  const durationFormatted = record.durationSeconds
    ? `${Math.floor(record.durationSeconds / 60)}:${(record.durationSeconds % 60).toString().padStart(2, '0')}`
    : '-';

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Audio Information
        </Typography>

        <Stack spacing={1}>
          <Typography variant="body2">
            <strong>File Path:</strong> {record.audioFilePath}
          </Typography>
          <Typography variant="body2">
            <strong>Duration:</strong> {durationFormatted}
          </Typography>
          <Typography variant="body2">
            <strong>File Size:</strong> {fileSizeMB} MB
          </Typography>
        </Stack>
      </CardContent>
    </Card>
  );
};

/**
 * Main EpisodeEdit component
 */
export const EpisodeEdit: React.FC = () => {
  return (
    <Edit title="Edit Episode" mutationMode="pessimistic">
      <SimpleForm toolbar={<EpisodeEditToolbar />}>
        <Box sx={{ width: '100%', maxWidth: 800 }}>
          {/* Status and state controls */}
          <StatusSection />

          {/* Audio information */}
          <AudioSection />

          {/* Basic information card */}
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Basic Information
              </Typography>

              <Stack spacing={2}>
                <ReferenceField
                  source="podcastId"
                  reference="podcasts"
                  label="Podcast"
                  link="show"
                >
                  <TextField source="title" />
                </ReferenceField>

                <DateInput
                  source="episodeDate"
                  label="Episode Date"
                  required
                  helperText="Date for this episode (YYYY-MM-DD)"
                />

                <TextField
                  source="createdAt"
                  label="Created At"
                />

                <TextField
                  source="updatedAt"
                  label="Last Updated"
                />
              </Stack>
            </CardContent>
          </Card>
        </Box>
      </SimpleForm>
    </Edit>
  );
};
```

---

## EpisodeCreate Component

### File: `frontend/src/admin/resources/episodes/EpisodeCreate.tsx`

```typescript
/**
 * EpisodeCreate Component
 *
 * Create form for new episodes with podcast selection and date input.
 */

import React from 'react';
import {
  Create,
  SimpleForm,
  ReferenceInput,
  SelectInput,
  DateInput,
  required,
  Toolbar,
  SaveButton,
} from 'react-admin';
import {
  Card,
  CardContent,
  Typography,
  Alert,
} from '@mui/material';
import { Episode, EpisodeStatus } from './types';

/**
 * Initial status choices for new episodes
 */
const initialStatusChoices: Array<{ id: EpisodeStatus; name: string }> = [
  { id: 'pending', name: 'Pending (default)' },
  { id: 'generating_content', name: 'Start Immediately' },
];

/**
 * Custom toolbar with only save button
 */
const EpisodeCreateToolbar: React.FC = () => (
  <Toolbar>
    <SaveButton />
  </Toolbar>
);

/**
 * Main EpisodeCreate component
 */
export const EpisodeCreate: React.FC = () => {
  return (
    <Create title="Create New Episode" redirect="show">
      <SimpleForm
        toolbar={<EpisodeCreateToolbar />}
        defaultValues={{
          status: 'pending',
          episodeDate: new Date().toISOString().split('T')[0], // Today's date
        }}
      >
        <Card sx={{ maxWidth: 600, mx: 'auto' }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              New Episode
            </Typography>

            <Alert severity="info" sx={{ mb: 3 }}>
              Creating an episode will trigger the episode generation pipeline.
              The episode will fetch articles, generate topics, write scripts,
              and produce audio automatically.
            </Alert>

            <ReferenceInput
              source="podcastId"
              reference="podcasts"
              label="Podcast"
              validate={[required()]}
            >
              <SelectInput
                optionText="title"
                helperText="Select the podcast for this episode"
              />
            </ReferenceInput>

            <DateInput
              source="episodeDate"
              label="Episode Date"
              validate={[required()]}
              helperText="Date for this episode (YYYY-MM-DD)"
            />

            <SelectInput
              source="status"
              label="Initial Status"
              choices={initialStatusChoices}
              helperText="Choose 'Pending' to queue for later, or 'Start Immediately' to begin generation"
              defaultValue="pending"
            />
          </CardContent>
        </Card>
      </SimpleForm>
    </Create>
  );
};
```

---

## EpisodeShow Component

### File: `frontend/src/admin/resources/episodes/EpisodeShow.tsx`

```typescript
/**
 * EpisodeShow Component
 *
 * Detail view for episodes showing all information including status,
 * audio details, and related segments.
 */

import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ReferenceField,
  FunctionField,
  useRecordContext,
  TopToolbar,
  EditButton,
  DeleteButton,
} from 'react-admin';
import {
  Card,
  CardContent,
  Typography,
  Grid,
  Alert,
  Chip,
  Stack,
  Box,
} from '@mui/material';
import {
  CheckCircle as CompletedIcon,
  Error as ErrorIcon,
  Pending as PendingIcon,
} from '@mui/icons-material';
import { StatusBadge } from './StatusBadge';
import { RetryButton } from './RetryButton';
import { Episode } from './types';

/**
 * Top toolbar with action buttons
 */
const EpisodeShowActions: React.FC = () => {
  const record = useRecordContext<Episode>();

  return (
    <TopToolbar>
      <EditButton />
      {record && <RetryButton record={record} />}
      <DeleteButton mutationMode="pessimistic" />
    </TopToolbar>
  );
};

/**
 * Status overview card
 */
const StatusOverviewCard: React.FC = () => {
  const record = useRecordContext<Episode>();

  if (!record) return null;

  const getStatusIcon = () => {
    if (record.status === 'completed') return <CompletedIcon color="success" />;
    if (record.status === 'failed') return <ErrorIcon color="error" />;
    return <PendingIcon color="action" />;
  };

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Stack direction="row" spacing={2} alignItems="center" sx={{ mb: 2 }}>
          {getStatusIcon()}
          <Typography variant="h6">Episode Status</Typography>
        </Stack>

        <StatusBadge status={record.status} size="medium" />

        {record.errorMessage && (
          <Alert severity="error" sx={{ mt: 2 }}>
            <Typography variant="subtitle2" gutterBottom>
              Error Details:
            </Typography>
            <Typography variant="body2">
              {record.errorMessage}
            </Typography>
          </Alert>
        )}
      </CardContent>
    </Card>
  );
};

/**
 * Episode details card
 */
const DetailsCard: React.FC = () => {
  const record = useRecordContext<Episode>();

  if (!record) return null;

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Episode Details
        </Typography>

        <Grid container spacing={2}>
          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              Episode ID
            </Typography>
            <Typography variant="body1">
              {record.id}
            </Typography>
          </Grid>

          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              Episode Date
            </Typography>
            <Typography variant="body1">
              {new Date(record.episodeDate).toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
              })}
            </Typography>
          </Grid>

          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              Created At
            </Typography>
            <Typography variant="body1">
              {new Date(record.createdAt).toLocaleString()}
            </Typography>
          </Grid>

          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              Last Updated
            </Typography>
            <Typography variant="body1">
              {new Date(record.updatedAt).toLocaleString()}
            </Typography>
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
};

/**
 * Audio information card
 */
const AudioInfoCard: React.FC = () => {
  const record = useRecordContext<Episode>();

  if (!record || !record.audioFilePath) {
    return (
      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Audio Information
          </Typography>
          <Alert severity="info">
            Audio file not yet generated for this episode.
          </Alert>
        </CardContent>
      </Card>
    );
  }

  const fileSizeMB = record.fileSizeBytes
    ? (record.fileSizeBytes / (1024 * 1024)).toFixed(2)
    : '-';

  const durationFormatted = record.durationSeconds
    ? `${Math.floor(record.durationSeconds / 60)}:${(record.durationSeconds % 60).toString().padStart(2, '0')}`
    : '-';

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Audio Information
        </Typography>

        <Grid container spacing={2}>
          <Grid item xs={12}>
            <Typography variant="body2" color="text.secondary">
              File Path
            </Typography>
            <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
              {record.audioFilePath}
            </Typography>
          </Grid>

          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              Duration
            </Typography>
            <Typography variant="body1">
              {durationFormatted}
            </Typography>
          </Grid>

          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              File Size
            </Typography>
            <Typography variant="body1">
              {fileSizeMB} MB
            </Typography>
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
};

/**
 * Main EpisodeShow component
 */
export const EpisodeShow: React.FC = () => {
  return (
    <Show title="Episode Details" actions={<EpisodeShowActions />}>
      <SimpleShowLayout>
        <Box sx={{ maxWidth: 900, mx: 'auto', width: '100%' }}>
          {/* Podcast reference */}
          <Card sx={{ mb: 2 }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Podcast
              </Typography>
              <ReferenceField
                source="podcastId"
                reference="podcasts"
                link="show"
              >
                <FunctionField
                  render={(podcast: any) => (
                    <Chip
                      label={podcast.title}
                      color="primary"
                      variant="outlined"
                      clickable
                    />
                  )}
                />
              </ReferenceField>
            </CardContent>
          </Card>

          {/* Status overview */}
          <StatusOverviewCard />

          {/* Episode details */}
          <DetailsCard />

          {/* Audio information */}
          <AudioInfoCard />
        </Box>
      </SimpleShowLayout>
    </Show>
  );
};
```

---

## StatusBadge Component

### File: `frontend/src/admin/resources/episodes/StatusBadge.tsx`

```typescript
/**
 * StatusBadge Component
 *
 * Displays episode status with color-coded badge.
 * Supports all 11 episode states with appropriate colors.
 */

import React from 'react';
import { Chip } from '@mui/material';
import { EpisodeStatus, StatusBadgeProps } from './types';

/**
 * Status color mapping for all 11 states
 */
const statusColors: Record<EpisodeStatus, 'default' | 'primary' | 'secondary' | 'error' | 'warning' | 'info' | 'success'> = {
  pending: 'default',
  generating_content: 'info',
  generating_topics: 'info',
  writing_script: 'info',
  generating_audio: 'primary',
  processing_audio: 'primary',
  concatenating_audio: 'primary',
  completed: 'success',
  failed: 'error',
  cancelled: 'warning',
  archived: 'default',
};

/**
 * Status display labels
 */
const statusLabels: Record<EpisodeStatus, string> = {
  pending: 'Pending',
  generating_content: 'Generating Content',
  generating_topics: 'Generating Topics',
  writing_script: 'Writing Script',
  generating_audio: 'Generating Audio',
  processing_audio: 'Processing Audio',
  concatenating_audio: 'Concatenating Audio',
  completed: 'Completed',
  failed: 'Failed',
  cancelled: 'Cancelled',
  archived: 'Archived',
};

/**
 * StatusBadge component
 */
export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  size = 'small'
}) => {
  return (
    <Chip
      label={statusLabels[status]}
      color={statusColors[status]}
      size={size}
      sx={{
        fontWeight: 500,
        minWidth: size === 'small' ? 120 : 150,
      }}
    />
  );
};
```

---

## StateTransitionDialog Component

### File: `frontend/src/admin/resources/episodes/StateTransitionDialog.tsx`

```typescript
/**
 * StateTransitionDialog Component
 *
 * Modal dialog for manual state transitions with reason input.
 * Validates transitions against state machine rules.
 */

import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Alert,
  Stack,
  Typography,
} from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import { EpisodeStatus, StateTransitionDialogProps } from './types';

/**
 * Valid state transitions mapping
 * (Simplified - backend validates fully)
 */
const getValidNextStates = (currentState: EpisodeStatus): EpisodeStatus[] => {
  const transitions: Record<EpisodeStatus, EpisodeStatus[]> = {
    pending: [
      'generating_content', 'generating_topics', 'writing_script',
      'generating_audio', 'processing_audio', 'concatenating_audio',
      'completed', 'failed', 'cancelled'
    ],
    generating_content: ['generating_topics', 'failed', 'cancelled'],
    generating_topics: ['writing_script', 'failed', 'cancelled'],
    writing_script: ['generating_audio', 'failed', 'cancelled'],
    generating_audio: ['processing_audio', 'failed', 'cancelled'],
    processing_audio: ['concatenating_audio', 'failed', 'cancelled'],
    concatenating_audio: ['completed', 'failed', 'cancelled'],
    completed: ['archived'],
    failed: ['pending'],
    cancelled: [],
    archived: [],
  };

  return transitions[currentState] || [];
};

/**
 * Status labels for display
 */
const statusLabels: Record<EpisodeStatus, string> = {
  pending: 'Pending',
  generating_content: 'Generating Content',
  generating_topics: 'Generating Topics',
  writing_script: 'Writing Script',
  generating_audio: 'Generating Audio',
  processing_audio: 'Processing Audio',
  concatenating_audio: 'Concatenating Audio',
  completed: 'Completed',
  failed: 'Failed',
  cancelled: 'Cancelled',
  archived: 'Archived',
};

/**
 * StateTransitionDialog component
 */
export const StateTransitionDialog: React.FC<StateTransitionDialogProps> = ({
  episode,
  open,
  onClose,
  onSuccess,
}) => {
  const dataProvider = useDataProvider();
  const notify = useNotify();

  const [newState, setNewState] = useState<EpisodeStatus | ''>('');
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const validNextStates = getValidNextStates(episode.status);

  const handleSubmit = async () => {
    if (!newState) {
      setError('Please select a target state');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      await dataProvider.update(`admin/episodes/${episode.id}/state`, {
        id: episode.id,
        data: {
          newState,
          reason: reason || undefined,
        },
        previousData: episode,
      });

      notify(`Episode state changed to ${statusLabels[newState]}`, {
        type: 'success',
      });

      onSuccess();

      // Reset form
      setNewState('');
      setReason('');
    } catch (err: any) {
      setError(err.message || 'Failed to transition state');
      notify('Failed to change episode state', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (!loading) {
      setNewState('');
      setReason('');
      setError(null);
      onClose();
    }
  };

  return (
    <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
      <DialogTitle>Change Episode State</DialogTitle>

      <DialogContent>
        <Stack spacing={3} sx={{ mt: 1 }}>
          <Alert severity="info">
            <Typography variant="body2">
              Current state: <strong>{statusLabels[episode.status]}</strong>
            </Typography>
          </Alert>

          {validNextStates.length === 0 ? (
            <Alert severity="warning">
              No valid state transitions available from current state.
              This may be a terminal state (cancelled or archived).
            </Alert>
          ) : (
            <>
              <FormControl fullWidth>
                <InputLabel id="new-state-label">Target State</InputLabel>
                <Select
                  labelId="new-state-label"
                  value={newState}
                  label="Target State"
                  onChange={(e) => setNewState(e.target.value as EpisodeStatus)}
                  disabled={loading}
                >
                  {validNextStates.map((state) => (
                    <MenuItem key={state} value={state}>
                      {statusLabels[state]}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <TextField
                label="Reason (optional)"
                multiline
                rows={3}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                disabled={loading}
                placeholder="Enter reason for manual state change..."
                helperText="Provide context for this manual transition for audit logging"
              />

              {error && (
                <Alert severity="error">{error}</Alert>
              )}
            </>
          )}
        </Stack>
      </DialogContent>

      <DialogActions>
        <Button onClick={handleClose} disabled={loading}>
          Cancel
        </Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          disabled={loading || !newState || validNextStates.length === 0}
        >
          {loading ? 'Updating...' : 'Change State'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};
```

---

## RetryButton Component

### File: `frontend/src/admin/resources/episodes/RetryButton.tsx`

```typescript
/**
 * RetryButton Component
 *
 * Button to retry failed episodes. Only visible for episodes in 'failed' status.
 * Resets episode to 'pending' and optionally re-enqueues for processing.
 */

import React, { useState } from 'react';
import { Button, CircularProgress } from '@mui/material';
import { Replay as ReplayIcon } from '@mui/icons-material';
import { useDataProvider, useNotify, useRefresh } from 'react-admin';
import { RetryButtonProps } from './types';

/**
 * RetryButton component
 */
export const RetryButton: React.FC<RetryButtonProps> = ({ record }) => {
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const refresh = useRefresh();

  const [loading, setLoading] = useState(false);

  // Only show for failed episodes
  if (!record || record.status !== 'failed') {
    return null;
  }

  const handleRetry = async (event: React.MouseEvent) => {
    event.stopPropagation(); // Prevent row click

    setLoading(true);

    try {
      await dataProvider.create(`admin/episodes/${record.id}/retry`, {
        data: {},
      });

      notify('Episode queued for retry', { type: 'success' });
      refresh();
    } catch (error: any) {
      notify(error.message || 'Failed to retry episode', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      size="small"
      variant="outlined"
      color="primary"
      startIcon={loading ? <CircularProgress size={16} /> : <ReplayIcon />}
      onClick={handleRetry}
      disabled={loading}
    >
      Retry
    </Button>
  );
};
```

---

## Bulk Operations

### File: `frontend/src/admin/resources/episodes/EpisodeBulkActions.tsx`

```typescript
/**
 * EpisodeBulkActions Component
 *
 * Bulk action buttons for episode list.
 * Supports bulk cancel, archive, and delete operations.
 */

import React, { useState } from 'react';
import {
  BulkDeleteButton,
  BulkUpdateButton,
  useListContext,
  useDataProvider,
  useNotify,
  useUnselectAll,
  useRefresh,
} from 'react-admin';
import {
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Alert,
} from '@mui/material';
import {
  Cancel as CancelIcon,
  Archive as ArchiveIcon,
} from '@mui/icons-material';

/**
 * Bulk cancel button with reason dialog
 */
const BulkCancelButton: React.FC = () => {
  const { selectedIds } = useListContext();
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const unselectAll = useUnselectAll('episodes');
  const refresh = useRefresh();

  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);

  const handleConfirm = async () => {
    setLoading(true);

    try {
      await dataProvider.update('admin/episodes/bulk-state', {
        id: 'bulk',
        data: {
          episodeIds: selectedIds,
          newState: 'cancelled',
          reason: reason || undefined,
        },
        previousData: {},
      });

      notify(`${selectedIds.length} episodes cancelled`, { type: 'success' });
      unselectAll();
      refresh();
      setOpen(false);
      setReason('');
    } catch (error: any) {
      notify(error.message || 'Failed to cancel episodes', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Button
        size="small"
        startIcon={<CancelIcon />}
        onClick={() => setOpen(true)}
      >
        Cancel Selected
      </Button>

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Cancel {selectedIds.length} Episodes</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will mark {selectedIds.length} episode(s) as cancelled.
            This action cannot be undone.
          </Alert>

          <TextField
            label="Reason (optional)"
            multiline
            rows={3}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            fullWidth
            placeholder="Enter reason for cancellation..."
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)} disabled={loading}>
            Cancel
          </Button>
          <Button
            onClick={handleConfirm}
            variant="contained"
            color="warning"
            disabled={loading}
          >
            {loading ? 'Cancelling...' : 'Confirm'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

/**
 * Bulk archive button with reason dialog
 */
const BulkArchiveButton: React.FC = () => {
  const { selectedIds } = useListContext();
  const dataProvider = useDataProvider();
  const notify = useNotify();
  const unselectAll = useUnselectAll('episodes');
  const refresh = useRefresh();

  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);

  const handleConfirm = async () => {
    setLoading(true);

    try {
      await dataProvider.update('admin/episodes/bulk-state', {
        id: 'bulk',
        data: {
          episodeIds: selectedIds,
          newState: 'archived',
          reason: reason || undefined,
        },
        previousData: {},
      });

      notify(`${selectedIds.length} episodes archived`, { type: 'success' });
      unselectAll();
      refresh();
      setOpen(false);
      setReason('');
    } catch (error: any) {
      notify(error.message || 'Failed to archive episodes', { type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Button
        size="small"
        startIcon={<ArchiveIcon />}
        onClick={() => setOpen(true)}
      >
        Archive Selected
      </Button>

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Archive {selectedIds.length} Episodes</DialogTitle>
        <DialogContent>
          <Alert severity="info" sx={{ mb: 2 }}>
            This will archive {selectedIds.length} episode(s).
            Archived episodes can be restored by changing their state.
          </Alert>

          <TextField
            label="Reason (optional)"
            multiline
            rows={3}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            fullWidth
            placeholder="Enter reason for archiving..."
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)} disabled={loading}>
            Cancel
          </Button>
          <Button
            onClick={handleConfirm}
            variant="contained"
            disabled={loading}
          >
            {loading ? 'Archiving...' : 'Confirm'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

/**
 * Main bulk actions component
 */
export const EpisodeBulkActions: React.FC = () => {
  return (
    <>
      <BulkCancelButton />
      <BulkArchiveButton />
      <BulkDeleteButton
        mutationMode="pessimistic"
        confirmTitle="Delete episodes?"
        confirmContent="Are you sure you want to permanently delete the selected episodes? This cannot be undone."
      />
    </>
  );
};
```

---

## State Management

### API Integration Pattern

```typescript
// React-Admin dataProvider handles state management
// No additional state management library needed

// Example: Fetching episodes with filters
const EpisodeList = () => {
  // React-Admin handles:
  // - Loading state
  // - Error handling
  // - Pagination
  // - Filtering
  // - Caching

  return (
    <List filters={filters}>
      {/* Components automatically connected to state */}
    </List>
  );
};

// Example: Manual API call with dataProvider
const CustomComponent = () => {
  const dataProvider = useDataProvider();
  const [loading, setLoading] = useState(false);

  const handleAction = async () => {
    setLoading(true);
    try {
      const { data } = await dataProvider.update(
        'admin/episodes/123/state',
        {
          id: 123,
          data: { newState: 'completed', reason: 'Manual completion' }
        }
      );
      // Handle success
    } catch (error) {
      // Handle error
    } finally {
      setLoading(false);
    }
  };

  return <Button onClick={handleAction}>Action</Button>;
};
```

---

## API Integration

### DataProvider Configuration

React-Admin dataProvider maps to backend endpoints:

```typescript
// List episodes: GET /admin/episodes?page=0&perPage=25&sort=["episodeDate","DESC"]&filter={"status":"failed"}
dataProvider.getList('episodes', {
  pagination: { page: 1, perPage: 25 },
  sort: { field: 'episodeDate', order: 'DESC' },
  filter: { status: 'failed', podcastId: 123 }
});

// Get episode: GET /admin/episodes/123
dataProvider.getOne('episodes', { id: 123 });

// Create episode: POST /admin/episodes
dataProvider.create('episodes', {
  data: { podcastId: 123, episodeDate: '2025-11-07', status: 'pending' }
});

// Update episode: PUT /admin/episodes/123
dataProvider.update('episodes', {
  id: 123,
  data: { episodeDate: '2025-11-08' },
  previousData: { ... }
});

// Delete episode: DELETE /admin/episodes/123
dataProvider.delete('episodes', {
  id: 123,
  previousData: { ... }
});

// Custom endpoints:
// State transition: PUT /admin/episodes/123/state
// Retry: POST /admin/episodes/123/retry
// Bulk delete: POST /admin/episodes/bulk-delete
// Bulk state: POST /admin/episodes/bulk-state
```

---

## Testing Strategy

### Test File: `frontend/src/admin/resources/episodes/__tests__/EpisodeList.test.tsx`

```typescript
import { render, screen, waitFor } from '@testing-library/react';
import { AdminContext } from 'react-admin';
import { EpisodeList } from '../EpisodeList';

describe('EpisodeList', () => {
  const mockDataProvider = {
    getList: jest.fn(() => Promise.resolve({
      data: [
        {
          id: 1,
          podcastId: 1,
          episodeDate: '2025-11-07',
          status: 'completed',
          errorMessage: null,
          audioFilePath: '/audio/1.mp3',
          durationSeconds: 900,
          fileSizeBytes: 14500000,
          createdAt: '2025-11-07T08:00:00Z',
          updatedAt: '2025-11-07T09:30:00Z',
        }
      ],
      total: 1
    }))
  };

  test('should render episode list', async () => {
    render(
      <AdminContext dataProvider={mockDataProvider}>
        <EpisodeList />
      </AdminContext>
    );

    await waitFor(() => {
      expect(screen.getByText('Episodes')).toBeInTheDocument();
    });
  });

  test('should display status badges', async () => {
    render(
      <AdminContext dataProvider={mockDataProvider}>
        <EpisodeList />
      </AdminContext>
    );

    await waitFor(() => {
      expect(screen.getByText('Completed')).toBeInTheDocument();
    });
  });

  test('should show retry button for failed episodes', async () => {
    const failedDataProvider = {
      ...mockDataProvider,
      getList: jest.fn(() => Promise.resolve({
        data: [{
          id: 2,
          status: 'failed',
          errorMessage: 'LLM API timeout',
          // ... other fields
        }],
        total: 1
      }))
    };

    render(
      <AdminContext dataProvider={failedDataProvider}>
        <EpisodeList />
      </AdminContext>
    );

    await waitFor(() => {
      expect(screen.getByText('Retry')).toBeInTheDocument();
    });
  });

  test('should apply filters', async () => {
    render(
      <AdminContext dataProvider={mockDataProvider}>
        <EpisodeList />
      </AdminContext>
    );

    // Test filter interaction
    // ... filter tests
  });

  test('should show empty state when no episodes', async () => {
    const emptyDataProvider = {
      ...mockDataProvider,
      getList: jest.fn(() => Promise.resolve({ data: [], total: 0 }))
    };

    render(
      <AdminContext dataProvider={emptyDataProvider}>
        <EpisodeList />
      </AdminContext>
    );

    await waitFor(() => {
      expect(screen.getByText('No episodes yet')).toBeInTheDocument();
    });
  });
});
```

### Test Coverage Summary

**15 Unit Tests Total**:

**EpisodeList (5 tests)**:
1. Should render episode list with data
2. Should display status badges correctly
3. Should show retry button for failed episodes only
4. Should apply filters (podcast, status, date)
5. Should show empty state message

**EpisodeEdit (4 tests)**:
1. Should load episode data
2. Should update episode date
3. Should open state transition dialog
4. Should display error message for failed episodes

**EpisodeCreate (3 tests)**:
1. Should render create form
2. Should create episode with valid data
3. Should validate required fields

**EpisodeShow (3 tests)**:
1. Should display episode details
2. Should show audio information when available
3. Should show retry button for failed episodes

---

## Success Criteria

### Functional Requirements

- ✅ **4 CRUD Components**: List, Edit, Create, Show all working
- ✅ **Status Badges**: All 11 states with correct colors
- ✅ **State Transitions**: Dialog with reason input functional
- ✅ **Retry Functionality**: Works for failed episodes
- ✅ **Bulk Operations**: Cancel, archive, delete working
- ✅ **Filtering**: Podcast, status, date range filters
- ✅ **Form Validation**: Client-side validation working
- ✅ **Error Handling**: Graceful error display

### Testing Requirements

- ✅ **15 Unit Tests**: All passing with 80%+ coverage
- ✅ **Component Tests**: All major components tested
- ✅ **User Interaction Tests**: Click, form submission, filter tests
- ✅ **Error Scenarios**: Error states tested
- ✅ **Edge Cases**: Empty states, loading states tested

### Quality Standards

- ✅ **TypeScript**: Full type safety with interfaces
- ✅ **Accessibility**: ARIA labels, keyboard navigation
- ✅ **Responsive Design**: Works on desktop and tablet
- ✅ **Code Organization**: Clear component structure
- ✅ **Reusability**: Shared components extracted

### Documentation

- ✅ **Component Documentation**: All components documented
- ✅ **Type Definitions**: Complete TypeScript types
- ✅ **Usage Examples**: Code examples provided
- ✅ **Integration Guide**: React-Admin integration documented

---

## Integration with React-Admin

### Resource Registration

**File**: `frontend/src/admin/App.tsx`

```typescript
import { Admin, Resource } from 'react-admin';
import { dataProvider } from './dataProvider';
import { authProvider } from './authProvider';
import {
  EpisodeList,
  EpisodeEdit,
  EpisodeCreate,
  EpisodeShow,
} from './resources/episodes';

const App = () => (
  <Admin dataProvider={dataProvider} authProvider={authProvider}>
    <Resource
      name="episodes"
      list={EpisodeList}
      edit={EpisodeEdit}
      create={EpisodeCreate}
      show={EpisodeShow}
    />
  </Admin>
);

export default App;
```

### Export Index File

**File**: `frontend/src/admin/resources/episodes/index.ts`

```typescript
export { EpisodeList } from './EpisodeList';
export { EpisodeEdit } from './EpisodeEdit';
export { EpisodeCreate } from './EpisodeCreate';
export { EpisodeShow } from './EpisodeShow';
export { StatusBadge } from './StatusBadge';
export { StateTransitionDialog } from './StateTransitionDialog';
export { RetryButton } from './RetryButton';
export { EpisodeBulkActions } from './EpisodeBulkActions';

export type * from './types';
```

---

## Appendix: Complete Code Checklist

### Files to Create

1. **Types**:
   - `frontend/src/admin/resources/episodes/types.ts` (200+ lines)

2. **Components**:
   - `frontend/src/admin/resources/episodes/EpisodeList.tsx` (200+ lines)
   - `frontend/src/admin/resources/episodes/EpisodeEdit.tsx` (250+ lines)
   - `frontend/src/admin/resources/episodes/EpisodeCreate.tsx` (120+ lines)
   - `frontend/src/admin/resources/episodes/EpisodeShow.tsx` (250+ lines)
   - `frontend/src/admin/resources/episodes/StatusBadge.tsx` (80+ lines)
   - `frontend/src/admin/resources/episodes/StateTransitionDialog.tsx` (200+ lines)
   - `frontend/src/admin/resources/episodes/RetryButton.tsx` (80+ lines)
   - `frontend/src/admin/resources/episodes/EpisodeBulkActions.tsx` (200+ lines)
   - `frontend/src/admin/resources/episodes/index.ts` (10+ lines)

3. **Tests**:
   - `frontend/src/admin/resources/episodes/__tests__/EpisodeList.test.tsx`
   - `frontend/src/admin/resources/episodes/__tests__/EpisodeEdit.test.tsx`
   - `frontend/src/admin/resources/episodes/__tests__/EpisodeCreate.test.tsx`
   - `frontend/src/admin/resources/episodes/__tests__/EpisodeShow.test.tsx`
   - `frontend/src/admin/resources/episodes/__tests__/StatusBadge.test.tsx`

### Files to Modify

1. **Main Application**:
   - `frontend/src/admin/App.tsx` (add Resource for episodes)

### Verification Checklist

- [ ] All 4 CRUD components rendering
- [ ] Status badges showing correct colors
- [ ] State transition dialog working
- [ ] Retry button appears for failed episodes
- [ ] Bulk operations functional
- [ ] Filters working (podcast, status, date)
- [ ] All 15 tests passing
- [ ] Coverage >= 80%
- [ ] Form validation working
- [ ] Error handling graceful
- [ ] TypeScript compilation successful
- [ ] No console errors
- [ ] Responsive on desktop and tablet

---

**End of Document**

Total Lines: ~1,900 lines of comprehensive specification including:
- Complete TypeScript type definitions (200+ lines)
- 4 complete CRUD components (EpisodeList, EpisodeEdit, EpisodeCreate, EpisodeShow)
- 4 custom components (StatusBadge, StateTransitionDialog, RetryButton, BulkActions)
- Complete test specifications (15 detailed test cases)
- Complete integration guide
- Complete documentation

**Next Steps for DEV03**:
1. Create types file with all TypeScript interfaces
2. Create StatusBadge component (reusable across views)
3. Create RetryButton component
4. Write all 15 unit tests (RED phase)
5. Implement EpisodeList component (GREEN phase)
6. Implement EpisodeEdit component
7. Implement EpisodeCreate component
8. Implement EpisodeShow component
9. Implement StateTransitionDialog
10. Implement EpisodeBulkActions
11. Verify all tests passing
12. Verify 80%+ coverage
13. Test integration with backend
14. Register resource in App.tsx
15. Mark module as complete
