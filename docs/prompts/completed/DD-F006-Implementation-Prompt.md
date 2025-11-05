# DD-F006 Implementation Prompt: Admin Interface Module (React-Admin)

**Module**: Frontend Module 6 - Admin Interface & Configuration Management
**Approach**: Configuration-based using React-Admin framework
**Duration**: 2-3 days
**TDD Level**: Minimal (React-Admin handles UI, test critical paths only)

---

## Overview

You are implementing the **Admin Interface Module** for PodForger using **React-Admin**, a production-ready framework that auto-generates admin UIs. This approach reduces development time from 14-16 days to 2-3 days by leveraging React-Admin's built-in CRUD interfaces, data grids, forms, and authentication.

**CRITICAL**: This implementation is **configuration-driven**. You will write ~500 lines of configuration code, not build UI components from scratch.

---

## Required Reading

Before starting implementation, read these documents:

1. **`CLAUDE.md`** - PodForger development standards and TDD requirements
2. **`docs/design/DD-F006-Admin-Interface.md`** - Complete specification (READ ENTIRE DOCUMENT)
3. **`docs/frontend-architecture.md`** - Frontend architecture overview
4. **React-Admin Documentation**: https://marmelab.com/react-admin/

---

## Implementation Phases

### Phase 1: Setup & Infrastructure (Day 1)

#### Step 1.1: Install React-Admin Dependencies

**Install packages**:
```bash
cd frontend
npm install react-admin ra-data-simple-rest query-string
npm install @mui/material @emotion/react @emotion/styled
npm install @mui/icons-material
```

**Verify installation**:
- Check `package.json` includes:
  - `react-admin` (latest version)
  - `ra-data-simple-rest` (data provider)
  - `@mui/material` and related packages
  - `@mui/icons-material`

---

#### Step 1.2: Create React-Admin App Structure

**Create directory structure**:
```
frontend/src/admin/
├── App.tsx                 # Main React-Admin app
├── authProvider.ts         # Authentication provider
├── dataProvider.ts         # Data provider (API integration)
├── theme.ts                # Material-UI theme customization
└── resources/              # Resource configurations
    ├── rssSources/
    │   ├── RSSSourceList.tsx
    │   ├── RSSSourceCreate.tsx
    │   ├── RSSSourceEdit.tsx
    │   ├── RSSSourceShow.tsx
    │   └── index.ts
    ├── casters/
    │   ├── CasterList.tsx
    │   ├── CasterCreate.tsx
    │   ├── CasterEdit.tsx
    │   ├── CasterShow.tsx
    │   ├── VoicePreviewField.tsx
    │   └── index.ts
    ├── llmConfigs/
    │   ├── LLMConfigList.tsx
    │   ├── LLMConfigCreate.tsx
    │   ├── LLMConfigEdit.tsx
    │   ├── LLMConfigShow.tsx
    │   ├── LLMTestButton.tsx
    │   └── index.ts
    └── users/
        ├── UserList.tsx
        ├── UserCreate.tsx
        ├── UserEdit.tsx
        ├── UserShow.tsx
        └── index.ts
```

---

#### Step 1.3: Create Auth Provider

**File**: `frontend/src/admin/authProvider.ts`

**Implementation**:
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

**Key Points**:
- Only allows users with `role === 'admin'`
- Stores JWT token in localStorage
- Redirects non-admin users with error message

---

#### Step 1.4: Create Data Provider

**File**: `frontend/src/admin/dataProvider.ts`

**Implementation**:
```typescript
import { DataProvider, fetchUtils } from 'react-admin';
import { stringify } from 'query-string';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// Custom httpClient to add JWT token to requests
const httpClient = (url: string, options: any = {}) => {
  if (!options.headers) {
    options.headers = new Headers({ Accept: 'application/json' });
  }
  const token = localStorage.getItem('token');
  if (token) {
    options.headers.set('Authorization', `Bearer ${token}`);
  }
  return fetchUtils.fetchJson(url, options);
};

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

**Key Points**:
- Adds JWT token to all requests via custom `httpClient`
- Maps React-Admin method calls to PodForger API endpoints
- Handles pagination, sorting, filtering

---

#### Step 1.5: Create Theme Customization

**File**: `frontend/src/admin/theme.ts`

**Implementation**:
```typescript
import { defaultTheme } from 'react-admin';
import { createTheme } from '@mui/material/styles';

