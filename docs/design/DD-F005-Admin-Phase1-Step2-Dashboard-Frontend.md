# DD-F005 Admin Phase 1 Step 2: Dashboard Frontend

**Document ID**: `DD-F005-Admin-Phase1-Step2-Dashboard-Frontend`
**Feature**: Admin Dashboard Frontend UI
**Phase**: 1 (Dashboard)
**Step**: 2 (Frontend)
**Developer**: DEV01
**Created**: 2025-11-07
**Status**: APPROVED

---

## 1. Overview

### Purpose
Implement the Admin Dashboard homepage UI for PodForger admin panel using React-Admin 4.x, providing administrators with system overview, recent activity, quick actions, and analytics charts with auto-refresh capability.

### Scope
- Dashboard homepage component replacing default React-Admin dashboard
- System status cards (4 statistics cards)
- Recent activity feed with pagination
- Quick actions panel (4 action buttons)
- Analytics charts section (3 charts using Recharts)
- Auto-refresh toggle (Off, 10s, 30s, 60s)

### Out of Scope
- Backend API implementation (covered in Phase1-Step1-Dashboard-Backend)
- Real-time WebSocket/SSE connections
- Advanced filtering and search
- Custom date range pickers (using preset ranges only)

---

## 2. Goals

### Primary Goals
1. **Clear System Overview**: Visual dashboard showing key metrics at a glance
2. **Activity Monitoring**: Display last 20 admin actions with user context
3. **Quick Access**: One-click actions for common administrative tasks
4. **Trend Visualization**: Charts showing episode trends, task breakdown, user growth
5. **Auto-Refresh**: Configurable polling for real-time updates

### Success Criteria
- ✅ Dashboard loads in <2 seconds
- ✅ Auto-refresh works correctly with 4 interval options
- ✅ Charts render data accurately using Recharts
- ✅ Quick actions provide feedback (success/error)
- ✅ Responsive layout works on tablet and desktop
- ✅ 15+ frontend tests passing with 80%+ coverage

---

## 3. Database Schema Validation

### No Database Changes Required
This is a frontend-only implementation consuming existing APIs from Phase1-Step1-Dashboard-Backend.

---

## 4. Test-Driven Development (TDD)

### Test File Structure

**Component Tests**: `frontend/tests/unit/admin/dashboard/`
**Integration Tests**: `frontend/tests/e2e/admin-dashboard.spec.ts`

### Test Plan (15 Tests Total)

#### Dashboard Component (5 tests)
```typescript
// tests/unit/admin/dashboard/AdminDashboard.test.tsx

describe('AdminDashboard', () => {
  it('should render all dashboard sections', () => {
    // Verify stats cards, activity feed, quick actions, charts all render
  });

  it('should fetch dashboard stats on mount', async () => {
    // Mock API call, verify data fetching
  });

  it('should display loading state while fetching', () => {
    // Verify skeleton loaders appear
  });

  it('should display error state on API failure', () => {
    // Mock API error, verify error message
  });

  it('should refresh data when refresh button clicked', async () => {
    // Simulate refresh button click, verify refetch
  });
});
```

#### System Status Cards (3 tests)
```typescript
// tests/unit/admin/dashboard/SystemStatusCards.test.tsx

describe('SystemStatusCards', () => {
  it('should display all 4 stat cards with correct data', () => {
    // Mock stats data, verify all cards render
  });

  it('should format large numbers with thousands separators', () => {
    // Test number formatting (1,234)
  });

  it('should display loading skeletons when data not available', () => {
    // Verify skeleton loaders
  });
});
```

#### Recent Activity Feed (3 tests)
```typescript
// tests/unit/admin/dashboard/RecentActivityFeed.test.tsx

describe('RecentActivityFeed', () => {
  it('should display list of recent activities', () => {
    // Mock activity data, verify list renders
  });

  it('should format timestamps correctly', () => {
    // Test relative time formatting (2 hours ago)
  });

  it('should display empty state when no activities', () => {
    // Verify empty state message
  });
});
```

#### Quick Actions Panel (2 tests)
```typescript
// tests/unit/admin/dashboard/QuickActionsPanel.test.tsx

describe('QuickActionsPanel', () => {
  it('should render all 4 action buttons', () => {
    // Verify buttons present
  });

  it('should disable buttons during action execution', async () => {
    // Simulate action, verify button disabled
  });
});
```

