# DD-F006: Admin Interface Module (React-Admin)

**Module**: Frontend Module 6 - Admin Interface & Configuration Management
**Phase**: Phase 2.3 - Admin Interface
**Priority**: P0 - Critical (Must Have for Launch)
**Complexity**: Medium (M)
**Estimated Duration**: 2-3 days
**Approach**: Configuration-based using React-Admin framework
**TDD Level**: Minimal (mostly configuration, React-Admin handles UI)

---

## Table of Contents

1. [Overview](#overview)
2. [Why React-Admin](#why-react-admin)
3. [User Stories](#user-stories)
4. [React-Admin Architecture](#react-admin-architecture)
5. [Resource Configurations](#resource-configurations)
6. [Custom Components](#custom-components)
7. [Data Provider Setup](#data-provider-setup)
8. [Authentication Integration](#authentication-integration)
9. [Permissions & RBAC](#permissions--rbac)
10. [Testing Strategy](#testing-strategy)
11. [Implementation Phases](#implementation-phases)

---

## Overview

### Purpose

The Admin Interface Module provides a comprehensive administrative control panel for PodForger using **React-Admin**, a production-ready framework for building admin applications. This approach significantly reduces development time (2-3 days vs 14-16 days) while providing a polished, feature-rich admin interface out of the box.

### Key Features (Provided by React-Admin)

- **Auto-generated CRUD interfaces** for all resources
- **Built-in data grid** with sorting, filtering, pagination
- **Form generation** with validation
- **Responsive design** (mobile, tablet, desktop)
- **Material-UI components** for consistent design
- **Role-based access control** integration
- **Optimistic rendering** and caching
- **Undo/redo** for destructive actions
- **Export to CSV/Excel**
- **Bulk actions**
- **Search and filters**
- **Audit logging** hooks

### Resources to Manage

1. **RSS Sources** - News feed configurations
2. **Casters** - Podcast hosts and guests
3. **LLM Configurations** - AI model settings
4. **Users** - User management and roles
5. **Podcasts** - Podcast configurations (read-only for admin)
6. **Episodes** - Episode details (read-only for admin)

### Success Criteria

- Admin panel accessible at `/admin` with role check
- All 6 resources have functional CRUD interfaces
- Data provider correctly maps to PodForger API
- Authentication and authorization working
- Custom fields rendered correctly (voice preview, LLM test)
- Minimal custom code (90% configuration)
- 5-8 E2E tests for critical admin flows

---

## Why React-Admin

### Benefits Over Custom Implementation

| Aspect | Custom Admin (DD-F006 v1) | React-Admin (DD-F006 v2) |
|--------|---------------------------|--------------------------|
| **Development Time** | 14-16 days | 2-3 days |
| **Code to Maintain** | ~3000+ LOC | ~500 LOC (config) |
| **UI Components** | Build from scratch | Pre-built, tested |
| **Features** | Limited to what we build | Enterprise-grade out of box |
| **Responsive Design** | Manual implementation | Built-in |
| **Testing** | 28 E2E tests to write | 5-8 E2E tests (critical paths) |
| **Updates/Bugs** | Our responsibility | Community-maintained |
| **Accessibility** | Manual WCAG compliance | Built-in accessibility |

### Trade-offs

**Pros**:
- ✅ Rapid development (90% faster)
- ✅ Production-ready features
- ✅ Material-UI design system
- ✅ Active community and ecosystem
- ✅ Well-documented
- ✅ Built-in optimizations

**Cons**:
- ❌ Less control over UI customization
- ❌ Dependency on React-Admin library
- ❌ Material-UI design (can't use shadcn/ui for admin)
- ❌ Learning curve for React-Admin patterns

**Decision**: Pros heavily outweigh cons for an admin interface. User-facing frontend can still use Next.js + shadcn/ui.

---

## User Stories

### US-F006-1: Admin Access Control

**As an** administrator
**I want** to access the admin panel at `/admin`
**So that** I can manage system configurations

**Acceptance Criteria**:
- Admin panel accessible at `/admin` route
- Non-admin users redirected to `/dashboard` with error message
- Admin user sees dashboard with resource cards
- Sidebar navigation shows all resources
- Logout functionality works

---

### US-F006-2: RSS Source Management

**As an** administrator
**I want** to manage RSS feed sources through the admin panel
**So that** users can select from curated news sources

**Acceptance Criteria**:
- View all RSS sources in a data grid (sortable, filterable, paginated)
- Create new RSS source with form validation
- Edit existing RSS source
- Delete RSS source with confirmation
- Test feed URL before saving (custom action button)
- View fetch history for each source (custom tab/view)
- Bulk enable/disable sources
- Export sources to CSV

---

### US-F006-3: Caster Management

**As an** administrator
**I want** to manage caster profiles through the admin panel
**So that** users can assign hosts and guests to podcasts

**Acceptance Criteria**:
- View all casters in a data grid
- Create new caster with form validation
- Edit existing caster
- Delete caster with confirmation (shows warning if assigned to podcasts)
- Upload profile picture (image upload field)
- Preview voice sample (custom button with audio playback)
- View caster usage statistics (custom tab/view)
- Filter by gender, host/guest eligibility

---

### US-F006-4: LLM Configuration Management

**As an** administrator
**I want** to configure LLM providers and models
**So that** the system uses appropriate AI models for different tasks

**Acceptance Criteria**:
- View all LLM configurations in a data grid
- Create new LLM config with form validation
- Edit existing config
- Delete config with confirmation
- Test LLM configuration (custom action button)
- API keys masked in list/edit views
- View usage statistics (custom tab/view)
- Filter by provider, usage context, status

---

### US-F006-5: User Management

**As an** administrator
**I want** to manage user accounts and roles
**So that** I can control access and permissions

**Acceptance Criteria**:
- View all users in a data grid
- Create new user (admin-initiated registration)
- Edit user (change role, name, status)
- Delete user with confirmation (shows warning if user has podcasts)
- Reset user password (sends reset email)
- View user activity log (custom tab/view)
- Bulk activate/deactivate users
- Filter by role, status, registration date

---

## React-Admin Architecture

### Project Structure

```
frontend/
├── src/
│   ├── admin/                    # React-Admin application
│   │   ├── App.tsx               # React-Admin <Admin> component setup
│   │   ├── authProvider.ts       # Authentication provider
│   │   ├── dataProvider.ts       # Data provider (API integration)
│   │   ├── i18nProvider.ts       # Internationalization (optional)
│   │   ├── theme.ts              # Material-UI theme customization
│   │   ├── layout/
│   │   │   ├── AdminLayout.tsx   # Custom layout (optional)
│   │   │   ├── AdminAppBar.tsx   # Custom app bar (optional)
│   │   │   └── AdminMenu.tsx     # Custom menu (optional)
│   │   ├── resources/            # Resource configurations
│   │   │   ├── rssSources/
│   │   │   │   ├── RSSSourceList.tsx
│   │   │   │   ├── RSSSourceCreate.tsx
│   │   │   │   ├── RSSSourceEdit.tsx
│   │   │   │   ├── RSSSourceShow.tsx
│   │   │   │   └── index.ts
│   │   │   ├── casters/
│   │   │   │   ├── CasterList.tsx
│   │   │   │   ├── CasterCreate.tsx
│   │   │   │   ├── CasterEdit.tsx
│   │   │   │   ├── CasterShow.tsx
│   │   │   │   ├── VoicePreviewField.tsx  # Custom field
│   │   │   │   └── index.ts
│   │   │   ├── llmConfigs/
│   │   │   │   ├── LLMConfigList.tsx
│   │   │   │   ├── LLMConfigCreate.tsx
│   │   │   │   ├── LLMConfigEdit.tsx
│   │   │   │   ├── LLMConfigShow.tsx
│   │   │   │   ├── LLMTestButton.tsx      # Custom action
│   │   │   │   └── index.ts
│   │   │   ├── users/
│   │   │   │   ├── UserList.tsx
│   │   │   │   ├── UserCreate.tsx
│   │   │   │   ├── UserEdit.tsx
│   │   │   │   ├── UserShow.tsx
│   │   │   │   └── index.ts
│   │   │   ├── podcasts/          # Read-only for admin
│   │   │   │   ├── PodcastList.tsx
│   │   │   │   ├── PodcastShow.tsx
│   │   │   │   └── index.ts
│   │   │   └── episodes/          # Read-only for admin
│   │   │       ├── EpisodeList.tsx
│   │   │       ├── EpisodeShow.tsx
│   │   │       └── index.ts
│   │   └── dashboard/
│   │       └── Dashboard.tsx     # Custom dashboard (optional)
│   └── app/
│       └── admin/
│           └── [[...params]]/
│               └── page.tsx      # Catch-all route for React-Admin
```

### Core Setup

**`src/admin/App.tsx`** (Main React-Admin Application):

```typescript
import { Admin, Resource } from 'react-admin';
import { dataProvider } from './dataProvider';
import { authProvider } from './authProvider';
import { theme } from './theme';

// Resource components
import { RSSSourceList, RSSSourceCreate, RSSSourceEdit, RSSSourceShow } from './resources/rssSources';
import { CasterList, CasterCreate, CasterEdit, CasterShow } from './resources/casters';
import { LLMConfigList, LLMConfigCreate, LLMConfigEdit, LLMConfigShow } from './resources/llmConfigs';
import { UserList, UserCreate, UserEdit, UserShow } from './resources/users';
import { PodcastList, PodcastShow } from './resources/podcasts';
import { EpisodeList, EpisodeShow } from './resources/episodes';

// Icons
import RssIcon from '@mui/icons-material/Rss';
import PeopleIcon from '@mui/icons-material/People';
import SettingsIcon from '@mui/icons-material/Settings';
import PersonIcon from '@mui/icons-material/Person';
import PodcastIcon from '@mui/icons-material/Podcast';
import EpisodeIcon from '@mui/icons-material/GraphicEq';

export const AdminApp = () => (
  <Admin
    dataProvider={dataProvider}
    authProvider={authProvider}
    theme={theme}
    requireAuth
  >
    <Resource
      name="rss-sources"
      list={RSSSourceList}
      create={RSSSourceCreate}
      edit={RSSSourceEdit}
      show={RSSSourceShow}
      icon={RssIcon}
      options={{ label: 'RSS Sources' }}
    />
    <Resource
      name="casters"
      list={CasterList}
      create={CasterCreate}
      edit={CasterEdit}
      show={CasterShow}
      icon={PeopleIcon}
      options={{ label: 'Casters' }}
    />
    <Resource
      name="llm-configs"
      list={LLMConfigList}
      create={LLMConfigCreate}
      edit={LLMConfigEdit}
      show={LLMConfigShow}
      icon={SettingsIcon}
      options={{ label: 'LLM Configurations' }}
    />
    <Resource
      name="users"
      list={UserList}
      create={UserCreate}
      edit={UserEdit}
      show={UserShow}
      icon={PersonIcon}
      options={{ label: 'Users' }}
    />
    <Resource
      name="podcasts"
      list={PodcastList}
      show={PodcastShow}
      icon={PodcastIcon}
      options={{ label: 'Podcasts' }}
    />
    <Resource
      name="episodes"
      list={EpisodeList}
      show={EpisodeShow}
      icon={EpisodeIcon}
      options={{ label: 'Episodes' }}
    />
  </Admin>
);
```

**Next.js Integration** (`app/admin/[[...params]]/page.tsx`):

```typescript
'use client';

import { AdminApp } from '@/admin/App';

export default function AdminPage() {
  return <AdminApp />;
}
```

---

## Resource Configurations

### RSS Source Resource

**`src/admin/resources/rssSources/RSSSourceList.tsx`**:

```typescript
import { List, Datagrid, TextField, BooleanField, DateField, EditButton, DeleteButton, SearchInput, SelectInput } from 'react-admin';

const rssSourceFilters = [
  <SearchInput source="q" alwaysOn />,
  <SelectInput source="category" choices={[
    { id: 'Technology', name: 'Technology' },
    { id: 'Business', name: 'Business' },
    { id: 'Science', name: 'Science' },
    // ... other categories
  ]} />,
  <SelectInput source="enabled" choices={[
    { id: 'true', name: 'Enabled' },
    { id: 'false', name: 'Disabled' },
  ]} />,
];

export const RSSSourceList = () => (
  <List filters={rssSourceFilters} sort={{ field: 'created_at', order: 'DESC' }}>
    <Datagrid rowClick="edit">
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" />
      <TextField source="category" />
      <BooleanField source="enabled" />
      <TextField source="fetch_frequency" label="Frequency" />
      <DateField source="last_fetch_at" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**`src/admin/resources/rssSources/RSSSourceCreate.tsx`**:

```typescript
import { Create, SimpleForm, TextInput, SelectInput, BooleanInput, required, maxLength, url } from 'react-admin';

export const RSSSourceCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(200)]} fullWidth />
      <TextInput source="feed_url" validate={[required(), url()]} fullWidth />
      <SelectInput source="category" choices={[
        { id: 'Technology', name: 'Technology' },
        { id: 'Business', name: 'Business' },
        // ... other categories
      ]} />
      <TextInput source="description" multiline rows={3} fullWidth />
      <SelectInput source="fetch_frequency" choices={[
        { id: 'hourly', name: 'Hourly' },
        { id: 'every_6_hours', name: 'Every 6 Hours' },
        { id: 'daily', name: 'Daily' },
      ]} defaultValue="daily" validate={required()} />
      <BooleanInput source="enabled" defaultValue={true} />
    </SimpleForm>
  </Create>
);
```

**`src/admin/resources/rssSources/RSSSourceEdit.tsx`**:

```typescript
import { Edit, SimpleForm, TextInput, SelectInput, BooleanInput, required, maxLength, url, TabbedForm, FormTab, Datagrid, DateField, TextField } from 'react-admin';

export const RSSSourceEdit = () => (
  <Edit>
    <TabbedForm>
      <FormTab label="Details">
        <TextInput source="name" validate={[required(), maxLength(200)]} fullWidth />
        <TextInput source="feed_url" validate={[required(), url()]} fullWidth />
        <SelectInput source="category" choices={[
          { id: 'Technology', name: 'Technology' },
          { id: 'Business', name: 'Business' },
          // ... other categories
        ]} />
        <TextInput source="description" multiline rows={3} fullWidth />
        <SelectInput source="fetch_frequency" choices={[
          { id: 'hourly', name: 'Hourly' },
          { id: 'every_6_hours', name: 'Every 6 Hours' },
          { id: 'daily', name: 'Daily' },
        ]} validate={required()} />
        <BooleanInput source="enabled" />
      </FormTab>

      <FormTab label="Fetch History">
        {/* Custom component to display fetch history */}
        <RSSFetchHistoryList />
      </FormTab>
    </TabbedForm>
  </Edit>
);

const RSSFetchHistoryList = () => (
  <Datagrid bulkActionButtons={false}>
    <DateField source="started_at" showTime />
    <TextField source="status" />
    <TextField source="new_articles_count" label="New" />
    <TextField source="duplicate_articles_count" label="Duplicates" />
    <TextField source="error_articles_count" label="Errors" />
    <TextField source="error_message" />
  </Datagrid>
);
```

---

### Caster Resource

**`src/admin/resources/casters/CasterList.tsx`**:

```typescript
import { List, Datagrid, TextField, ImageField, ChipField, EditButton, DeleteButton, SearchInput, SelectInput } from 'react-admin';
import { VoicePreviewField } from './VoicePreviewField';

const casterFilters = [
  <SearchInput source="q" alwaysOn />,
  <SelectInput source="gender" choices={[
    { id: 'male', name: 'Male' },
    { id: 'female', name: 'Female' },
    { id: 'non-binary', name: 'Non-Binary' },
    { id: 'other', name: 'Other' },
  ]} />,
];

export const CasterList = () => (
  <List filters={casterFilters} sort={{ field: 'name', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <ImageField source="profile_picture_url" label="Photo" />
      <TextField source="name" />
      <TextField source="voice_id" />
      <ChipField source="gender" />
      <VoicePreviewField source="voice_id" label="Preview" />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**`src/admin/resources/casters/VoicePreviewField.tsx`** (Custom Field):

```typescript
import { Button } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import { useState } from 'react';
import { useRecordContext } from 'react-admin';

export const VoicePreviewField = ({ source }: { source: string }) => {
  const record = useRecordContext();
  const [playing, setPlaying] = useState(false);

  const handlePreview = async () => {
    setPlaying(true);
    // Call backend API to generate and play sample
    const response = await fetch('/api/v1/admin/casters/preview-voice', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        voice_id: record[source],
        text: `Hello, I'm ${record.name}, and this is what I sound like.`
      }),
    });

    const audioBlob = await response.blob();
    const audioUrl = URL.createObjectURL(audioBlob);
    const audio = new Audio(audioUrl);

    audio.onended = () => setPlaying(false);
    audio.play();
  };

  return (
    <Button
      startIcon={<PlayArrowIcon />}
      onClick={handlePreview}
      disabled={playing}
      size="small"
    >
      {playing ? 'Playing...' : 'Preview'}
    </Button>
  );
};
```

**`src/admin/resources/casters/CasterCreate.tsx`**:

```typescript
import { Create, SimpleForm, TextInput, SelectInput, BooleanInput, ImageInput, ImageField, ArrayInput, SimpleFormIterator, required, maxLength } from 'react-admin';

export const CasterCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(100)]} fullWidth />
      <SelectInput source="voice_id" choices={[
        // Populated from backend API: /api/v1/admin/casters/available-voices
      ]} validate={required()} />
      <SelectInput source="gender" choices={[
        { id: 'male', name: 'Male' },
        { id: 'female', name: 'Female' },
        { id: 'non-binary', name: 'Non-Binary' },
        { id: 'other', name: 'Other' },
      ]} validate={required()} />
      <TextInput source="personality_traits" multiline rows={5} validate={[required(), maxLength(1000)]} fullWidth />
      <ArrayInput source="expertise_areas">
        <SimpleFormIterator>
          <TextInput />
        </SimpleFormIterator>
      </ArrayInput>
      <BooleanInput source="eligible_for_host" defaultValue={true} />
      <BooleanInput source="eligible_for_guest" defaultValue={true} />
      <ImageInput source="profile_picture" accept="image/*" maxSize={2000000}>
        <ImageField source="src" title="title" />
      </ImageInput>
    </SimpleForm>
  </Create>
);
```

---

### LLM Configuration Resource

**`src/admin/resources/llmConfigs/LLMConfigList.tsx`**:

```typescript
import { List, Datagrid, TextField, NumberField, BooleanField, ChipField, EditButton, DeleteButton, SelectInput } from 'react-admin';
import { LLMTestButton } from './LLMTestButton';

const llmConfigFilters = [
  <SelectInput source="provider" choices={[
    { id: 'openai', name: 'OpenAI' },
    { id: 'anthropic', name: 'Anthropic' },
    { id: 'ollama', name: 'Ollama' },
  ]} />,
  <SelectInput source="enabled" choices={[
    { id: 'true', name: 'Enabled' },
    { id: 'false', name: 'Disabled' },
  ]} />,
];

export const LLMConfigList = () => (
  <List filters={llmConfigFilters} sort={{ field: 'priority', order: 'DESC' }}>
    <Datagrid rowClick="edit">
      <ChipField source="provider" />
      <TextField source="model_name" />
      <NumberField source="temperature" />
      <NumberField source="max_tokens" />
      <NumberField source="priority" />
      <BooleanField source="enabled" />
      <LLMTestButton />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**`src/admin/resources/llmConfigs/LLMTestButton.tsx`** (Custom Action):

```typescript
import { Button } from '@mui/material';
import { useRecordContext, useNotify } from 'react-admin';
import { useState } from 'react';

export const LLMTestButton = () => {
  const record = useRecordContext();
  const notify = useNotify();
  const [testing, setTesting] = useState(false);

  const handleTest = async () => {
    setTesting(true);
    try {
      const response = await fetch(`/api/v1/admin/llm-configs/${record.id}/test`, {
        method: 'POST',
      });
      const result = await response.json();

      if (result.success) {
        notify(`Test successful! Response: ${result.response}`, { type: 'success' });
      } else {
        notify(`Test failed: ${result.error}`, { type: 'error' });
      }
    } catch (error) {
      notify('Test failed: Network error', { type: 'error' });
    } finally {
      setTesting(false);
    }
  };

  return (
    <Button onClick={handleTest} disabled={testing} size="small">
      {testing ? 'Testing...' : 'Test'}
    </Button>
  );
};
```

**`src/admin/resources/llmConfigs/LLMConfigCreate.tsx`**:

```typescript
import { Create, SimpleForm, TextInput, SelectInput, NumberInput, BooleanInput, ArrayInput, SimpleFormIterator, PasswordInput, required, minValue, maxValue } from 'react-admin';

export const LLMConfigCreate = () => (
  <Create>
    <SimpleForm>
      <SelectInput source="provider" choices={[
        { id: 'openai', name: 'OpenAI' },
        { id: 'anthropic', name: 'Anthropic' },
        { id: 'ollama', name: 'Ollama' },
      ]} validate={required()} />
      <TextInput source="model_name" validate={required()} fullWidth />
      <TextInput source="api_endpoint_url" validate={required()} fullWidth />
      <PasswordInput source="api_key" fullWidth />
      <ArrayInput source="usage_contexts" validate={required()}>
        <SimpleFormIterator>
          <SelectInput choices={[
            { id: 'topic_generation', name: 'Topic Generation' },
            { id: 'classification', name: 'Classification' },
            { id: 'script_generation', name: 'Script Generation' },
            { id: 'topic_research', name: 'Topic Research' },
          ]} />
        </SimpleFormIterator>
      </ArrayInput>
      <NumberInput source="temperature" validate={[minValue(0.0), maxValue(2.0)]} defaultValue={0.7} />
      <NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} defaultValue={4096} />
      <NumberInput source="cost_per_1k_input_tokens" />
      <NumberInput source="cost_per_1k_output_tokens" />
      <NumberInput source="priority" validate={[minValue(1), maxValue(10)]} defaultValue={5} />
      <BooleanInput source="enabled" defaultValue={true} />
    </SimpleForm>
  </Create>
);
```

---

### User Resource

**`src/admin/resources/users/UserList.tsx`**:

```typescript
import { List, Datagrid, TextField, EmailField, ChipField, DateField, NumberField, EditButton, DeleteButton, BulkDeleteButton, BulkUpdateButton, SearchInput, SelectInput } from 'react-admin';

const userFilters = [
  <SearchInput source="q" alwaysOn />,
  <SelectInput source="role" choices={[
    { id: 'user', name: 'User' },
    { id: 'admin', name: 'Admin' },
  ]} />,
  <SelectInput source="status" choices={[
    { id: 'active', name: 'Active' },
    { id: 'inactive', name: 'Inactive' },
    { id: 'email_unverified', name: 'Email Unverified' },
  ]} />,
];

const UserBulkActionButtons = () => (
  <>
    <BulkUpdateButton data={{ status: 'active' }} label="Activate" />
    <BulkUpdateButton data={{ status: 'inactive' }} label="Deactivate" />
    <BulkDeleteButton />
  </>
);

export const UserList = () => (
  <List filters={userFilters} sort={{ field: 'created_at', order: 'DESC' }}>
    <Datagrid rowClick="edit" bulkActionButtons={<UserBulkActionButtons />}>
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcast_count" label="Podcasts" />
      <DateField source="created_at" />
      <DateField source="last_login_at" showTime />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**`src/admin/resources/users/UserCreate.tsx`**:

```typescript
import { Create, SimpleForm, TextInput, PasswordInput, SelectInput, BooleanInput, email, required, minLength } from 'react-admin';

export const UserCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="email" validate={[required(), email()]} fullWidth />
      <TextInput source="name" fullWidth />
      <PasswordInput source="password" validate={[required(), minLength(8)]} fullWidth />
      <SelectInput source="role" choices={[
        { id: 'user', name: 'User' },
        { id: 'admin', name: 'Admin' },
      ]} defaultValue="user" validate={required()} />
      <SelectInput source="status" choices={[
        { id: 'active', name: 'Active' },
        { id: 'inactive', name: 'Inactive' },
      ]} defaultValue="active" validate={required()} />
      <BooleanInput source="send_welcome_email" defaultValue={true} />
    </SimpleForm>
  </Create>
);
```

---

## Data Provider Setup

React-Admin requires a **data provider** that maps React-Admin's method calls to your backend API.

**`src/admin/dataProvider.ts`**:

```typescript
import { DataProvider, fetchUtils } from 'react-admin';
import { stringify } from 'query-string';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
const httpClient = fetchUtils.fetchJson;

export const dataProvider: DataProvider = {
  // GET /api/v1/admin/rss-sources?page=1&limit=20
  getList: (resource, params) => {
    const { page, perPage } = params.pagination;
    const { field, order } = params.sort;
    const query = {
      page: page,
      limit: perPage,
      sort_field: field,
      sort_order: order,
      ...params.filter,
    };
    const url = `${apiUrl}/admin/${resource}?${stringify(query)}`;

    return httpClient(url).then(({ json }) => ({
      data: json.items || json,
      total: json.total || json.length,
    }));
  },

  // GET /api/v1/admin/rss-sources/123
  getOne: (resource, params) =>
    httpClient(`${apiUrl}/admin/${resource}/${params.id}`).then(({ json }) => ({
      data: json,
    })),

  // GET /api/v1/admin/rss-sources?id=1&id=2&id=3
  getMany: (resource, params) => {
    const query = {
      ids: params.ids,
    };
    const url = `${apiUrl}/admin/${resource}?${stringify(query)}`;
    return httpClient(url).then(({ json }) => ({ data: json }));
  },

  // GET /api/v1/admin/rss-sources?category=Technology
  getManyReference: (resource, params) => {
    const { page, perPage } = params.pagination;
    const { field, order } = params.sort;
    const query = {
      page: page,
      limit: perPage,
      sort_field: field,
      sort_order: order,
      [params.target]: params.id,
      ...params.filter,
    };
    const url = `${apiUrl}/admin/${resource}?${stringify(query)}`;

    return httpClient(url).then(({ json }) => ({
      data: json.items || json,
      total: json.total || json.length,
    }));
  },

  // POST /api/v1/admin/rss-sources
  create: (resource, params) =>
    httpClient(`${apiUrl}/admin/${resource}`, {
      method: 'POST',
      body: JSON.stringify(params.data),
    }).then(({ json }) => ({
      data: { ...params.data, id: json.id },
    })),

  // PUT /api/v1/admin/rss-sources/123
  update: (resource, params) =>
    httpClient(`${apiUrl}/admin/${resource}/${params.id}`, {
      method: 'PUT',
      body: JSON.stringify(params.data),
    }).then(({ json }) => ({ data: json })),

  // PUT /api/v1/admin/rss-sources?id=1&id=2
  updateMany: (resource, params) => {
    const query = {
      ids: params.ids,
    };
    return httpClient(`${apiUrl}/admin/${resource}?${stringify(query)}`, {
      method: 'PUT',
      body: JSON.stringify(params.data),
    }).then(({ json }) => ({ data: json }));
  },

  // DELETE /api/v1/admin/rss-sources/123
  delete: (resource, params) =>
    httpClient(`${apiUrl}/admin/${resource}/${params.id}`, {
      method: 'DELETE',
    }).then(({ json }) => ({ data: json })),

  // DELETE /api/v1/admin/rss-sources?id=1&id=2
  deleteMany: (resource, params) => {
    const query = {
      ids: params.ids,
    };
    return httpClient(`${apiUrl}/admin/${resource}?${stringify(query)}`, {
      method: 'DELETE',
    }).then(({ json }) => ({ data: json }));
  },
};
```

---

## Authentication Integration

React-Admin requires an **auth provider** to handle authentication.

**`src/admin/authProvider.ts`**:

```typescript
import { AuthProvider } from 'react-admin';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export const authProvider: AuthProvider = {
  // Called when user attempts to log in
  login: async ({ username, password }) => {
    const request = new Request(`${apiUrl}/auth/login`, {
      method: 'POST',
      body: JSON.stringify({ email: username, password }),
      headers: new Headers({ 'Content-Type': 'application/json' }),
    });
    const response = await fetch(request);
    if (response.status < 200 || response.status >= 300) {
      throw new Error(response.statusText);
    }
    const auth = await response.json();

    // Store JWT token and user info
    localStorage.setItem('token', auth.access_token);
    localStorage.setItem('user', JSON.stringify(auth.user));

    // Check if user is admin
    if (auth.user.role !== 'admin') {
      throw new Error('Access denied. Admin privileges required.');
    }
  },

  // Called when user clicks logout
  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    return Promise.resolve();
  },

  // Called when API returns 401 or 403
  checkError: ({ status }: { status: number }) => {
    if (status === 401 || status === 403) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      return Promise.reject();
    }
    return Promise.resolve();
  },

  // Called when user navigates to protected page
  checkAuth: () => {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');

    if (!token || !user) {
      return Promise.reject();
    }

    const userData = JSON.parse(user);
    if (userData.role !== 'admin') {
      return Promise.reject({ message: 'Access denied. Admin privileges required.' });
    }

    return Promise.resolve();
  },

  // Called to get user identity
  getIdentity: () => {
    const user = localStorage.getItem('user');
    if (user) {
      const userData = JSON.parse(user);
      return Promise.resolve({
        id: userData.id,
        fullName: userData.name || userData.email,
        avatar: userData.profile_picture_url,
      });
    }
    return Promise.reject();
  },

  // Called to get user permissions
  getPermissions: () => {
    const user = localStorage.getItem('user');
    if (user) {
      const userData = JSON.parse(user);
      return Promise.resolve(userData.role);
    }
    return Promise.reject();
  },
};
```

---

## Permissions & RBAC

React-Admin supports permission-based rendering. Since our admin panel is already restricted to admin users, we can optionally add fine-grained permissions.

**Example: Hide delete button for certain resources**:

```typescript
import { DeleteButton, usePermissions } from 'react-admin';

export const ConditionalDeleteButton = () => {
  const { permissions } = usePermissions();

  // Only super_admin can delete users
  if (permissions === 'super_admin') {
    return <DeleteButton />;
  }

  return null;
};
```

For our use case, we'll keep it simple: **all admin users have full access**.

---

## Testing Strategy

### Minimal TDD Approach

Since React-Admin handles most UI functionality, we only need to test:
1. Custom components (VoicePreviewField, LLMTestButton)
2. Critical admin flows (create, edit, delete)
3. Authentication and authorization
4. Data provider mapping

### E2E Tests with Playwright

**Total Tests**: 8 E2E tests

**File**: `tests/e2e/admin-panel.spec.ts`

1. **Admin authentication and access control**
   - Non-admin user cannot access `/admin`
   - Admin user can access `/admin`
   - Logout works correctly

2. **RSS Source CRUD**
   - Admin can create RSS source
   - Admin can edit RSS source
   - Admin can delete RSS source

3. **Caster voice preview**
   - Voice preview button plays audio sample

4. **LLM configuration test**
   - LLM test button calls backend and displays result

5. **User management**
   - Admin can create user
   - Admin can change user role
   - Bulk activate users works

6. **Data grid functionality**
   - Sorting works correctly
   - Filtering works correctly
   - Pagination works correctly

7. **Form validation**
   - Required field validation prevents submission
   - URL validation works for RSS feed URL

8. **Delete confirmations**
   - Delete modal shows confirmation
   - Cancel prevents deletion
   - Confirm deletes resource

---

## Implementation Phases

### Phase 1: Setup & Infrastructure (Day 1)

**Tasks**:
- Install React-Admin and dependencies
- Setup React-Admin app structure
- Configure data provider
- Configure auth provider
- Setup Next.js catch-all route for `/admin`
- Create basic theme customization

**Deliverables**:
- React-Admin app renders at `/admin`
- Authentication works (admin users only)
- Data provider connects to backend API

**Acceptance Criteria**:
- `/admin` route accessible
- Non-admin users redirected
- Admin dashboard shows

---

### Phase 2: Resource Configuration (Day 2)

**Tasks**:
- Configure RSS Sources resource (List, Create, Edit, Show)
- Configure Casters resource (List, Create, Edit, Show)
- Configure LLM Configs resource (List, Create, Edit, Show)
- Configure Users resource (List, Create, Edit, Show)
- Configure Podcasts resource (List, Show - read-only)
- Configure Episodes resource (List, Show - read-only)

**Deliverables**:
- All 6 resources have functional CRUD interfaces
- Forms have validation
- Tables have sorting, filtering, pagination

**Acceptance Criteria**:
- Can view all resources
- Can create new records for editable resources
- Can edit existing records
- Can delete records with confirmation

---

### Phase 3: Custom Components & Actions (Day 2-3)

**Tasks**:
- Implement VoicePreviewField component
- Implement LLMTestButton component
- Add custom tabs for fetch history, usage stats
- Add bulk actions for users (activate, deactivate)
- Customize theme colors to match PodForger branding

**Deliverables**:
- Voice preview button plays TTS samples
- LLM test button validates configurations
- Fetch history visible in RSS source edit
- Bulk user actions work

**Acceptance Criteria**:
- Voice preview plays audio
- LLM test shows response
- Bulk actions update multiple records

---

### Phase 4: Testing & Polish (Day 3)

**Tasks**:
- Write 8 Playwright E2E tests
- Test all CRUD operations
- Test authentication and authorization
- Fix any bugs found during testing
- Optimize data provider for performance
- Add loading states and error handling

**Deliverables**:
- All 8 E2E tests passing
- Bug-free admin panel
- Good error handling and loading states

**Acceptance Criteria**:
- All tests pass
- No console errors
- Good user experience (loading spinners, error messages)

---

## Summary

DD-F006 Admin Interface Module uses **React-Admin** to rapidly build a production-ready admin panel in 2-3 days instead of 14-16 days. This configuration-based approach provides:

- **90% faster development** (2-3 days vs 14-16 days)
- **Enterprise-grade features** out of the box
- **Minimal custom code** (~500 LOC vs ~3000+ LOC)
- **Material-UI design** with responsive layout
- **Built-in accessibility** and optimizations
- **Only 8 E2E tests** instead of 28

**Trade-off**: Less control over UI customization, but significantly faster time-to-market for a fully functional admin interface.

---

**END OF DD-F006 DESIGN DOCUMENT (REACT-ADMIN)**