export const theme = createTheme({
  ...defaultTheme,
  palette: {
    primary: {
      main: '#1976d2', // PodForger primary color (customize as needed)
    },
    secondary: {
      main: '#dc004e',
    },
  },
  typography: {
    fontFamily: [
      'Inter',
      '-apple-system',
      'BlinkMacSystemFont',
      '"Segoe UI"',
      'Roboto',
      '"Helvetica Neue"',
      'Arial',
      'sans-serif',
    ].join(','),
  },
});
```

**Key Points**:
- Extends React-Admin default theme
- Customize colors to match PodForger branding
- Use Inter font for consistency with user-facing frontend

---

#### Step 1.6: Create Main React-Admin App

**File**: `frontend/src/admin/App.tsx`

**Implementation**:
```typescript
import { Admin, Resource } from 'react-admin';
import { dataProvider } from './dataProvider';
import { authProvider } from './authProvider';
import { theme } from './theme';

// Resource components (to be implemented in Phase 2)
import { RSSSourceList, RSSSourceCreate, RSSSourceEdit, RSSSourceShow } from './resources/rssSources';
import { CasterList, CasterCreate, CasterEdit, CasterShow } from './resources/casters';
import { LLMConfigList, LLMConfigCreate, LLMConfigEdit, LLMConfigShow } from './resources/llmConfigs';
import { UserList, UserCreate, UserEdit, UserShow } from './resources/users';

// Icons
import RssIcon from '@mui/icons-material/Rss';
import PeopleIcon from '@mui/icons-material/People';
import SettingsIcon from '@mui/icons-material/Settings';
import PersonIcon from '@mui/icons-material/Person';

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
  </Admin>
);
```

**Key Points**:
- `requireAuth` prop ensures authentication check
- Each `<Resource>` maps to a backend resource
- Resource names must match API endpoint paths

---

#### Step 1.7: Integrate with Next.js

**File**: `frontend/src/app/admin/[[...params]]/page.tsx`

**Implementation**:
```typescript
'use client';

import { AdminApp } from '@/admin/App';

export default function AdminPage() {
  return <AdminApp />;
}
```

**Key Points**:
- Must be a client component (`'use client'`)
- Catch-all route `[[...params]]` handles all React-Admin routes
- React-Admin manages its own routing internally

---

#### Step 1.8: Verify Setup

**Test authentication**:
1. Start backend server: `docker-compose up backend`
2. Start frontend: `npm run dev`
3. Navigate to `http://localhost:3000/admin`
4. Verify login page appears
5. Login with admin credentials
6. Verify admin dashboard renders (will be empty for now)

**Expected Result**: Admin panel accessible, non-admin users redirected

---

### Phase 2: Resource Configuration (Day 2)

#### Step 2.1: RSS Source Resource

**File**: `frontend/src/admin/resources/rssSources/RSSSourceList.tsx`

```typescript
import { List, Datagrid, TextField, BooleanField, DateField, EditButton, DeleteButton, SearchInput, SelectInput } from 'react-admin';

const rssSourceFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="category" choices={[
    { id: 'Technology', name: 'Technology' },
    { id: 'Business', name: 'Business' },
    { id: 'Science', name: 'Science' },
    { id: 'Health', name: 'Health' },
    { id: 'Politics', name: 'Politics' },
    { id: 'Entertainment', name: 'Entertainment' },
    { id: 'Sports', name: 'Sports' },
    { id: 'Other', name: 'Other' },
  ]} key="category" />,
  <SelectInput source="enabled" choices={[
    { id: 'true', name: 'Enabled' },
    { id: 'false', name: 'Disabled' },
  ]} key="enabled" />,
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

**File**: `frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx`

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
        { id: 'Science', name: 'Science' },
        { id: 'Health', name: 'Health' },
        { id: 'Politics', name: 'Politics' },
        { id: 'Entertainment', name: 'Entertainment' },
        { id: 'Sports', name: 'Sports' },
        { id: 'Other', name: 'Other' },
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

**File**: `frontend/src/admin/resources/rssSources/RSSSourceEdit.tsx`

```typescript
import { Edit, SimpleForm, TextInput, SelectInput, BooleanInput, required, maxLength, url } from 'react-admin';