#### Auto-Refresh Toggle (2 tests)
```typescript
// tests/unit/admin/dashboard/AutoRefreshToggle.test.tsx

describe('AutoRefreshToggle', () => {
  it('should render all 4 refresh interval options', () => {
    // Verify Off, 10s, 30s, 60s options
  });

  it('should trigger refresh at selected interval', async () => {
    // Mock timer, verify refetch called
  });
});
```

---

## 5. Implementation Design

### Component Architecture

```
AdminDashboard (main container)
├── SystemStatusCards (4 stat cards)
├── RecentActivityFeed (activity list with pagination)
├── QuickActionsPanel (4 action buttons)
└── ChartsSection
    ├── EpisodeTrendsChart (line chart)
    ├── TaskBreakdownChart (pie chart)
    └── UserGrowthChart (line chart)
```

### File Structure

```
frontend/src/admin/resources/dashboard/
├── AdminDashboard.tsx              # Main dashboard container
├── SystemStatusCards.tsx           # Stats cards component
├── RecentActivityFeed.tsx          # Activity feed component
├── QuickActionsPanel.tsx           # Quick actions component
├── ChartsSection.tsx               # Charts container
├── AutoRefreshToggle.tsx           # Refresh interval selector
└── types.ts                        # TypeScript interfaces
```

### 5.1 Main Dashboard Component

**File**: `frontend/src/admin/resources/dashboard/AdminDashboard.tsx`

```typescript
import React, { useState, useEffect } from 'react';
import { Grid, Paper, Box, Typography } from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import SystemStatusCards from './SystemStatusCards';
import RecentActivityFeed from './RecentActivityFeed';
import QuickActionsPanel from './QuickActionsPanel';
import ChartsSection from './ChartsSection';
import AutoRefreshToggle from './AutoRefreshToggle';
import { DashboardStats, RefreshInterval } from './types';

export const AdminDashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshInterval, setRefreshInterval] = useState<RefreshInterval>('off');
  const dataProvider = useDataProvider();
  const notify = useNotify();

  const fetchDashboardStats = async () => {
    try {
      setLoading(true);
      const { data } = await dataProvider.getOne('admin/dashboard/stats', { id: '' });
      setStats(data);
    } catch (error) {
      notify('Failed to load dashboard stats', { type: 'error' });
      console.error('Dashboard stats error:', error);
    } finally {
      setLoading(false);
    }
  };

  // Initial fetch
  useEffect(() => {
    fetchDashboardStats();
  }, []);

  // Auto-refresh logic
  useEffect(() => {
    if (refreshInterval === 'off') return;

    const intervalMs = {
      '10s': 10000,
      '30s': 30000,
      '60s': 60000,
    }[refreshInterval];

    const timer = setInterval(() => {
      fetchDashboardStats();
    }, intervalMs);

    return () => clearInterval(timer);
  }, [refreshInterval]);

  return (
    <Box sx={{ p: 3 }}>
      {/* Header with auto-refresh toggle */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4">Dashboard</Typography>
        <AutoRefreshToggle value={refreshInterval} onChange={setRefreshInterval} />
      </Box>

      {/* System Status Cards */}
      <SystemStatusCards stats={stats} loading={loading} />

      {/* Main Content Grid */}
      <Grid container spacing={3} sx={{ mt: 2 }}>
        {/* Recent Activity Feed - Left Column */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Recent Activity
            </Typography>
            <RecentActivityFeed />
          </Paper>
        </Grid>

        {/* Quick Actions Panel - Right Column */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>
              Quick Actions
            </Typography>
            <QuickActionsPanel onActionComplete={fetchDashboardStats} />
          </Paper>
        </Grid>
      </Grid>

      {/* Charts Section */}
      <ChartsSection />
    </Box>
  );
};

export default AdminDashboard;
```

### 5.2 System Status Cards

**File**: `frontend/src/admin/resources/dashboard/SystemStatusCards.tsx`

