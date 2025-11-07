# DD-F005 Phase 2 Step 2: Podcasts CRUD - Frontend Implementation

**Document ID**: `DD-F005-Admin-Phase2-Step2-Podcasts-CRUD-Frontend`
**Phase**: 2 - Content Management
**Module**: Podcasts CRUD (DEV02)
**Component**: Frontend (React-Admin 4.x)
**Created**: 2025-11-07
**Status**: SPECIFICATION

---

## Table of Contents
1. [Overview](#overview)
2. [Goals](#goals)
3. [TDD Plan](#tdd-plan)
4. [TypeScript Type Definitions](#typescript-type-definitions)
5. [Component Architecture](#component-architecture)
6. [Main Components](#main-components)
7. [Sub-Components](#sub-components)
8. [Integration](#integration)
9. [Testing Strategy](#testing-strategy)
10. [Success Criteria](#success-criteria)

---

## Overview

This document specifies the complete frontend implementation for Podcasts CRUD admin interface using React-Admin 4.x framework with Material-UI components.

### Scope
- **4 Main CRUD Components**: List, Edit, Create, Show views
- **6 Sub-Components**: Bulk actions, duplicate button, relation selectors, segment mix display
- **Bulk Operations**: Multi-select delete and status updates
- **Duplicate Functionality**: Clone podcasts with all relations
- **Relation Management**: Casters, content areas, RSS sources selection
- **Soft Delete Handling**: Archive instead of hard delete
- **Cover Image Display**: Image preview with fallback to placeholder

### Out of Scope
- Podcast creation wizard (already exists in DD-F004 public interface)
- Episode management UI (belongs to DEV03 Episodes CRUD)
- Audio playback functionality
- RSS feed preview
- Analytics dashboard (belongs to DEV06)

### Dependencies
- React-Admin 4.x
- Material-UI (MUI) 5.x
- React 18.x
- TypeScript 5.x
- date-fns for date formatting

---

## Goals

### Primary Goals
1. **Complete CRUD Interface**: Full create, read, update, delete functionality for podcasts
2. **Efficient Bulk Operations**: Enable admins to manage multiple podcasts simultaneously
3. **Relation Management**: Easy selection and management of related entities
4. **User-Friendly UI**: Intuitive interface following Material Design principles
5. **Type Safety**: Full TypeScript coverage with no `any` types

### Non-Goals
- Advanced filtering beyond status (covered by backend but not prioritized in UI)
- Real-time updates (polling is acceptable)
- Offline support
- Mobile-optimized views (desktop-first)

---

## TDD Plan

### Test Suite Structure (15 Tests Total)

#### PodcastList.tsx (5 tests)
1. **test_list_renders_with_all_columns**
   - Verify table headers: ID, Title, Language, Status, Frequency, Created
   - Verify action buttons: Edit, Duplicate, Delete

2. **test_list_filters_by_status**
   - User selects "Archived" from status filter
   - Verify dataProvider called with `{ filter: { status: 'archived' } }`
   - Verify only archived podcasts displayed

3. **test_list_enables_bulk_selection**
   - Click select all checkbox
   - Verify all rows selected
   - Verify bulk action buttons appear

4. **test_list_duplicate_button_works**
   - Click duplicate button on a podcast
   - Verify API call to `/admin/podcasts/{id}/duplicate`
   - Verify success notification
   - Verify list refreshes

5. **test_list_handles_empty_state**
   - Mock dataProvider returns empty array
   - Verify "No podcasts found" message displayed
   - Verify "Create Podcast" button visible

#### PodcastEdit.tsx (4 tests)
1. **test_edit_loads_podcast_data**
   - Navigate to edit page with podcast ID
   - Verify form fields populated with podcast data
   - Verify relations loaded (casters, content areas)

2. **test_edit_updates_basic_fields**
   - Change title and description
   - Click save
   - Verify dataProvider.update called with correct data
   - Verify success notification

3. **test_edit_updates_relations**
   - Change host caster selection
   - Add/remove guest casters
   - Add content areas
   - Click save
   - Verify relations updated correctly

4. **test_edit_handles_save_errors**
   - Mock dataProvider.update throws error
   - Click save
   - Verify error notification displayed
   - Verify form not cleared

#### PodcastCreate.tsx (3 tests)
1. **test_create_renders_empty_form**
   - Navigate to create page
   - Verify all form fields empty
   - Verify default values set (language: 'en', frequency: 'daily')

2. **test_create_podcast_with_relations**
   - Fill in title, description, language
   - Select host caster, guest casters
   - Select content areas and RSS sources
   - Click save
   - Verify dataProvider.create called with complete data

3. **test_create_validates_required_fields**
   - Click save without filling title
   - Verify validation error displayed
   - Verify form not submitted

#### PodcastShow.tsx (3 tests)
1. **test_show_displays_podcast_details**
   - Navigate to show page
   - Verify all podcast fields displayed
   - Verify metadata visible (created date, updated date)

2. **test_show_displays_cover_image**
   - Podcast has cover image
   - Verify image loads from `/api/v1/podcasts/{id}/cover`
   - Mock image load error
   - Verify fallback to placeholder

3. **test_show_displays_related_entities**
   - Verify casters listed in table
   - Verify content areas listed
   - Verify RSS sources listed with URLs

---

## TypeScript Type Definitions

Create `frontend/src/admin/resources/podcasts/types.ts`:

```typescript
/**
 * Core Podcast interface matching backend API response
 * All fields use camelCase as defined by Pydantic aliases
 */
export interface Podcast {
  id: number;
  userId: number;
  title: string;
  description: string | null;
  language: string;
  status: PodcastStatus;
  coverImage: string | null; // Base64 data URI or URL path
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule: PublicationSchedule | null;
  hostCasterId: number | null;
  guestCasterIds: number[];
  contentAreaIds: number[];
  rssSourceIds: number[];
  createdAt: string; // ISO 8601 datetime
  updatedAt: string; // ISO 8601 datetime
  archivedAt: string | null; // ISO 8601 datetime or null
}

export type PodcastStatus = 'active' | 'archived';

export type EpisodeFrequency =
  | 'daily'
  | 'weekly'
  | 'weekly_custom'
  | 'monthly'
  | 'manual';

export interface SegmentMix {
  totalDurationMinutes: number;
  segments: {
    intro: SegmentConfig;
    news: SegmentConfig;
    intermission: SegmentConfig;
    topics: SegmentConfig;
    outro: SegmentConfig;
  };
}

export interface SegmentConfig {
  included: boolean;
  estimatedMinutes?: number;
  targetMinutes?: number;
}

export interface PublicationSchedule {
  timeOfDay: string; // HH:MM format (24-hour)
  dayOfWeek?: number; // 1-7 (ISO 8601: 1=Monday, 7=Sunday)
  days?: number[]; // For weekly_custom: array of day numbers
  dayOfMonth?: number; // 1-31 for monthly frequency
}

/**
 * Related entity types
 */
export interface Caster {
  id: number;
  name: string;
  voiceId: string;
  personality: string | null;
}

export interface ContentArea {
  id: number;
  name: string;
  keywords: string[];
}

export interface RSSSource {
  id: number;
  name: string;
  feedUrl: string;
  isActive: boolean;
}

/**
 * Form data types for Create/Edit operations
 */
export interface PodcastFormData {
  title: string;
  description?: string;
  language: string;
  coverImageData?: string; // Base64 with data URI prefix
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCasterId?: number;
  guestCasterIds: number[];
  contentAreaIds: number[];
  rssSourceIds: number[];
}

/**
 * Filter types for list view
 */
export interface PodcastListFilters {
  status?: PodcastStatus;
  language?: string;
  episodeFrequency?: EpisodeFrequency;
}
```

---

## Component Architecture

```
frontend/src/admin/resources/podcasts/
├── PodcastList.tsx              # Main list view
├── PodcastEdit.tsx              # Edit form
├── PodcastCreate.tsx            # Create form
├── PodcastShow.tsx              # Detail view
├── components/
│   ├── PodcastBulkActions.tsx        # Bulk delete/archive/activate
│   ├── PodcastDuplicateButton.tsx    # Duplicate action button
│   ├── CasterSelector.tsx            # Single/multi caster selector
│   ├── ContentAreaSelector.tsx       # Multi-select for content areas
│   ├── RSSSourceSelector.tsx         # Multi-select for RSS sources
│   └── SegmentMixDisplay.tsx         # Read-only segment mix viewer
├── types.ts                     # TypeScript interfaces
└── index.ts                     # Re-exports all components
```

---

## Main Components

### 1. PodcastList.tsx

**Purpose**: Display paginated list of podcasts with filters, sorting, and bulk actions.

**File**: `frontend/src/admin/resources/podcasts/PodcastList.tsx`

```typescript
import React from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  ChipField,
  EditButton,
  DeleteButton,
  SelectInput,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BulkDeleteButton,
} from 'react-admin';
import { PodcastDuplicateButton } from './components/PodcastDuplicateButton';
import { PodcastBulkActions } from './components/PodcastBulkActions';

/**
 * Filters for podcast list
 */
const PodcastFilters = [
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={[
      { id: 'active', name: 'Active' },
      { id: 'archived', name: 'Archived' },
    ]}
    alwaysOn
  />,
  <SelectInput
    key="language"
    source="language"
    label="Language"
    choices={[
      { id: 'en', name: 'English' },
      { id: 'es', name: 'Spanish' },
      { id: 'fr', name: 'French' },
      { id: 'de', name: 'German' },
    ]}
  />,
  <SelectInput
    key="episodeFrequency"
    source="episodeFrequency"
    label="Frequency"
    choices={[
      { id: 'daily', name: 'Daily' },
      { id: 'weekly', name: 'Weekly' },
      { id: 'weekly_custom', name: 'Weekly Custom' },
      { id: 'monthly', name: 'Monthly' },
      { id: 'manual', name: 'Manual' },
    ]}
  />,
];

/**
 * Actions toolbar for list view
 */
const PodcastListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton label="Create Podcast" />
    <ExportButton />
  </TopToolbar>
);

/**
 * Main podcast list component
 */
export const PodcastList: React.FC = () => {
  return (
    <List
      filters={PodcastFilters}
      actions={<PodcastListActions />}
      bulkActionButtons={<PodcastBulkActions />}
      sort={{ field: 'created_at', order: 'DESC' }}
      perPage={25}
      title="Podcasts"
    >
      <Datagrid rowClick="show">
        <TextField source="id" label="ID" />
        <TextField source="title" label="Title" />
        <TextField source="language" label="Language" />
        <ChipField
          source="status"
          label="Status"
          sx={(theme) => ({
            '& .MuiChip-root': {
              backgroundColor: (record: any) =>
                record.status === 'active'
                  ? theme.palette.success.main
                  : theme.palette.grey[400],
              color: theme.palette.getContrastText(
                record?.status === 'active'
                  ? theme.palette.success.main
                  : theme.palette.grey[400]
              ),
            },
          })}
        />
        <ChipField
          source="episodeFrequency"
          label="Frequency"
          transform={(value: string) => value.replace('_', ' ').toUpperCase()}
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
        <EditButton />
        <PodcastDuplicateButton />
        <DeleteButton
          mutationMode="pessimistic"
          confirmTitle="Archive Podcast"
          confirmContent="Are you sure you want to archive this podcast? Episodes will remain but no new episodes will be generated."
        />
      </Datagrid>
    </List>
  );
};
```

**Key Features**:
- **Filters**: Status (active/archived), language, frequency
- **Sorting**: Default descending by creation date
- **Pagination**: 25 items per page
- **Bulk Actions**: Multi-select with bulk operations
- **Row Click**: Navigate to detail view
- **Export**: CSV export of filtered results
- **Custom Styling**: Color-coded status chips

---

### 2. PodcastEdit.tsx

**Purpose**: Edit existing podcast with relation management.

**File**: `frontend/src/admin/resources/podcasts/PodcastEdit.tsx`

```typescript
import React from 'react';
import {
  Edit,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  required,
  SaveButton,
  Toolbar,
  useRecordContext,
} from 'react-admin';
import { Box, Typography } from '@mui/material';
import { CasterSelector } from './components/CasterSelector';
import { ContentAreaSelector } from './components/ContentAreaSelector';
import { RSSSourceSelector } from './components/RSSSourceSelector';
import { SegmentMixDisplay } from './components/SegmentMixDisplay';

/**
 * Custom toolbar with save button only
 */
const PodcastEditToolbar = () => (
  <Toolbar>
    <SaveButton />
  </Toolbar>
);

/**
 * Podcast edit form component
 */
export const PodcastEdit: React.FC = () => {
  return (
    <Edit mutationMode="pessimistic" title="Edit Podcast">
      <SimpleForm toolbar={<PodcastEditToolbar />}>
        {/* Basic Information */}
        <Typography variant="h6" gutterBottom>
          Basic Information
        </Typography>
        <TextInput
          source="title"
          validate={required()}
          fullWidth
          helperText="Podcast title (required)"
        />
        <TextInput
          source="description"
          multiline
          rows={4}
          fullWidth
          helperText="Brief description of the podcast"
        />
        <SelectInput
          source="language"
          validate={required()}
          choices={[
            { id: 'en', name: 'English' },
            { id: 'es', name: 'Spanish' },
            { id: 'fr', name: 'French' },
            { id: 'de', name: 'German' },
          ]}
          helperText="Primary language for episodes"
        />
        <SelectInput
          source="status"
          choices={[
            { id: 'active', name: 'Active' },
            { id: 'archived', name: 'Archived' },
          ]}
          helperText="Active podcasts generate episodes; archived do not"
        />

        {/* Episode Configuration */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Episode Configuration
          </Typography>
        </Box>
        <NumberInput
          source="targetDurationMinutes"
          validate={required()}
          min={5}
          max={120}
          helperText="Target episode length in minutes"
        />

        {/* Read-only segment mix display */}
        <SegmentMixDisplay source="segmentMix" />

        <SelectInput
          source="episodeFrequency"
          validate={required()}
          choices={[
            { id: 'daily', name: 'Daily' },
            { id: 'weekly', name: 'Weekly' },
            { id: 'weekly_custom', name: 'Weekly (Custom Days)' },
            { id: 'monthly', name: 'Monthly' },
            { id: 'manual', name: 'Manual' },
          ]}
          helperText="How often new episodes are generated"
        />

        {/* Relations */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Casters & Content
          </Typography>
        </Box>
        <CasterSelector
          source="hostCasterId"
          label="Host Caster"
          helperText="Primary host for the podcast"
        />
        <CasterSelector
          source="guestCasterIds"
          label="Guest Casters"
          multiple
          helperText="Additional casters who can appear in episodes"
        />
        <ContentAreaSelector
          source="contentAreaIds"
          label="Content Areas"
          helperText="Topics this podcast covers"
        />
        <RSSSourceSelector
          source="rssSourceIds"
          label="RSS Sources"
          helperText="News sources for episode content"
        />
      </SimpleForm>
    </Edit>
  );
};
```

**Key Features**:
- **Pessimistic Updates**: Wait for server confirmation before updating UI
- **Validation**: Required fields marked and validated
- **Helper Text**: User guidance on each field
- **Grouped Sections**: Logical organization of form fields
- **Read-only Fields**: Segment mix displayed but not editable (requires wizard)
- **Relation Selectors**: Easy management of casters, content areas, RSS sources

---

### 3. PodcastCreate.tsx

**Purpose**: Create new podcast (simplified admin version).

**File**: `frontend/src/admin/resources/podcasts/PodcastCreate.tsx`

```typescript
import React from 'react';
import {
  Create,
  SimpleForm,
  TextInput,
  SelectInput,
  NumberInput,
  required,
  SaveButton,
  Toolbar,
} from 'react-admin';
import { Box, Typography, Alert } from '@mui/material';
import { CasterSelector } from './components/CasterSelector';
import { ContentAreaSelector } from './components/ContentAreaSelector';
import { RSSSourceSelector } from './components/RSSSourceSelector';

/**
 * Custom toolbar for create form
 */
const PodcastCreateToolbar = () => (
  <Toolbar>
    <SaveButton />
  </Toolbar>
);

/**
 * Podcast create form component (simplified version)
 */
export const PodcastCreate: React.FC = () => {
  return (
    <Create title="Create Podcast">
      <SimpleForm
        toolbar={<PodcastCreateToolbar />}
        defaultValues={{
          language: 'en',
          targetDurationMinutes: 15,
          episodeFrequency: 'daily',
          status: 'active',
        }}
      >
        <Alert severity="info" sx={{ mb: 2 }}>
          This is a simplified admin creation form. For full podcast configuration
          with segment mix and scheduling, use the{' '}
          <strong>Podcast Wizard</strong> in the main application.
        </Alert>

        {/* Basic Information */}
        <Typography variant="h6" gutterBottom>
          Basic Information
        </Typography>
        <TextInput
          source="title"
          validate={required()}
          fullWidth
          helperText="Podcast title (required)"
        />
        <TextInput
          source="description"
          multiline
          rows={4}
          fullWidth
          helperText="Brief description of the podcast"
        />
        <SelectInput
          source="language"
          validate={required()}
          choices={[
            { id: 'en', name: 'English' },
            { id: 'es', name: 'Spanish' },
            { id: 'fr', name: 'French' },
            { id: 'de', name: 'German' },
          ]}
          defaultValue="en"
          helperText="Primary language for episodes"
        />

        {/* Episode Configuration */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Episode Configuration
          </Typography>
        </Box>
        <NumberInput
          source="targetDurationMinutes"
          validate={required()}
          min={5}
          max={120}
          defaultValue={15}
          helperText="Target episode length in minutes"
        />

        <SelectInput
          source="episodeFrequency"
          validate={required()}
          choices={[
            { id: 'daily', name: 'Daily' },
            { id: 'weekly', name: 'Weekly' },
            { id: 'monthly', name: 'Monthly' },
            { id: 'manual', name: 'Manual' },
          ]}
          defaultValue="daily"
          helperText="How often new episodes are generated"
        />

        {/* Relations */}
        <Box sx={{ mt: 3 }}>
          <Typography variant="h6" gutterBottom>
            Casters & Content
          </Typography>
        </Box>
        <CasterSelector
          source="hostCasterId"
          label="Host Caster"
          helperText="Primary host for the podcast"
        />
        <CasterSelector
          source="guestCasterIds"
          label="Guest Casters"
          multiple
          helperText="Additional casters (optional)"
        />
        <ContentAreaSelector
          source="contentAreaIds"
          label="Content Areas"
          helperText="Topics this podcast covers"
        />
        <RSSSourceSelector
          source="rssSourceIds"
          label="RSS Sources"
          helperText="News sources for episode content"
        />
      </SimpleForm>
    </Create>
  );
};
```

**Note**: This is a simplified admin creation interface. Users should be directed to the public-facing podcast wizard (DD-F004) for full featured podcast setup with segment mix configuration, scheduling, and cover images.

---

### 4. PodcastShow.tsx

**Purpose**: Display complete podcast details with all relations.

**File**: `frontend/src/admin/resources/podcasts/PodcastShow.tsx`

```typescript
import React from 'react';
import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  ChipField,
  ReferenceArrayField,
  Datagrid,
  EditButton,
  DeleteButton,
  TopToolbar,
  useRecordContext,
} from 'react-admin';
import { Box, Typography, Card, CardContent, Divider } from '@mui/material';
import { PodcastDuplicateButton } from './components/PodcastDuplicateButton';
import { SegmentMixDisplay } from './components/SegmentMixDisplay';

/**
 * Actions toolbar for show view
 */
const PodcastShowActions = () => (
  <TopToolbar>
    <EditButton />
    <PodcastDuplicateButton />
    <DeleteButton mutationMode="pessimistic" />
  </TopToolbar>
);

/**
 * Cover image component with fallback
 */
const PodcastCoverImage: React.FC = () => {
  const record = useRecordContext();
  const [imageError, setImageError] = React.useState(false);

  if (!record) return null;

  const coverImageUrl = imageError
    ? '/api/v1/podcasts/placeholder-cover'
    : `/api/v1/podcasts/${record.id}/cover`;

  return (
    <Box sx={{ mb: 3 }}>
      <Typography variant="subtitle1" gutterBottom>
        Cover Image
      </Typography>
      <Card sx={{ maxWidth: 300 }}>
        <img
          src={coverImageUrl}
          alt={`${record.title} cover`}
          style={{
            width: '100%',
            height: 'auto',
            display: 'block'
          }}
          onError={() => setImageError(true)}
        />
      </Card>
    </Box>
  );
};

/**
 * Publication schedule display
 */
const PublicationScheduleDisplay: React.FC = () => {
  const record = useRecordContext();

  if (!record?.publicationSchedule) {
    return (
      <Box sx={{ my: 2 }}>
        <Typography variant="body2" color="text.secondary">
          No publication schedule configured
        </Typography>
      </Box>
    );
  }

  const { timeOfDay, dayOfWeek, days, dayOfMonth } = record.publicationSchedule;
  const frequency = record.episodeFrequency;

  let scheduleText = '';
  switch (frequency) {
    case 'daily':
      scheduleText = `Every day at ${timeOfDay}`;
      break;
    case 'weekly':
      const dayNames = ['', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
      scheduleText = `Every ${dayNames[dayOfWeek || 1]} at ${timeOfDay}`;
      break;
    case 'weekly_custom':
      scheduleText = `Weekly on ${days?.map(d => dayNames[d]).join(', ')} at ${timeOfDay}`;
      break;
    case 'monthly':
      scheduleText = `Monthly on day ${dayOfMonth} at ${timeOfDay}`;
      break;
    default:
      scheduleText = 'Manual';
  }

  return (
    <Box sx={{ my: 2 }}>
      <Typography variant="subtitle2">Publication Schedule</Typography>
      <Typography variant="body1">{scheduleText}</Typography>
    </Box>
  );
};

/**
 * Main podcast show component
 */
export const PodcastShow: React.FC = () => {
  return (
    <Show actions={<PodcastShowActions />} title="Podcast Details">
      <SimpleShowLayout>
        {/* Cover Image */}
        <PodcastCoverImage />

        {/* Basic Information */}
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Basic Information
            </Typography>
            <TextField source="id" label="ID" />
            <TextField source="title" label="Title" />
            <TextField source="description" label="Description" />
            <TextField source="language" label="Language" />
            <ChipField source="status" label="Status" />
          </CardContent>
        </Card>

        {/* Episode Configuration */}
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Episode Configuration
            </Typography>
            <TextField source="targetDurationMinutes" label="Target Duration (min)" />
            <ChipField source="episodeFrequency" label="Frequency" />
            <PublicationScheduleDisplay />
            <SegmentMixDisplay source="segmentMix" />
          </CardContent>
        </Card>

        {/* Metadata */}
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Metadata
            </Typography>
            <DateField source="createdAt" label="Created" showTime />
            <DateField source="updatedAt" label="Updated" showTime />
            <DateField source="archivedAt" label="Archived" showTime emptyText="Not archived" />
          </CardContent>
        </Card>

        {/* Relations */}
        <Divider sx={{ my: 3 }} />

        <Typography variant="h5" gutterBottom sx={{ mt: 3 }}>
          Related Entities
        </Typography>

        {/* Casters */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Casters
          </Typography>
          <ReferenceArrayField
            reference="casters"
            source="guestCasterIds"
            label={false}
          >
            <Datagrid bulkActionButtons={false}>
              <TextField source="name" label="Name" />
              <TextField source="voiceId" label="Voice ID" />
              <ChipField source="personality" label="Personality" />
            </Datagrid>
          </ReferenceArrayField>
        </Box>

        {/* Content Areas */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Content Areas
          </Typography>
          <ReferenceArrayField
            reference="content-areas"
            source="contentAreaIds"
            label={false}
          >
            <Datagrid bulkActionButtons={false}>
              <TextField source="name" label="Name" />
              <TextField source="keywords" label="Keywords" />
            </Datagrid>
          </ReferenceArrayField>
        </Box>

        {/* RSS Sources */}
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            RSS Sources
          </Typography>
          <ReferenceArrayField
            reference="rss-sources"
            source="rssSourceIds"
            label={false}
          >
            <Datagrid bulkActionButtons={false}>
              <TextField source="name" label="Name" />
              <TextField source="feedUrl" label="Feed URL" />
              <ChipField source="isActive" label="Status" />
            </Datagrid>
          </ReferenceArrayField>
        </Box>
      </SimpleShowLayout>
    </Show>
  );
};
```

**Key Features**:
- **Cover Image**: Displays with automatic fallback to placeholder
- **Grouped Sections**: Organized with Material-UI Cards
- **Publication Schedule**: Human-readable schedule display
- **Related Entities**: Tables showing casters, content areas, RSS sources
- **Actions**: Edit, Duplicate, Delete buttons in toolbar

---

## Sub-Components

### 1. PodcastBulkActions.tsx

**Purpose**: Bulk operations toolbar for multi-selected podcasts.

**File**: `frontend/src/admin/resources/podcasts/components/PodcastBulkActions.tsx`

```typescript
import React, { Fragment } from 'react';
import {
  BulkDeleteButton,
  BulkUpdateButton,
  useListContext,
  useNotify,
  useRefresh,
  useUnselectAll,
} from 'react-admin';

/**
 * Bulk actions for podcast list
 */
export const PodcastBulkActions: React.FC = () => {
  const { selectedIds } = useListContext();
  const notify = useNotify();
  const refresh = useRefresh();
  const unselectAll = useUnselectAll('podcasts');

  const handleSuccess = (message: string) => {
    notify(message, { type: 'success' });
    refresh();
    unselectAll();
  };

  return (
    <Fragment>
      <BulkUpdateButton
        label="Archive Selected"
        data={{ status: 'archived' }}
        mutationMode="pessimistic"
        confirmTitle="Archive Podcasts"
        confirmContent={`Are you sure you want to archive ${selectedIds.length} podcast(s)?`}
        onSuccess={() => handleSuccess(`${selectedIds.length} podcast(s) archived`)}
      />
      <BulkUpdateButton
        label="Activate Selected"
        data={{ status: 'active' }}
        mutationMode="pessimistic"
        confirmTitle="Activate Podcasts"
        confirmContent={`Are you sure you want to activate ${selectedIds.length} podcast(s)?`}
        onSuccess={() => handleSuccess(`${selectedIds.length} podcast(s) activated`)}
      />
      <BulkDeleteButton
        mutationMode="pessimistic"
        confirmTitle="Delete Podcasts"
        confirmContent={`Are you sure you want to delete ${selectedIds.length} podcast(s)? This action cannot be undone.`}
        onSuccess={() => handleSuccess(`${selectedIds.length} podcast(s) deleted`)}
      />
    </Fragment>
  );
};
```

---

### 2. PodcastDuplicateButton.tsx

**Purpose**: Duplicate button to clone podcasts with all relations.

**File**: `frontend/src/admin/resources/podcasts/components/PodcastDuplicateButton.tsx`

```typescript
import React, { useState } from 'react';
import {
  Button,
  useDataProvider,
  useNotify,
  useRefresh,
  useRecordContext,
} from 'react-admin';
import { ContentCopy } from '@mui/icons-material';

interface PodcastDuplicateButtonProps {
  record?: { id: number; title: string };
}

/**
 * Button to duplicate a podcast with all relations
 */
export const PodcastDuplicateButton: React.FC<PodcastDuplicateButtonProps> = ({ record: propRecord }) => {
  const contextRecord = useRecordContext();
  const record = propRecord || contextRecord;

  const dataProvider = useDataProvider();
  const notify = useNotify();
  const refresh = useRefresh();
  const [loading, setLoading] = useState(false);

  if (!record) return null;

  const handleDuplicate = async () => {
    try {
      setLoading(true);

      // Call duplicate endpoint
      const response = await dataProvider.create(
        `admin/podcasts/${record.id}/duplicate`,
        { data: {} }
      );

      notify(`Podcast "${record.title}" duplicated successfully as "${response.data.title}"`, {
        type: 'success',
      });

      // Refresh list to show new podcast
      refresh();
    } catch (error: any) {
      notify(
        `Failed to duplicate podcast: ${error.message || 'Unknown error'}`,
        { type: 'error' }
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      label="Duplicate"
      onClick={handleDuplicate}
      disabled={loading}
      startIcon={<ContentCopy />}
      sx={{
        color: 'primary.main',
        '&:hover': {
          backgroundColor: 'primary.light',
        }
      }}
    />
  );
};
```

---

### 3. CasterSelector.tsx

**Purpose**: Reusable caster selection component (single or multiple).

**File**: `frontend/src/admin/resources/podcasts/components/CasterSelector.tsx`

```typescript
import React from 'react';
import {
  ReferenceInput,
  SelectInput,
  ReferenceArrayInput,
  SelectArrayInput,
} from 'react-admin';

interface CasterSelectorProps {
  source: string;
  label: string;
  multiple?: boolean;
  helperText?: string;
}

/**
 * Caster selector component supporting single or multi-select
 */
export const CasterSelector: React.FC<CasterSelectorProps> = ({
  source,
  label,
  multiple = false,
  helperText,
}) => {
  if (multiple) {
    return (
      <ReferenceArrayInput
        source={source}
        reference="casters"
        label={label}
      >
        <SelectArrayInput
          optionText="name"
          helperText={helperText}
          fullWidth
        />
      </ReferenceArrayInput>
    );
  }

  return (
    <ReferenceInput
      source={source}
      reference="casters"
      label={label}
    >
      <SelectInput
        optionText="name"
        helperText={helperText}
        fullWidth
      />
    </ReferenceInput>
  );
};
```

---

### 4. ContentAreaSelector.tsx

**Purpose**: Multi-select for content areas.

**File**: `frontend/src/admin/resources/podcasts/components/ContentAreaSelector.tsx`

```typescript
import React from 'react';
import { ReferenceArrayInput, SelectArrayInput } from 'react-admin';

interface ContentAreaSelectorProps {
  source: string;
  label: string;
  helperText?: string;
}

/**
 * Content area multi-selector component
 */
export const ContentAreaSelector: React.FC<ContentAreaSelectorProps> = ({
  source,
  label,
  helperText,
}) => {
  return (
    <ReferenceArrayInput
      source={source}
      reference="content-areas"
      label={label}
    >
      <SelectArrayInput
        optionText="name"
        helperText={helperText}
        fullWidth
      />
    </ReferenceArrayInput>
  );
};
```

---

### 5. RSSSourceSelector.tsx

**Purpose**: Multi-select for RSS sources.

**File**: `frontend/src/admin/resources/podcasts/components/RSSSourceSelector.tsx`

```typescript
import React from 'react';
import { ReferenceArrayInput, SelectArrayInput } from 'react-admin';

interface RSSSourceSelectorProps {
  source: string;
  label: string;
  helperText?: string;
}

/**
 * RSS source multi-selector component
 */
export const RSSSourceSelector: React.FC<RSSSourceSelectorProps> = ({
  source,
  label,
  helperText,
}) => {
  return (
    <ReferenceArrayInput
      source={source}
      reference="rss-sources"
      label={label}
    >
      <SelectArrayInput
        optionText={(record) => `${record.name} (${record.feedUrl})`}
        helperText={helperText}
        fullWidth
      />
    </ReferenceArrayInput>
  );
};
```

---

### 6. SegmentMixDisplay.tsx

**Purpose**: Read-only display of segment mix configuration.

**File**: `frontend/src/admin/resources/podcasts/components/SegmentMixDisplay.tsx`

```typescript
import React from 'react';
import { useRecordContext } from 'react-admin';
import { Box, Typography, Chip, Grid } from '@mui/material';
import { SegmentMix, SegmentConfig } from '../types';

interface SegmentMixDisplayProps {
  source: string;
}

/**
 * Display segment mix configuration (read-only)
 */
export const SegmentMixDisplay: React.FC<SegmentMixDisplayProps> = ({ source }) => {
  const record = useRecordContext();

  if (!record || !record[source]) {
    return (
      <Box sx={{ my: 2 }}>
        <Typography variant="body2" color="text.secondary">
          No segment mix configured
        </Typography>
      </Box>
    );
  }

  const segmentMix: SegmentMix = record[source];

  const getSegmentDuration = (config: SegmentConfig): number => {
    return config.estimatedMinutes || config.targetMinutes || 0;
  };

  const segmentEntries = Object.entries(segmentMix.segments);
  const includedSegments = segmentEntries.filter(([_, config]) => config.included);

  return (
    <Box sx={{ my: 2 }}>
      <Typography variant="subtitle2" gutterBottom>
        Segment Mix
      </Typography>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        Total Duration: {segmentMix.totalDurationMinutes} minutes
      </Typography>

      <Grid container spacing={1} sx={{ mt: 1 }}>
        {includedSegments.map(([segmentName, config]) => {
          const duration = getSegmentDuration(config);
          const percentage = Math.round((duration / segmentMix.totalDurationMinutes) * 100);

          return (
            <Grid item key={segmentName}>
              <Chip
                label={`${segmentName}: ${duration}min (${percentage}%)`}
                size="small"
                color="primary"
                variant="outlined"
                sx={{ textTransform: 'capitalize' }}
              />
            </Grid>
          );
        })}
      </Grid>

      <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
        To modify segment mix, use the Podcast Wizard
      </Typography>
    </Box>
  );
};
```

---

## Integration

### React-Admin App Integration

**File**: `frontend/src/admin/App.tsx`

```typescript
import { Admin, Resource } from 'react-admin';
import { dataProvider } from './dataProvider';
import { authProvider } from './authProvider';

// Import podcast components
import {
  PodcastList,
  PodcastEdit,
  PodcastCreate,
  PodcastShow
} from './resources/podcasts';
import PodcastIcon from '@mui/icons-material/Podcast';

export const AdminApp = () => (
  <Admin dataProvider={dataProvider} authProvider={authProvider}>
    <Resource
      name="podcasts"
      list={PodcastList}
      edit={PodcastEdit}
      create={PodcastCreate}
      show={PodcastShow}
      icon={PodcastIcon}
      options={{ label: 'Podcasts' }}
    />
    {/* ... other resources */}
  </Admin>
);
```

### Index Export

**File**: `frontend/src/admin/resources/podcasts/index.ts`

```typescript
export { PodcastList } from './PodcastList';
export { PodcastEdit } from './PodcastEdit';
export { PodcastCreate } from './PodcastCreate';
export { PodcastShow } from './PodcastShow';

// Export types
export type {
  Podcast,
  PodcastStatus,
  EpisodeFrequency,
  SegmentMix,
  PodcastFormData
} from './types';
```

---

## Testing Strategy

### Test File Structure

```
frontend/tests/unit/admin/podcasts/
├── PodcastList.test.tsx
├── PodcastEdit.test.tsx
├── PodcastCreate.test.tsx
├── PodcastShow.test.tsx
└── components/
    ├── PodcastDuplicateButton.test.tsx
    ├── CasterSelector.test.tsx
    └── SegmentMixDisplay.test.tsx
```

### Example Test: PodcastList.test.tsx

```typescript
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AdminContext } from 'react-admin';
import { PodcastList } from '../PodcastList';

// Mock data provider
const mockDataProvider = {
  getList: jest.fn(() =>
    Promise.resolve({
      data: [
        {
          id: 1,
          title: 'Tech News Daily',
          language: 'en',
          status: 'active',
          episodeFrequency: 'daily',
          createdAt: '2025-11-01T10:00:00Z',
        },
        {
          id: 2,
          title: 'Weekly Digest',
          language: 'en',
          status: 'archived',
          episodeFrequency: 'weekly',
          createdAt: '2025-10-15T14:30:00Z',
        },
      ],
      total: 2,
    })
  ),
  delete: jest.fn(() => Promise.resolve({ data: { id: 1 } })),
  deleteMany: jest.fn(() => Promise.resolve({ data: [1, 2] })),
};

describe('PodcastList', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('should render list with all columns', async () => {
    render(
      <AdminContext dataProvider={mockDataProvider}>
        <PodcastList />
      </AdminContext>
    );

    // Wait for data to load
    await waitFor(() => {
      expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
    });

    // Verify columns
    expect(screen.getByText('ID')).toBeInTheDocument();
    expect(screen.getByText('Title')).toBeInTheDocument();
    expect(screen.getByText('Language')).toBeInTheDocument();
    expect(screen.getByText('Status')).toBeInTheDocument();
    expect(screen.getByText('Frequency')).toBeInTheDocument();
    expect(screen.getByText('Created')).toBeInTheDocument();

    // Verify action buttons
    expect(screen.getAllByRole('button', { name: /edit/i })).toHaveLength(2);
    expect(screen.getAllByRole('button', { name: /duplicate/i })).toHaveLength(2);
    expect(screen.getAllByRole('button', { name: /delete/i })).toHaveLength(2);
  });

  test('should filter by status', async () => {
    const user = userEvent.setup();

    render(
      <AdminContext dataProvider={mockDataProvider}>
        <PodcastList />
      </AdminContext>
    );

    // Find and click status filter
    const statusFilter = await screen.findByLabelText('Status');
    await user.click(statusFilter);

    // Select "Archived"
    const archivedOption = await screen.findByText('Archived');
    await user.click(archivedOption);

    // Verify dataProvider called with filter
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'podcasts',
        expect.objectContaining({
          filter: { status: 'archived' },
        })
      );
    });
  });

  test('should enable bulk selection', async () => {
    const user = userEvent.setup();

    render(
      <AdminContext dataProvider={mockDataProvider}>
        <PodcastList />
      </AdminContext>
    );

    // Wait for data
    await waitFor(() => {
      expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
    });

    // Click select all checkbox
    const selectAllCheckbox = screen.getByRole('checkbox', { name: /select all/i });
    await user.click(selectAllCheckbox);

    // Verify bulk action buttons appear
    expect(screen.getByRole('button', { name: /archive selected/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /activate selected/i })).toBeInTheDocument();
  });

  test('should handle empty state', async () => {
    const emptyDataProvider = {
      ...mockDataProvider,
      getList: jest.fn(() =>
        Promise.resolve({
          data: [],
          total: 0,
        })
      ),
    };

    render(
      <AdminContext dataProvider={emptyDataProvider}>
        <PodcastList />
      </AdminContext>
    );

    // Verify empty state message
    await waitFor(() => {
      expect(screen.getByText(/no podcasts found/i)).toBeInTheDocument();
    });

    // Verify create button visible
    expect(screen.getByRole('button', { name: /create podcast/i })).toBeInTheDocument();
  });

  test('should call duplicate endpoint', async () => {
    const user = userEvent.setup();
    mockDataProvider.create = jest.fn(() =>
      Promise.resolve({
        data: { id: 3, title: 'Tech News Daily (Copy)' },
      })
    );

    render(
      <AdminContext dataProvider={mockDataProvider}>
        <PodcastList />
      </AdminContext>
    );

    // Wait for list to load
    await waitFor(() => {
      expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
    });

    // Click duplicate button
    const duplicateButtons = screen.getAllByRole('button', { name: /duplicate/i });
    await user.click(duplicateButtons[0]);

    // Verify API called
    await waitFor(() => {
      expect(mockDataProvider.create).toHaveBeenCalledWith(
        'admin/podcasts/1/duplicate',
        { data: {} }
      );
    });
  });
});
```

### Running Tests

```bash
# Run all podcast tests
cd frontend
npm test -- tests/unit/admin/podcasts/

# Run with coverage
npm test -- tests/unit/admin/podcasts/ --coverage

# Watch mode during development
npm test -- tests/unit/admin/podcasts/ --watch
```

---

## Success Criteria

### Implementation Completeness
- ✅ All 4 CRUD components implemented (List, Edit, Create, Show)
- ✅ All 6 sub-components implemented
- ✅ No TODO comments in production code
- ✅ No placeholder implementations
- ✅ All business logic complete

### Testing
- ✅ 15 frontend tests passing
- ✅ Test coverage >= 80%
- ✅ Edge cases tested
- ✅ Error scenarios tested
- ✅ User interactions tested

### Code Quality
- ✅ TypeScript types defined for all components
- ✅ No `any` types used
- ✅ Consistent naming conventions
- ✅ No commented-out code
- ✅ No console.log statements

### Functionality
- ✅ CRUD operations work correctly
- ✅ Bulk operations functional
- ✅ Duplicate creates copy with " (Copy)" suffix
- ✅ Filters work properly
- ✅ Relations managed correctly
- ✅ Error handling displays user-friendly messages
- ✅ UI is responsive and follows Material Design

### Integration
- ✅ Integrated with React-Admin app
- ✅ Works with existing dataProvider
- ✅ Follows React-Admin patterns
- ✅ Navigation between views works

---

**End of Specification Document**