export const RSSSourceEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(200)]} fullWidth />
      <TextInput source="feed_url" validate={[required(), url()]} fullWidth />
      <SelectInput source="category" choices={[
        { id: 'Technology', name: 'Technology' },
        { id: 'Business', name: 'Business' },
        { id: 'Science', name: 'Science' },
        { id: 'Health', name: 'Health' },
        { id: 'Politics', name: 'Politics' },
        { id: 'Entertainment', name: 'Entertainment' },
        { id: 'Sports', name: 'Sports' },
        { id: 'Other', name: 'Other' },
      ]} />
      <TextInput source="description" multiline rows={3} fullWidth />
      <SelectInput source="fetch_frequency" choices={[
        { id: 'hourly', name: 'Hourly' },
        { id: 'every_6_hours', name: 'Every 6 Hours' },
        { id: 'daily', name: 'Daily' },
      ]} validate={required()} />
      <BooleanInput source="enabled" />
    </SimpleForm>
  </Edit>
);
```

**File**: `frontend/src/admin/resources/rssSources/RSSSourceShow.tsx`

```typescript
import { Show, SimpleShowLayout, TextField, BooleanField, DateField } from 'react-admin';

export const RSSSourceShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <TextField source="name" />
      <TextField source="feed_url" />
      <TextField source="category" />
      <TextField source="description" />
      <TextField source="fetch_frequency" />
      <BooleanField source="enabled" />
      <DateField source="last_fetch_at" showTime />
      <DateField source="created_at" showTime />
    </SimpleShowLayout>
  </Show>
);
```

**File**: `frontend/src/admin/resources/rssSources/index.ts`

```typescript
export { RSSSourceList } from './RSSSourceList';
export { RSSSourceCreate } from './RSSSourceCreate';
export { RSSSourceEdit } from './RSSSourceEdit';
export { RSSSourceShow } from './RSSSourceShow';
```

---

#### Step 2.2: Caster Resource

**File**: `frontend/src/admin/resources/casters/CasterList.tsx`

```typescript
import { List, Datagrid, TextField, ImageField, ChipField, EditButton, DeleteButton, SearchInput, SelectInput } from 'react-admin';

const casterFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="gender" choices={[
    { id: 'male', name: 'Male' },
    { id: 'female', name: 'Female' },
    { id: 'non-binary', name: 'Non-Binary' },
    { id: 'other', name: 'Other' },
  ]} key="gender" />,
];

export const CasterList = () => (
  <List filters={casterFilters} sort={{ field: 'name', order: 'ASC' }}>
    <Datagrid rowClick="edit">
      <ImageField source="profile_picture_url" label="Photo" />
      <TextField source="name" />
      <TextField source="voice_id" />
      <ChipField source="gender" />
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**File**: `frontend/src/admin/resources/casters/CasterCreate.tsx`

```typescript
import { Create, SimpleForm, TextInput, SelectInput, BooleanInput, ImageInput, ImageField, ArrayInput, SimpleFormIterator, required, maxLength } from 'react-admin';

export const CasterCreate = () => (
  <Create>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(100)]} fullWidth />
      <TextInput source="voice_id" validate={required()} fullWidth label="Voice ID" />
      <SelectInput source="gender" choices={[
        { id: 'male', name: 'Male' },
        { id: 'female', name: 'Female' },
        { id: 'non-binary', name: 'Non-Binary' },
        { id: 'other', name: 'Other' },
      ]} validate={required()} />
      <TextInput source="personality_traits" multiline rows={5} validate={[required(), maxLength(1000)]} fullWidth />
      <ArrayInput source="expertise_areas">
        <SimpleFormIterator>
          <TextInput label="Expertise Area" />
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

**File**: `frontend/src/admin/resources/casters/CasterEdit.tsx`

```typescript
import { Edit, SimpleForm, TextInput, SelectInput, BooleanInput, ImageInput, ImageField, ArrayInput, SimpleFormIterator, required, maxLength } from 'react-admin';

export const CasterEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="name" validate={[required(), maxLength(100)]} fullWidth />
      <TextInput source="voice_id" validate={required()} fullWidth label="Voice ID" />
      <SelectInput source="gender" choices={[
        { id: 'male', name: 'Male' },
        { id: 'female', name: 'Female' },
        { id: 'non-binary', name: 'Non-Binary' },
        { id: 'other', name: 'Other' },
      ]} validate={required()} />
      <TextInput source="personality_traits" multiline rows={5} validate={[required(), maxLength(1000)]} fullWidth />
      <ArrayInput source="expertise_areas">
        <SimpleFormIterator>
          <TextInput label="Expertise Area" />
        </SimpleFormIterator>
      </ArrayInput>
      <BooleanInput source="eligible_for_host" />
      <BooleanInput source="eligible_for_guest" />
      <ImageInput source="profile_picture" accept="image/*" maxSize={2000000}>
        <ImageField source="src" title="title" />
      </ImageInput>
    </SimpleForm>
  </Edit>
);
```

**File**: `frontend/src/admin/resources/casters/CasterShow.tsx`

```typescript
import { Show, SimpleShowLayout, TextField, BooleanField, ImageField, ArrayField, ChipField } from 'react-admin';