```typescript
import React from 'react';
import { Grid, Card, CardContent, Typography, Box, Skeleton } from '@mui/material';
import {
  Podcasts as PodcastsIcon,
  People as PeopleIcon,
  Assignment as TaskIcon,
  Movie as EpisodeIcon,
} from '@mui/icons-material';
import { DashboardStats } from './types';

interface Props {
  stats: DashboardStats | null;
  loading: boolean;
}

const StatCard: React.FC<{
  title: string;
  value: number;
  icon: React.ReactElement;
  subtitle?: string;
  loading: boolean;
}> = ({ title, value, icon, subtitle, loading }) => (
  <Card>
    <CardContent>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Box>
          <Typography color="textSecondary" gutterBottom variant="body2">
            {title}
          </Typography>
          {loading ? (
            <Skeleton width={100} height={40} />
          ) : (
            <Typography variant="h4">{value.toLocaleString()}</Typography>
          )}
          {subtitle && (
            <Typography variant="body2" color="textSecondary">
              {subtitle}
            </Typography>
          )}
        </Box>
        <Box sx={{ color: 'primary.main', fontSize: 40 }}>{icon}</Box>
      </Box>
    </CardContent>
  </Card>
);

export const SystemStatusCards: React.FC<Props> = ({ stats, loading }) => {
  return (
    <Grid container spacing={3}>
      <Grid item xs={12} sm={6} md={3}>
        <StatCard
          title="Active Podcasts"
          value={stats?.active_podcasts || 0}
          icon={<PodcastsIcon fontSize="inherit" />}
          loading={loading}
        />
      </Grid>

      <Grid item xs={12} sm={6} md={3}>
        <StatCard
          title="Total Users"
          value={stats?.total_users || 0}
          subtitle={`${stats?.active_users || 0} active`}
          icon={<PeopleIcon fontSize="inherit" />}
          loading={loading}
        />
      </Grid>

      <Grid item xs={12} sm={6} md={3}>
        <StatCard
          title="Task Queue"
          value={
            (stats?.task_queue_stats.pending || 0) +
            (stats?.task_queue_stats.running || 0)
          }
          subtitle={`${stats?.task_queue_stats.failed || 0} failed`}
          icon={<TaskIcon fontSize="inherit" />}
          loading={loading}
        />
      </Grid>

      <Grid item xs={12} sm={6} md={3}>
        <StatCard
          title="Episodes"
          value={stats?.episode_stats.completed || 0}
          subtitle={`${stats?.episode_stats.generating || 0} generating`}
          icon={<EpisodeIcon fontSize="inherit" />}
          loading={loading}
        />
      </Grid>
    </Grid>
  );
};

export default SystemStatusCards;
```

### 5.3 Recent Activity Feed

**File**: `frontend/src/admin/resources/dashboard/RecentActivityFeed.tsx`

```typescript
import React, { useState, useEffect } from 'react';
import {
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  Typography,
  Box,
  CircularProgress,
} from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import { formatDistanceToNow } from 'date-fns';
import { ActivityEntry } from './types';

export const RecentActivityFeed: React.FC = () => {
  const [activities, setActivities] = useState<ActivityEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const dataProvider = useDataProvider();
  const notify = useNotify();

  useEffect(() => {
    const fetchActivities = async () => {
      try {
        setLoading(true);
        const { data } = await dataProvider.getList('admin/dashboard/activity', {
          pagination: { page: 1, perPage: 20 },
          sort: { field: 'created_at', order: 'DESC' },
          filter: {},
        });
        setActivities(data.activities || []);
      } catch (error) {
        notify('Failed to load recent activity', { type: 'error' });
        console.error('Activity feed error:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchActivities();
  }, []);

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (activities.length === 0) {
    return (
      <Typography variant="body2" color="textSecondary" align="center" sx={{ py: 4 }}>
        No recent activity
      </Typography>
    );
  }

  return (
    <List sx={{ maxHeight: 400, overflow: 'auto' }}>
      {activities.map((activity) => (
        <ListItem key={activity.id} alignItems="flex-start">
          <ListItemAvatar>
            <Avatar>{activity.user_name.charAt(0)}</Avatar>
          </ListItemAvatar>
          <ListItemText
            primary={
              <Typography variant="body2">
                <strong>{activity.user_name}</strong> {activity.action_type.replace(/_/g, ' ')}
              </Typography>
            }
            secondary={
              <>
                <Typography component="span" variant="body2" color="textSecondary">
                  {activity.resource_type}
                  {activity.resource_id && ` #${activity.resource_id}`}
                </Typography>
                <br />
                <Typography component="span" variant="caption" color="textSecondary">
                  {formatDistanceToNow(new Date(activity.created_at), { addSuffix: true })}
                </Typography>
              </>
            }
          />
        </ListItem>
      ))}
    </List>
  );
};