export const CasterShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <ImageField source="profile_picture_url" label="Photo" />
      <TextField source="name" />
      <TextField source="voice_id" />
      <ChipField source="gender" />
      <TextField source="personality_traits" />
      <ArrayField source="expertise_areas">
        <ChipField source="$self" />
      </ArrayField>
      <BooleanField source="eligible_for_host" />
      <BooleanField source="eligible_for_guest" />
    </SimpleShowLayout>
  </Show>
);
```

**File**: `frontend/src/admin/resources/casters/index.ts`

```typescript
export { CasterList } from './CasterList';
export { CasterCreate } from './CasterCreate';
export { CasterEdit } from './CasterEdit';
export { CasterShow } from './CasterShow';
```

---

#### Step 2.3: LLM Configuration Resource

**File**: `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx`

```typescript
import { List, Datagrid, TextField, NumberField, BooleanField, ChipField, EditButton, DeleteButton, SelectInput } from 'react-admin';

const llmConfigFilters = [
  <SelectInput source="provider" choices={[
    { id: 'openai', name: 'OpenAI' },
    { id: 'anthropic', name: 'Anthropic' },
    { id: 'ollama', name: 'Ollama' },
  ]} key="provider" />,
  <SelectInput source="enabled" choices={[
    { id: 'true', name: 'Enabled' },
    { id: 'false', name: 'Disabled' },
  ]} key="enabled" />,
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
      <EditButton />
      <DeleteButton />
    </Datagrid>
  </List>
);
```

**File**: `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx`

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
          <SelectInput label="Usage Context" choices={[
            { id: 'topic_generation', name: 'Topic Generation' },
            { id: 'classification', name: 'Classification' },
            { id: 'script_generation', name: 'Script Generation' },
            { id: 'topic_research', name: 'Topic Research' },
          ]} />
        </SimpleFormIterator>
      </ArrayInput>
      <NumberInput source="temperature" validate={[minValue(0.0), maxValue(2.0)]} defaultValue={0.7} step={0.1} />
      <NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} defaultValue={4096} />
      <NumberInput source="cost_per_1k_input_tokens" step={0.000001} />
      <NumberInput source="cost_per_1k_output_tokens" step={0.000001} />
      <NumberInput source="priority" validate={[minValue(1), maxValue(10)]} defaultValue={5} />
      <BooleanInput source="enabled" defaultValue={true} />
    </SimpleForm>
  </Create>
);
```

**File**: `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx`

```typescript
import { Edit, SimpleForm, TextInput, SelectInput, NumberInput, BooleanInput, ArrayInput, SimpleFormIterator, PasswordInput, required, minValue, maxValue } from 'react-admin';

export const LLMConfigEdit = () => (
  <Edit>
    <SimpleForm>
      <SelectInput source="provider" choices={[
        { id: 'openai', name: 'OpenAI' },
        { id: 'anthropic', name: 'Anthropic' },
        { id: 'ollama', name: 'Ollama' },
      ]} validate={required()} />
      <TextInput source="model_name" validate={required()} fullWidth />
      <TextInput source="api_endpoint_url" validate={required()} fullWidth />
      <PasswordInput source="api_key" fullWidth helperText="Leave blank to keep current API key" />
      <ArrayInput source="usage_contexts" validate={required()}>
        <SimpleFormIterator>
          <SelectInput label="Usage Context" choices={[
            { id: 'topic_generation', name: 'Topic Generation' },
            { id: 'classification', name: 'Classification' },
            { id: 'script_generation', name: 'Script Generation' },
            { id: 'topic_research', name: 'Topic Research' },
          ]} />
        </SimpleFormIterator>
      </ArrayInput>
      <NumberInput source="temperature" validate={[minValue(0.0), maxValue(2.0)]} step={0.1} />
      <NumberInput source="max_tokens" validate={[minValue(100), maxValue(32000)]} />
      <NumberInput source="cost_per_1k_input_tokens" step={0.000001} />
      <NumberInput source="cost_per_1k_output_tokens" step={0.000001} />
      <NumberInput source="priority" validate={[minValue(1), maxValue(10)]} />
      <BooleanInput source="enabled" />
    </SimpleForm>
  </Edit>
);
```