export default RecentActivityFeed;
```

### 5.4 Quick Actions Panel

**File**: `frontend/src/admin/resources/dashboard/QuickActionsPanel.tsx`

```typescript
import React, { useState } from 'react';
import { Grid, Button, Box } from '@mui/material';
import {
  RssFeed as RssIcon,
  Category as CategoryIcon,
  Error as ErrorIcon,
  Security as SecurityIcon,
} from '@mui/icons-material';
import { useDataProvider, useNotify } from 'react-admin';

interface Props {
  onActionComplete?: () => void;
}

export const QuickActionsPanel: React.FC<Props> = ({ onActionComplete }) => {
  const [loading, setLoading] = useState<{ [key: string]: boolean }>({});
  const dataProvider = useDataProvider();
  const notify = useNotify();

  const executeAction = async (
    actionType: string,
    endpoint: string,
    successMessage: string
  ) => {
    try {
      setLoading((prev) => ({ ...prev, [actionType]: true }));

      const { data } = await dataProvider.create(endpoint, { data: {} });

      if (data.success) {
        notify(successMessage, { type: 'success' });
        if (onActionComplete) onActionComplete();
      } else {
        notify(data.message || 'Action failed', { type: 'error' });
      }
    } catch (error) {
      notify('Failed to execute action', { type: 'error' });
      console.error('Quick action error:', error);
    } finally {
      setLoading((prev) => ({ ...prev, [actionType]: false }));
    }
  };

  return (
    <Grid container spacing={2}>
      <Grid item xs={12} sm={6}>
        <Button
          fullWidth
          variant="contained"
          startIcon={<RssIcon />}
          disabled={loading['rss_fetch']}
          onClick={() =>
            executeAction(
              'rss_fetch',
              'admin/dashboard/actions/launch-rss-fetch',
              'RSS fetch launched successfully'
            )
          }
          sx={{ py: 1.5 }}
        >
          Launch RSS Fetch
        </Button>
      </Grid>

      <Grid item xs={12} sm={6}>
        <Button
          fullWidth
          variant="contained"
          startIcon={<CategoryIcon />}
          disabled={loading['classification']}
          onClick={() =>
            executeAction(
              'classification',
              'admin/dashboard/actions/launch-classification',
              'Classification launched successfully'
            )
          }
          sx={{ py: 1.5 }}
        >
          Launch Classification
        </Button>
      </Grid>

      <Grid item xs={12} sm={6}>
        <Button
          fullWidth
          variant="outlined"
          startIcon={<ErrorIcon />}
          href="#/admin/task-queue?filter={%22status%22:%22failed%22}"
          sx={{ py: 1.5 }}
        >
          View Failed Tasks
        </Button>
      </Grid>

      <Grid item xs={12} sm={6}>
        <Button
          fullWidth
          variant="outlined"
          startIcon={<SecurityIcon />}
          href="#/admin/security-incidents"
          sx={{ py: 1.5 }}
        >
          Security Alerts
        </Button>
      </Grid>
    </Grid>
  );
};

export default QuickActionsPanel;
```

### 5.5 Auto-Refresh Toggle

**File**: `frontend/src/admin/resources/dashboard/AutoRefreshToggle.tsx`

```typescript
import React from 'react';
import { ToggleButtonGroup, ToggleButton } from '@mui/material';
import { RefreshInterval } from './types';

interface Props {
  value: RefreshInterval;
  onChange: (value: RefreshInterval) => void;
}

export const AutoRefreshToggle: React.FC<Props> = ({ value, onChange }) => {
  return (
    <ToggleButtonGroup
      value={value}
      exclusive
      onChange={(_, newValue) => {
        if (newValue !== null) onChange(newValue as RefreshInterval);
      }}
      size="small"
    >
      <ToggleButton value="off">Off</ToggleButton>
      <ToggleButton value="10s">10s</ToggleButton>
      <ToggleButton value="30s">30s</ToggleButton>
      <ToggleButton value="60s">60s</ToggleButton>
    </ToggleButtonGroup>
  );
};