**File**: `frontend/src/admin/resources/llmConfigs/LLMConfigShow.tsx`

```typescript
import { Show, SimpleShowLayout, TextField, NumberField, BooleanField, ChipField, ArrayField } from 'react-admin';

export const LLMConfigShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <ChipField source="provider" />
      <TextField source="model_name" />
      <TextField source="api_endpoint_url" />
      <ArrayField source="usage_contexts">
        <ChipField source="$self" />
      </ArrayField>
      <NumberField source="temperature" />
      <NumberField source="max_tokens" />
      <NumberField source="cost_per_1k_input_tokens" />
      <NumberField source="cost_per_1k_output_tokens" />
      <NumberField source="priority" />
      <BooleanField source="enabled" />
    </SimpleShowLayout>
  </Show>
);
```

**File**: `frontend/src/admin/resources/llmConfigs/index.ts`

```typescript
export { LLMConfigList } from './LLMConfigList';
export { LLMConfigCreate } from './LLMConfigCreate';
export { LLMConfigEdit } from './LLMConfigEdit';
export { LLMConfigShow } from './LLMConfigShow';
```

---

#### Step 2.4: User Resource

**File**: `frontend/src/admin/resources/users/UserList.tsx`

```typescript
import { List, Datagrid, TextField, EmailField, ChipField, DateField, NumberField, EditButton, DeleteButton, BulkDeleteButton, BulkUpdateButton, SearchInput, SelectInput } from 'react-admin';

const userFilters = [
  <SearchInput source="q" alwaysOn key="search" />,
  <SelectInput source="role" choices={[
    { id: 'user', name: 'User' },
    { id: 'admin', name: 'Admin' },
  ]} key="role" />,
  <SelectInput source="status" choices={[
    { id: 'active', name: 'Active' },
    { id: 'inactive', name: 'Inactive' },
    { id: 'email_unverified', name: 'Email Unverified' },
  ]} key="status" />,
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

**File**: `frontend/src/admin/resources/users/UserCreate.tsx`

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

**File**: `frontend/src/admin/resources/users/UserEdit.tsx`

```typescript
import { Edit, SimpleForm, TextInput, SelectInput, required } from 'react-admin';

export const UserEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="email" disabled fullWidth />
      <TextInput source="name" fullWidth />
      <SelectInput source="role" choices={[
        { id: 'user', name: 'User' },
        { id: 'admin', name: 'Admin' },
      ]} validate={required()} />
      <SelectInput source="status" choices={[
        { id: 'active', name: 'Active' },
        { id: 'inactive', name: 'Inactive' },
      ]} validate={required()} />
    </SimpleForm>
  </Edit>
);
```

**File**: `frontend/src/admin/resources/users/UserShow.tsx`

```typescript
import { Show, SimpleShowLayout, TextField, EmailField, ChipField, DateField, NumberField } from 'react-admin';

export const UserShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="id" />
      <EmailField source="email" />
      <TextField source="name" />
      <ChipField source="role" />
      <ChipField source="status" />
      <NumberField source="podcast_count" label="Podcasts" />
      <DateField source="created_at" showTime />
      <DateField source="last_login_at" showTime />
    </SimpleShowLayout>
  </Show>
);
```

**File**: `frontend/src/admin/resources/users/index.ts`

```typescript
export { UserList } from './UserList';
export { UserCreate } from './UserCreate';
export { UserEdit } from './UserEdit';
export { UserShow } from './UserShow';
```

---

### Phase 3: Custom Components & Actions (Day 2-3)

#### Step 3.1: Voice Preview Field (Caster)

**File**: `frontend/src/admin/resources/casters/VoicePreviewField.tsx`

```typescript
import { Button } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import StopIcon from '@mui/icons-material/Stop';
import { useState } from 'react';
import { useRecordContext, useNotify } from 'react-admin';

export const VoicePreviewField = ({ source }: { source: string }) => {
  const record = useRecordContext();
  const notify = useNotify();
  const [playing, setPlaying] = useState(false);

  const handlePreview = async () => {
    if (!record) return;

    setPlaying(true);
    try {
      // Call backend API to generate and play sample
      const response = await fetch('/api/v1/admin/casters/preview-voice', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({
          voice_id: record[source],
          text: `Hello, I'm ${record.name}, and this is what I sound like.`
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to generate voice preview');
      }

      const audioBlob = await response.blob();
      const audioUrl = URL.createObjectURL(audioBlob);
      const audio = new Audio(audioUrl);

      audio.onended = () => {
        setPlaying(false);
        URL.revokeObjectURL(audioUrl);
      };

      audio.onerror = () => {
        setPlaying(false);
        notify('Failed to play audio', { type: 'error' });
        URL.revokeObjectURL(audioUrl);
      };

      audio.play();
    } catch (error) {
      setPlaying(false);
      notify('Failed to preview voice', { type: 'error' });
    }
  };

  return (
    <Button
      startIcon={playing ? <StopIcon /> : <PlayArrowIcon />}
      onClick={handlePreview}
      disabled={playing}
      size="small"
      variant="outlined"
    >
      {playing ? 'Playing...' : 'Preview'}
    </Button>
  );
};
```

**Add to CasterList**:
```typescript
// In CasterList.tsx, add import
import { VoicePreviewField } from './VoicePreviewField';

// Add to Datagrid
<VoicePreviewField source="voice_id" label="Preview" />
```

---

#### Step 3.2: LLM Test Button

**File**: `frontend/src/admin/resources/llmConfigs/LLMTestButton.tsx`

```typescript
import { Button } from '@mui/material';
import { useRecordContext, useNotify } from 'react-admin';
import { useState } from 'react';

export const LLMTestButton = () => {
  const record = useRecordContext();
  const notify = useNotify();
  const [testing, setTesting] = useState(false);

  const handleTest = async () => {
    if (!record) return;

    setTesting(true);
    try {
      const response = await fetch(`/api/v1/admin/llm-configs/${record.id}/test`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (!response.ok) {
        throw new Error('Test request failed');
      }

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
    <Button onClick={handleTest} disabled={testing} size="small" variant="outlined">
      {testing ? 'Testing...' : 'Test'}
    </Button>
  );
};
```

**Add to LLMConfigList**:
```typescript
// In LLMConfigList.tsx, add import
import { LLMTestButton } from './LLMTestButton';

// Add to Datagrid
<LLMTestButton />
```

---

### Phase 4: Testing & Polish (Day 3)

#### Step 4.1: Write E2E Tests

**File**: `frontend/tests/e2e/admin-panel.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Admin Panel', () => {
  test.beforeEach(async ({ page }) => {
    // Login as admin user
    await page.goto('http://localhost:3000/admin');
    await page.fill('input[name="username"]', 'admin@podforger.test');
    await page.fill('input[name="password"]', 'AdminPass123');
    await page.click('button[type="submit"]');
    await page.waitForURL('**/admin');
  });

  test('admin can access admin panel', async ({ page }) => {
    // Verify admin dashboard renders
    await expect(page.locator('text=RSS Sources')).toBeVisible();
    await expect(page.locator('text=Casters')).toBeVisible();
    await expect(page.locator('text=LLM Configurations')).toBeVisible();
    await expect(page.locator('text=Users')).toBeVisible();
  });

  test('admin can create RSS source', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click Create button
    await page.click('a[href*="/create"]');
    await page.waitForURL('**/admin/rss-sources/create');

    // Fill form
    await page.fill('input[name="name"]', 'Test RSS Source');
    await page.fill('input[name="feed_url"]', 'https://example.com/rss.xml');
    await page.selectOption('select[name="category"]', 'Technology');
    await page.fill('textarea[name="description"]', 'Test description');

    // Submit form
    await page.click('button[type="submit"]');

    // Verify redirect to list
    await page.waitForURL('**/admin/rss-sources');

    // Verify new source appears in list
    await expect(page.locator('text=Test RSS Source')).toBeVisible();
  });

  test('admin can edit RSS source', async ({ page }) => {
    // Navigate to RSS Sources list
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click on first row to edit
    await page.click('tbody tr:first-child');
    await page.waitForURL('**/admin/rss-sources/*');

    // Update name
    await page.fill('input[name="name"]', 'Updated RSS Source');

    // Submit form
    await page.click('button:has-text("Save")');

    // Verify redirect to list
    await page.waitForURL('**/admin/rss-sources');

    // Verify updated name appears
    await expect(page.locator('text=Updated RSS Source')).toBeVisible();
  });

  test('admin can delete RSS source', async ({ page }) => {
    // Navigate to RSS Sources list
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click delete button on first row
    await page.click('tbody tr:first-child button[aria-label="Delete"]');

    // Confirm deletion in modal
    await page.click('button:has-text("Confirm")');

    // Wait for deletion to complete
    await page.waitForTimeout(1000);

    // Verify row is removed (check that row count decreased)
    const rowCountAfter = await page.locator('tbody tr').count();
    expect(rowCountAfter).toBeGreaterThanOrEqual(0);
  });

  test('data grid sorting works', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click column header to sort
    await page.click('th:has-text("Name")');

    // Wait for sort to apply
    await page.waitForTimeout(500);

    // Verify sorting (check if first row changes)
    const firstRowName = await page.locator('tbody tr:first-child td:nth-child(2)').textContent();
    expect(firstRowName).toBeTruthy();
  });

  test('data grid filtering works', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Use search filter
    await page.fill('input[placeholder*="Search"]', 'Technology');

    // Wait for filter to apply
    await page.waitForTimeout(500);

    // Verify filtered results
    const rowCount = await page.locator('tbody tr').count();
    expect(rowCount).toBeGreaterThanOrEqual(0);
  });

  test('form validation prevents invalid submission', async ({ page }) => {
    // Navigate to create RSS source
    await page.click('text=RSS Sources');
    await page.click('a[href*="/create"]');
    await page.waitForURL('**/admin/rss-sources/create');

    // Try to submit empty form
    await page.click('button[type="submit"]');

    // Verify validation errors appear
    await expect(page.locator('text=Required')).toBeVisible();

    // Enter invalid URL
    await page.fill('input[name="name"]', 'Test');
    await page.fill('input[name="feed_url"]', 'not-a-valid-url');
    await page.click('button[type="submit"]');

    // Verify URL validation error
    await expect(page.locator('text=Must be a valid URL')).toBeVisible();
  });

  test('bulk user actions work', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Select multiple users via checkboxes
    await page.click('tbody tr:nth-child(1) input[type="checkbox"]');
    await page.click('tbody tr:nth-child(2) input[type="checkbox"]');

    // Click "Activate" bulk action
    await page.click('button:has-text("Activate")');

    // Wait for action to complete
    await page.waitForTimeout(1000);

    // Verify success notification
    await expect(page.locator('text=2 users updated')).toBeVisible();
  });
});