export default AutoRefreshToggle;
```

### 5.6 Charts Section

**File**: `frontend/src/admin/resources/dashboard/ChartsSection.tsx`

```typescript
import React, { useState, useEffect } from 'react';
import { Grid, Paper, Typography, Box } from '@mui/material';
import { useDataProvider, useNotify } from 'react-admin';
import {
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { EpisodeTrendData, TaskBreakdownData, UserGrowthData } from './types';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

export const ChartsSection: React.FC = () => {
  const [episodeTrends, setEpisodeTrends] = useState<EpisodeTrendData[]>([]);
  const [taskBreakdown, setTaskBreakdown] = useState<TaskBreakdownData[]>([]);
  const [userGrowth, setUserGrowth] = useState<UserGrowthData[]>([]);
  const dataProvider = useDataProvider();
  const notify = useNotify();

  useEffect(() => {
    const fetchChartData = async () => {
      try {
        // Fetch episode trends (last 30 days)
        const { data: episodeData } = await dataProvider.getList(
          'admin/dashboard/charts/episode-trends',
          {
            pagination: { page: 1, perPage: 30 },
            sort: { field: 'date', order: 'ASC' },
            filter: { days: 30 },
          }
        );
        setEpisodeTrends(episodeData.data || []);

        // Fetch task breakdown
        const { data: taskData } = await dataProvider.getList(
          'admin/dashboard/charts/task-breakdown',
          {
            pagination: { page: 1, perPage: 10 },
            sort: { field: 'status', order: 'ASC' },
            filter: {},
          }
        );
        setTaskBreakdown(taskData.data || []);

        // Fetch user growth (last 30 days)
        const { data: userData } = await dataProvider.getList(
          'admin/dashboard/charts/user-growth',
          {
            pagination: { page: 1, perPage: 30 },
            sort: { field: 'date', order: 'ASC' },
            filter: { days: 30 },
          }
        );
        setUserGrowth(userData.data || []);
      } catch (error) {
        notify('Failed to load chart data', { type: 'error' });
        console.error('Chart data error:', error);
      }
    };

    fetchChartData();
  }, []);

  return (
    <Grid container spacing={3} sx={{ mt: 2 }}>
      {/* Episode Trends Chart */}
      <Grid item xs={12} md={6}>
        <Paper sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>
            Episode Trends (30 Days)
          </Typography>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={episodeTrends}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="completed" stroke="#00C49F" name="Completed" />
              <Line type="monotone" dataKey="failed" stroke="#FF8042" name="Failed" />
              <Line type="monotone" dataKey="pending" stroke="#FFBB28" name="Pending" />
            </LineChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>

      {/* Task Breakdown Chart */}
      <Grid item xs={12} md={6}>
        <Paper sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>
            Task Queue Breakdown
          </Typography>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={taskBreakdown}
                dataKey="count"
                nameKey="status"
                cx="50%"
                cy="50%"
                outerRadius={100}
                label
              >
                {taskBreakdown.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>

      {/* User Growth Chart */}
      <Grid item xs={12}>
        <Paper sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>
            User Growth (30 Days)
          </Typography>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={userGrowth}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="new_users"
                stroke="#0088FE"
                name="New Users"
              />
              <Line
                type="monotone"
                dataKey="total_users"
                stroke="#00C49F"
                name="Total Users"
              />
            </LineChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>
    </Grid>
  );
};

export default ChartsSection;
```

### 5.7 TypeScript Types

**File**: `frontend/src/admin/resources/dashboard/types.ts`

```typescript
export type RefreshInterval = 'off' | '10s' | '30s' | '60s';

export interface TaskQueueStats {
  pending: number;
  running: number;
  completed: number;
  failed: number;
}

export interface EpisodeStats {
  pending: number;
  generating: number;
  completed: number;
  failed: number;
}

export interface DashboardStats {
  active_podcasts: number;
  total_users: number;
  active_users: number;
  task_queue_stats: TaskQueueStats;
  episode_stats: EpisodeStats;
  recent_activity_count: number;
}

export interface ActivityEntry {
  id: number;
  user_email: string;
  user_name: string;
  action_type: string;
  resource_type: string;
  resource_id?: number;
  details?: Record<string, unknown>;
  ip_address?: string;
  created_at: string;
}

export interface EpisodeTrendData {
  date: string;
  completed: number;
  failed: number;
  pending: number;
}

export interface TaskBreakdownData {
  status: string;
  count: number;
}

export interface UserGrowthData {
  date: string;
  new_users: number;
  total_users: number;
}
```

---

## 6. API Changes

### No Backend API Changes
This component consumes existing APIs from Phase1-Step1-Dashboard-Backend.

### Data Provider Integration

The dashboard uses React-Admin's `useDataProvider` hook to call backend endpoints:

```typescript
// Dashboard stats
const { data } = await dataProvider.getOne('admin/dashboard/stats', { id: '' });

// Recent activity
const { data } = await dataProvider.getList('admin/dashboard/activity', {
  pagination: { page: 1, perPage: 20 },
  sort: { field: 'created_at', order: 'DESC' },
  filter: {},
});

// Quick actions
const { data } = await dataProvider.create('admin/dashboard/actions/launch-rss-fetch', {
  data: {},
});

// Charts
const { data } = await dataProvider.getList('admin/dashboard/charts/episode-trends', {
  pagination: { page: 1, perPage: 30 },
  sort: { field: 'date', order: 'ASC' },
  filter: { days: 30 },
});
```

---

## 7. Data Structures & Schemas

All TypeScript interfaces defined in `types.ts` (Section 5.7).

---

## 8. Observability

### Frontend Error Tracking

```typescript
// Error logging
try {
  await fetchDashboardStats();
} catch (error) {
  console.error('Dashboard error:', {
    component: 'AdminDashboard',
    action: 'fetchStats',
    error: error instanceof Error ? error.message : 'Unknown error',
    timestamp: new Date().toISOString(),
  });
  notify('Failed to load dashboard', { type: 'error' });
}
```

### Performance Monitoring

```typescript
// Track dashboard load time
const startTime = performance.now();
await fetchDashboardStats();
const loadTime = performance.now() - startTime;

if (loadTime > 2000) {
  console.warn('Dashboard loaded slowly:', {
    loadTime,
    threshold: 2000,
  });
}
```

---

## 9. AI Development Considerations

### TDD Workflow

**Phase 1: Write Tests (RED)**
```bash
# Write all 15 tests first
npm test tests/unit/admin/dashboard/
# Expected: All tests fail initially
```

**Phase 2: Implement (GREEN)**
```bash
# Implement components one by one
npm test tests/unit/admin/dashboard/AdminDashboard.test.tsx
# Output: 5 passed

npm test tests/unit/admin/dashboard/SystemStatusCards.test.tsx
# Output: 3 passed
```

**Phase 3: Refactor (REFACTOR)**
```bash
# Optimize, improve code quality
npm test tests/unit/admin/dashboard/ -- --coverage
# Output: 15 passed, Coverage: 85%
```

### Common Pitfalls

1. **Don't forget loading states**: Always show skeletons while fetching
2. **Don't ignore errors**: Display user-friendly error messages
3. **Don't block UI**: Disable buttons during async operations
4. **Don't forget cleanup**: Clear intervals on component unmount
5. **Don't hardcode URLs**: Use React-Admin's dataProvider

---

## 10. Dependencies

### Existing Dependencies (Already Installed)
- `react-admin` - Admin framework
- `@mui/material` - UI components
- `recharts` - Charting library
- `date-fns` - Date formatting
- `react` - UI library
- `typescript` - Type safety

### No New Dependencies Required

---

## 11. Risk Assessment

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Auto-refresh memory leak | Medium | Medium | Clear intervals in useEffect cleanup |
| Charts performance with large datasets | Low | Medium | Limit data to 90 days maximum |
| Quick action double-click | Medium | Low | Disable buttons during execution |
| Activity feed infinite scroll performance | Low | Low | Use pagination with limit 20 |

---

## 12. Testing Plan

### Unit Tests (15 tests)
- AdminDashboard: 5 tests
- SystemStatusCards: 3 tests
- RecentActivityFeed: 3 tests
- QuickActionsPanel: 2 tests
- AutoRefreshToggle: 2 tests

### E2E Tests (3 tests)
```typescript
// tests/e2e/admin-dashboard.spec.ts

test('dashboard loads and displays all sections', async ({ page }) => {
  await page.goto('/admin#/dashboard');
  await expect(page.locator('text=Active Podcasts')).toBeVisible();
  await expect(page.locator('text=Recent Activity')).toBeVisible();
  await expect(page.locator('text=Quick Actions')).toBeVisible();
});

test('quick action launches RSS fetch', async ({ page }) => {
  await page.goto('/admin#/dashboard');
  await page.click('text=Launch RSS Fetch');
  await expect(page.locator('text=RSS fetch launched successfully')).toBeVisible();
});

test('auto-refresh updates dashboard', async ({ page }) => {
  await page.goto('/admin#/dashboard');
  const initialValue = await page.locator('[data-testid="active-podcasts-count"]').textContent();
  await page.click('text=10s');
  await page.waitForTimeout(11000);
  // Verify data refreshed (implementation may vary)
});
```

### Coverage Target
- Overall: 80%+
- Critical components: 100%
- Error boundaries: 100%

---

## 13. Alternatives Considered

### Alternative 1: Server-Side Rendering (SSR)
**Pros**: Faster initial page load
**Cons**: React-Admin is SPA-first, SSR adds complexity
**Decision**: Use client-side rendering (React-Admin default)

### Alternative 2: D3.js for Charts
**Pros**: More powerful and customizable
**Cons**: Steeper learning curve, larger bundle size
**Decision**: Use Recharts (simpler, better React integration)

### Alternative 3: Redux for State Management
**Pros**: Centralized state, predictable updates
**Cons**: Overkill for dashboard, React-Admin has built-in state
**Decision**: Use React hooks and React-Admin's built-in state

---

## 14. Living Documentation

### Update Requirements

**When to Update This Document**:
- Adding new dashboard sections
- Changing chart types or data
- Modifying auto-refresh intervals
- Adding new quick actions

**Related Documents to Update**:
- `docs/design/DD-F005-Admin-AI-DEV-Guidelines.md` - If component structure changes
- Frontend README - Add dashboard component documentation

---

## 15. Implementation Checklist

### Component Implementation (4 hours)
- [ ] Create `types.ts` with all TypeScript interfaces
- [ ] Implement `AdminDashboard.tsx` main container
- [ ] Implement `SystemStatusCards.tsx` with 4 cards
- [ ] Implement `RecentActivityFeed.tsx` with pagination
- [ ] Implement `QuickActionsPanel.tsx` with 4 buttons
- [ ] Implement `AutoRefreshToggle.tsx` with interval selector
- [ ] Implement `ChartsSection.tsx` with 3 charts

### Testing (3 hours)
- [ ] Write 5 tests for AdminDashboard
- [ ] Write 3 tests for SystemStatusCards
- [ ] Write 3 tests for RecentActivityFeed
- [ ] Write 2 tests for QuickActionsPanel
- [ ] Write 2 tests for AutoRefreshToggle
- [ ] Write 3 E2E tests
- [ ] Run all tests: `npm test`
- [ ] Verify 80%+ coverage: `npm test -- --coverage`

### Integration (1 hour)
- [ ] Add dashboard route to React-Admin
- [ ] Test with backend APIs running
- [ ] Verify auto-refresh works
- [ ] Test quick actions
- [ ] Verify charts render correctly

### Quality Checks (1 hour)
- [ ] Run linting: `npm run lint`
- [ ] Run formatting: `npm run format`
- [ ] Check TypeScript errors: `npm run type-check`
- [ ] Verify no console errors in browser
- [ ] Test responsive layout on tablet

---

## 16. Appendix

### A. React-Admin Integration

Add dashboard to `App.tsx`:

```typescript
import { Admin, Resource } from 'react-admin';
import AdminDashboard from './resources/dashboard/AdminDashboard';

const App = () => (
  <Admin dashboard={AdminDashboard} dataProvider={dataProvider}>
    {/* Other resources */}
  </Admin>
);
```

### B. Styling Guidelines

Use Material-UI's `sx` prop for styling:

```typescript
<Box sx={{ p: 3, display: 'flex', justifyContent: 'space-between' }}>
  {/* Content */}
</Box>
```

Spacing scale: 1 unit = 8px
- `p: 1` = 8px padding
- `p: 2` = 16px padding
- `p: 3` = 24px padding

### C. Accessibility Considerations

- All buttons have descriptive labels
- Charts have legends and tooltips
- Cards have semantic HTML structure
- Loading states use proper ARIA attributes
- Color contrast meets WCAG AA standards

---

**End of Frontend Design Document**