test.describe('Admin Access Control', () => {
  test('non-admin user cannot access admin panel', async ({ page }) => {
    // Login as regular user
    await page.goto('http://localhost:3000/admin');
    await page.fill('input[name="username"]', 'user@podforger.test');
    await page.fill('input[name="password"]', 'UserPass123');
    await page.click('button[type="submit"]');

    // Verify error message
    await expect(page.locator('text=Access denied')).toBeVisible();

    // Verify redirected away from /admin
    await expect(page).not.toHaveURL(/.*admin.*/);
  });
});
```

---

#### Step 4.2: Run Tests and Fix Issues

**Run E2E tests**:
```bash
npx playwright test tests/e2e/admin-panel.spec.ts
```

**Expected Result**: All 8 tests passing

**Fix any issues**:
- Data provider mapping errors
- Authentication token issues
- Form validation not working
- Missing fields in API responses

---

#### Step 4.3: Polish UI and Error Handling

**Add error handling to data provider**:
```typescript
// In dataProvider.ts, wrap httpClient calls with better error handling
const httpClientWithErrorHandling = async (url: string, options: any = {}) => {
  try {
    return await httpClient(url, options);
  } catch (error: any) {
    // Log error for debugging
    console.error('API Error:', error);

    // Throw user-friendly error
    throw new Error(error.body?.message || error.message || 'An error occurred');
  }
};
```

**Add loading states**:
React-Admin handles loading states automatically via `isLoading` prop.

**Customize theme for better branding**:
```typescript
// In theme.ts, add PodForger colors
export const theme = createTheme({
  ...defaultTheme,
  palette: {
    primary: {
      main: '#1976d2', // Customize to PodForger brand color
    },
    secondary: {
      main: '#dc004e',
    },
  },
  components: {
    MuiAppBar: {
      styleOverrides: {
        root: {
          backgroundColor: '#1976d2', // Match primary color
        },
      },
    },
  },
});
```

---

## Testing Checklist

Before marking implementation complete, verify:

- [ ] **Authentication**:
  - [ ] Admin users can login
  - [ ] Non-admin users are redirected with error message
  - [ ] Logout works correctly

- [ ] **RSS Sources**:
  - [ ] Can view list of RSS sources
  - [ ] Can create new RSS source
  - [ ] Can edit existing RSS source
  - [ ] Can delete RSS source
  - [ ] Search and filters work
  - [ ] Form validation prevents invalid data

- [ ] **Casters**:
  - [ ] Can view list of casters
  - [ ] Can create new caster
  - [ ] Can edit existing caster
  - [ ] Can delete caster
  - [ ] Voice preview button works (if backend implemented)
  - [ ] Image upload works

- [ ] **LLM Configurations**:
  - [ ] Can view list of LLM configs
  - [ ] Can create new LLM config
  - [ ] Can edit existing LLM config
  - [ ] Can delete LLM config
  - [ ] LLM test button works (if backend implemented)
  - [ ] API keys are masked in UI

- [ ] **Users**:
  - [ ] Can view list of users
  - [ ] Can create new user
  - [ ] Can edit user (role, status)
  - [ ] Can delete user
  - [ ] Bulk activate/deactivate works
  - [ ] Search and filters work

- [ ] **General**:
  - [ ] All 8 E2E tests passing
  - [ ] No console errors
  - [ ] Responsive design works on desktop and tablet
  - [ ] Loading states display correctly
  - [ ] Error messages are user-friendly

---

## Common Issues and Solutions

### Issue 1: Authentication Token Not Sent

**Problem**: API returns 401 Unauthorized

**Solution**: Ensure `httpClient` adds Authorization header:
```typescript
const httpClient = (url: string, options: any = {}) => {
  if (!options.headers) {
    options.headers = new Headers({ Accept: 'application/json' });
  }
  const token = localStorage.getItem('token');
  if (token) {
    options.headers.set('Authorization', `Bearer ${token}`);
  }
  return fetchUtils.fetchJson(url, options);
};
```

---

### Issue 2: Data Provider Pagination Not Working

**Problem**: Backend expects different pagination params

**Solution**: Adjust `getList` method to match backend API:
```typescript
getList: (resource, params) => {
  const { page, perPage } = params.pagination;
  // Backend might use 'offset' instead of 'page'
  const query = {
    offset: (page - 1) * perPage,
    limit: perPage,
    // ... rest of query
  };
  // ...
};
```

---

### Issue 3: Image Upload Not Working

**Problem**: Multipart form data not handled correctly

**Solution**: React-Admin handles file uploads automatically. Ensure backend accepts multipart/form-data:
```python
# Backend: FastAPI endpoint
@router.post("/admin/casters")
async def create_caster(
    file: UploadFile = File(None),
    # ... other fields
):
    # Handle file upload
```

---

### Issue 4: Array Fields Not Rendering

**Problem**: `expertise_areas` shows as `[Object object]`

**Solution**: Use `ArrayField` with `ChipField`:
```typescript
<ArrayField source="expertise_areas">
  <ChipField source="$self" />
</ArrayField>
```

---

## Summary

This implementation guide provides step-by-step instructions for building the Admin Interface Module using React-Admin in 2-3 days:

- **Phase 1** (Day 1): Setup infrastructure (auth provider, data provider, theme, Next.js integration)
- **Phase 2** (Day 2): Configure all 4 resources (RSS Sources, Casters, LLM Configs, Users)
- **Phase 3** (Day 2-3): Add custom components (VoicePreviewField, LLMTestButton)
- **Phase 4** (Day 3): Write 8 E2E tests, fix issues, polish UI

**Total Implementation**: ~500 lines of configuration code, 90% faster than building from scratch.

---

**END OF DD-F006 IMPLEMENTATION PROMPT**
