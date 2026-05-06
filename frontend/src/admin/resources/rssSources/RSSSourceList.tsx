import React, { useCallback, useEffect, useState } from 'react';
import {
  List,
  Datagrid,
  TextField,
  BooleanField,
  DateField,
  EditButton,
  SearchInput,
  SelectInput,
  FunctionField,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  DateInput,
  NumberField,
  useListContext,
} from 'react-admin';
import { Box, Chip, Tooltip, Typography } from '@mui/material';
import type { components } from '@/src/types/api/rss-sources.generated';

type RssSourceResponse = components['schemas']['RssSourceResponse'];

/** Extended type with F115 health fields */
interface RssSourceWithHealth extends RssSourceResponse {
  healthStatus?: string;
  lastFetchStatus?: string;
  lastFetchError?: string | null;
  lastFetchAt?: string | null;
  newArticlesLast24h?: number;
  failedFetchesLast24h?: number;
  successfulFetchesLast24h?: number;
}

/** Health summary response type */
interface HealthSummary {
  totalSources: number;
  activeSources: number;
  healthy: number;
  degraded: number;
  failing: number;
  stale: number;
  unknown: number;
  totalNewArticlesLast24h: number;
  totalFailedFetchesLast24h: number;
}

/**
 * Hook to fix horizontal overflow on parent containers
 * Ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    const layoutContent = document.querySelector('.RaLayout-content') as HTMLElement;
    const mainContent = document.querySelector('.RaLayout-contentWithSidebar') as HTMLElement;
    const listMain = document.querySelector('.RaList-main') as HTMLElement;
    const paper = listMain?.querySelector('.MuiPaper-root') as HTMLElement;

    if (layoutContent) {
      layoutContent.style.maxWidth = '100%';
      layoutContent.style.overflowX = 'hidden';
    }
    if (mainContent) {
      mainContent.style.maxWidth = '100vw';
      mainContent.style.overflowX = 'hidden';
    }
    if (listMain) {
      listMain.style.maxWidth = '100%';
      listMain.style.overflowX = 'auto';
    }
    if (paper) {
      paper.style.maxWidth = '100%';
    }

    return () => {
      if (layoutContent) {
        layoutContent.style.maxWidth = '';
        layoutContent.style.overflowX = '';
      }
      if (mainContent) {
        mainContent.style.maxWidth = '';
        mainContent.style.overflowX = '';
      }
      if (listMain) {
        listMain.style.maxWidth = '';
        listMain.style.overflowX = '';
      }
      if (paper) {
        paper.style.maxWidth = '';
      }
    };
  }, []);
};

/**
 * Hook to fetch health summary data
 */
const useHealthSummary = () => {
  const [summary, setSummary] = useState<HealthSummary | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchSummary = async () => {
      try {
        const sessionRes = await fetch('/api/auth/session');
        const session = await sessionRes.json();
        const token = session?.accessToken;

        const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
        const res = await fetch(`${apiUrl}/admin/rss-sources/health-summary`, {
          headers: {
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
          },
          credentials: 'include',
        });

        if (res.ok) {
          const data = await res.json();
          setSummary(data);
        }
      } catch (err) {
        console.error('Failed to fetch health summary:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchSummary();
  }, []);

  return { summary, loading };
};

/**
 * Format frequency from minutes to human-readable string
 */
const formatFrequency = (minutes: number): string => {
  if (minutes === 30) return 'Every 30 min';
  if (minutes === 60) return 'Hourly';
  if (minutes === 120) return 'Every 2 hours';
  if (minutes === 360) return 'Every 6 hours';
  if (minutes === 720) return 'Every 12 hours';
  if (minutes === 1440) return 'Daily';
  return `${minutes} min`;
};

/**
 * Calculate date for quick filters
 */
const getQuickFilterDate = (minutes: number): string => {
  const date = new Date();
  date.setMinutes(date.getMinutes() - minutes);
  return date.toISOString();
};

/**
 * Health status color mapping
 */
const healthColors: Record<string, { bg: string; text: string }> = {
  healthy: { bg: '#e8f5e9', text: '#2e7d32' },
  degraded: { bg: '#fff3e0', text: '#e65100' },
  failing: { bg: '#ffebee', text: '#c62828' },
  stale: { bg: '#f5f5f5', text: '#757575' },
  unknown: { bg: '#eceff1', text: '#90a4ae' },
};

/**
 * Enhanced filters with health status filter (F115)
 */
const RSSSourceFilters = [
  <SearchInput
    key="search"
    source="q"
    alwaysOn
    placeholder="Search by name or URL..."
    sx={{ minWidth: 280 }}
  />,
  <SelectInput
    key="healthStatus"
    source="healthStatus"
    label="Health"
    emptyText="All Health"
    choices={[
      { id: 'healthy', name: 'Healthy' },
      { id: 'degraded', name: 'Degraded' },
      { id: 'failing', name: 'Failing' },
      { id: 'stale', name: 'Stale' },
      { id: 'unknown', name: 'Unknown' },
    ]}
    sx={{ minWidth: 130 }}
  />,
  <SelectInput
    key="category"
    source="category"
    label="Category"
    emptyText="All Categories"
    choices={[
      { id: 'Technology', name: 'Technology' },
      { id: 'Business', name: 'Business' },
      { id: 'Science', name: 'Science' },
      { id: 'Health', name: 'Health' },
      { id: 'Politics', name: 'Politics' },
      { id: 'Entertainment', name: 'Entertainment' },
      { id: 'Sports', name: 'Sports' },
      { id: 'Other', name: 'Other' },
    ]}
    sx={{ minWidth: 150 }}
  />,
  <SelectInput
    key="isActive"
    source="isActive"
    label="Status"
    emptyText="All Status"
    choices={[
      { id: 'true', name: 'Active' },
      { id: 'false', name: 'Inactive' },
    ]}
    sx={{ minWidth: 120 }}
  />,
  <SelectInput
    key="fetchIntervalMinutes"
    source="fetchIntervalMinutes"
    label="Fetch Frequency"
    emptyText="All Frequencies"
    choices={[
      { id: 30, name: 'Every 30 minutes' },
      { id: 60, name: 'Hourly' },
      { id: 120, name: 'Every 2 hours' },
      { id: 360, name: 'Every 6 hours' },
      { id: 720, name: 'Every 12 hours' },
      { id: 1440, name: 'Daily' },
    ]}
    sx={{ minWidth: 160 }}
  />,
  <SelectInput
    key="lastFetchedQuick"
    source="lastFetchedAfter"
    label="Last Fetched"
    emptyText="Any Time"
    choices={[
      { id: getQuickFilterDate(10), name: 'Last 10 minutes' },
      { id: getQuickFilterDate(30), name: 'Last 30 minutes' },
      { id: getQuickFilterDate(60), name: 'Last 1 hour' },
      { id: getQuickFilterDate(1440), name: 'Last 24 hours' },
    ]}
    sx={{ minWidth: 160 }}
  />,
  <DateInput
    key="lastFetchedFrom"
    source="lastFetchedFrom"
    label="Fetched After"
  />,
  <DateInput
    key="lastFetchedTo"
    source="lastFetchedTo"
    label="Fetched Before"
  />,
];

/**
 * Actions toolbar with Create, Filter, and Export buttons
 */
const RSSSourceListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton label="Add RSS Source" />
    <ExportButton />
  </TopToolbar>
);

/** All toggleable health statuses */
const HEALTH_STATUSES = ['healthy', 'degraded', 'failing', 'stale'] as const;

/**
 * Health summary stats bar with toggleable filter cards (F115)
 */
const HealthSummaryBar: React.FC = () => {
  const { summary, loading } = useHealthSummary();
  const { filterValues, setFilters, displayedFilters } = useListContext();

  // Track selected health statuses (default: all selected)
  const [selectedStatuses, setSelectedStatuses] = useState<Set<string>>(
    new Set(HEALTH_STATUSES),
  );
  // Track active filter independently
  const [activeSelected, setActiveSelected] = useState(true);

  // Sync from URL filters on mount
  useEffect(() => {
    if (filterValues.healthStatus) {
      const fromUrl = new Set(
        (filterValues.healthStatus as string).split(',').map((s: string) => s.trim()),
      );
      setSelectedStatuses(fromUrl);
    }
    if (filterValues.isActive === 'false') {
      setActiveSelected(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const applyHealthFilter = useCallback(
    (newSelected: Set<string>) => {
      const allSelected = HEALTH_STATUSES.every((s) => newSelected.has(s));
      const newFilters = { ...filterValues };

      if (allSelected || newSelected.size === 0) {
        delete newFilters.healthStatus;
      } else {
        newFilters.healthStatus = Array.from(newSelected).join(',');
      }

      setFilters(newFilters, displayedFilters);
    },
    [filterValues, setFilters, displayedFilters],
  );

  const toggleHealthStatus = useCallback(
    (status: string) => {
      setSelectedStatuses((prev) => {
        const next = new Set(prev);
        if (next.has(status)) {
          next.delete(status);
        } else {
          next.add(status);
        }
        applyHealthFilter(next);
        return next;
      });
    },
    [applyHealthFilter],
  );

  const toggleActive = useCallback(() => {
    setActiveSelected((prev) => {
      const next = !prev;
      const newFilters = { ...filterValues };
      if (!next) {
        // Show only inactive when deselected
        newFilters.isActive = 'false';
      } else {
        delete newFilters.isActive;
      }
      setFilters(newFilters, displayedFilters);
      return next;
    });
  }, [filterValues, setFilters, displayedFilters]);

  if (loading || !summary) return null;

  const healthStats: Array<{
    key: string;
    label: string;
    value: number;
    bg: string;
    text: string;
  }> = [
    { key: 'healthy', label: 'Healthy', value: summary.healthy, ...healthColors.healthy },
    { key: 'degraded', label: 'Degraded', value: summary.degraded, ...healthColors.degraded },
    { key: 'failing', label: 'Failing', value: summary.failing, ...healthColors.failing },
    { key: 'stale', label: 'Stale', value: summary.stale, ...healthColors.stale },
  ];

  return (
    <Box
      sx={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: 1.5,
        alignItems: 'center',
        px: 2,
        py: 1.5,
        mb: 1,
        borderRadius: 1,
        backgroundColor: 'background.paper',
        border: '1px solid',
        borderColor: 'divider',
      }}
    >
      <Chip
        label={`Active: ${summary.activeSources}`}
        size="small"
        onClick={toggleActive}
        sx={{
          backgroundColor: activeSelected ? '#e3f2fd' : '#f5f5f5',
          color: activeSelected ? '#1976d2' : '#bdbdbd',
          fontWeight: 600,
          fontSize: '0.75rem',
          cursor: 'pointer',
          opacity: activeSelected ? 1 : 0.5,
          transition: 'all 0.2s',
          '&:hover': { opacity: 0.8 },
        }}
      />
      {healthStats.map(({ key, label, value, bg, text }) => {
        const isSelected = selectedStatuses.has(key);
        return (
          <Chip
            key={key}
            label={`${label}: ${value}`}
            size="small"
            onClick={() => toggleHealthStatus(key)}
            sx={{
              backgroundColor: isSelected ? bg : '#f5f5f5',
              color: isSelected ? text : '#bdbdbd',
              fontWeight: 600,
              fontSize: '0.75rem',
              cursor: 'pointer',
              opacity: isSelected ? 1 : 0.5,
              transition: 'all 0.2s',
              '&:hover': { opacity: 0.8 },
            }}
          />
        );
      })}
      <Box sx={{ mx: 1, borderLeft: '1px solid', borderColor: 'divider', height: 20 }} />
      <Typography variant="body2" color="text.secondary">
        Articles (24h): <strong>{summary.totalNewArticlesLast24h}</strong>
      </Typography>
      <Typography variant="body2" color="text.secondary">
        Failed (24h): <strong style={{ color: summary.totalFailedFetchesLast24h > 0 ? '#c62828' : undefined }}>
          {summary.totalFailedFetchesLast24h}
        </strong>
      </Typography>
    </Box>
  );
};

/**
 * Scrollable table wrapper with refined styling
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      overflowX: 'auto',
      overflowY: 'auto',
      maxHeight: 'calc(100vh - 320px)',
      '& table': {
        minWidth: 1400,
      },
      '& .MuiTableCell-root': {
        padding: '14px 16px',
        whiteSpace: 'nowrap',
        borderBottom: '1px solid',
        borderBottomColor: 'divider',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
        position: 'sticky',
        top: 0,
        zIndex: 1,
      },
      // Name column - wider and can wrap
      '& td.column-name, & th.column-name': {
        minWidth: 180,
        maxWidth: 250,
        whiteSpace: 'normal',
        wordBreak: 'break-word',
      },
      // Feed URL column
      '& td.column-feedUrl, & th.column-feedUrl': {
        minWidth: 240,
        maxWidth: 350,
        whiteSpace: 'nowrap',
        overflow: 'hidden',
        textOverflow: 'ellipsis',
      },
      // Category column
      '& td.column-category, & th.column-category': {
        minWidth: 110,
      },
      // Active column
      '& td.column-isActive, & th.column-isActive': {
        minWidth: 70,
        textAlign: 'center',
      },
      // Frequency column
      '& td.column-fetchIntervalMinutes, & th.column-fetchIntervalMinutes': {
        minWidth: 120,
      },
      // Health column
      '& td.column-healthStatus, & th.column-healthStatus': {
        minWidth: 90,
      },
      // Last Error column
      '& td.column-lastFetchError, & th.column-lastFetchError': {
        minWidth: 140,
        maxWidth: 220,
      },
      // Articles & Fails columns
      '& td.column-newArticlesLast24h, & th.column-newArticlesLast24h': {
        minWidth: 80,
        textAlign: 'center',
      },
      '& td.column-failedFetchesLast24h, & th.column-failedFetchesLast24h': {
        minWidth: 80,
        textAlign: 'center',
      },
      // Last Fetched column
      '& td.column-lastFetchedAt, & th.column-lastFetchedAt': {
        minWidth: 160,
      },
      // Edit button column
      '& td:last-child, & th:last-child': {
        minWidth: 80,
        textAlign: 'center',
      },
      // Hover effect on rows
      '& .MuiTableRow-root:hover': {
        backgroundColor: 'action.hover',
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Category chip with color coding
 */
const CategoryChip: React.FC<{ category: string | null | undefined }> = ({ category }) => {
  if (!category) return <Typography variant="body2" color="text.secondary">-</Typography>;

  const colors: Record<string, { bg: string; text: string }> = {
    'Technology': { bg: '#e3f2fd', text: '#1565c0' },
    'Business': { bg: '#fff3e0', text: '#e65100' },
    'Science': { bg: '#e8f5e9', text: '#2e7d32' },
    'Health': { bg: '#fce4ec', text: '#c2185b' },
    'Politics': { bg: '#f3e5f5', text: '#7b1fa2' },
    'Entertainment': { bg: '#fff8e1', text: '#f9a825' },
    'Sports': { bg: '#e0f7fa', text: '#00838f' },
    'Other': { bg: '#f5f5f5', text: '#616161' },
  };

  const colorScheme = colors[category] || colors['Other'];

  return (
    <Chip
      label={category}
      size="small"
      sx={{
        backgroundColor: colorScheme.bg,
        color: colorScheme.text,
        fontWeight: 500,
        fontSize: '0.75rem',
        height: 24,
      }}
    />
  );
};

/**
 * Health status chip with color coding (F115)
 */
const HealthChip: React.FC<{ status?: string }> = ({ status }) => {
  if (!status) return <Typography variant="body2" color="text.secondary">-</Typography>;

  const colorScheme = healthColors[status] || healthColors.unknown;
  const labels: Record<string, string> = {
    healthy: 'Healthy',
    degraded: 'Degraded',
    failing: 'Failing',
    stale: 'Stale',
    unknown: 'Unknown',
  };

  return (
    <Chip
      label={labels[status] || status}
      size="small"
      sx={{
        backgroundColor: colorScheme.bg,
        color: colorScheme.text,
        fontWeight: 600,
        fontSize: '0.7rem',
        height: 22,
      }}
    />
  );
};

/**
 * Frequency display with visual indicator
 */
const FrequencyField: React.FC<{ record?: RssSourceResponse }> = ({ record }) => {
  if (!record) return null;

  const minutes = record.fetchIntervalMinutes;
  const label = formatFrequency(minutes);

  // Color based on frequency - more frequent = more vibrant
  const getColor = (mins: number): string => {
    if (mins <= 60) return '#4caf50';      // Hourly or less - green
    if (mins <= 360) return '#2196f3';     // Up to 6 hours - blue
    if (mins <= 720) return '#ff9800';     // Up to 12 hours - orange
    return '#9e9e9e';                      // Daily - grey
  };

  return (
    <Box
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 1,
      }}
    >
      <Box
        sx={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          backgroundColor: getColor(minutes),
        }}
      />
      <Typography variant="body2">{label}</Typography>
    </Box>
  );
};

/**
 * Main RSS Source list component with health dashboard (F115)
 */
export const RSSSourceList: React.FC = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={RSSSourceFilters}
      actions={<RSSSourceListActions />}
      sort={{ field: 'createdAt', order: 'DESC' }}
      perPage={25}
      title="RSS Sources"
    >
      <HealthSummaryBar />
      <ScrollableTableWrapper>
        <Datagrid
          rowClick="edit"
          bulkActionButtons={false}
        >
          <NumberField
            source="id"
            label="ID"
            sortable={true}
          />
          <TextField
            source="name"
            label="Name"
            sortable={true}
          />
          <FunctionField
            source="healthStatus"
            label="Health"
            sortable={true}
            render={(record: RssSourceWithHealth) => (
              <HealthChip status={record.healthStatus} />
            )}
          />
          <FunctionField
            source="category"
            label="Category"
            sortable={true}
            render={(record: RssSourceResponse) => <CategoryChip category={record.category} />}
          />
          <DateField
            source="lastFetchedAt"
            label="Last Fetched"
            showTime
            sortable={true}
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            }}
          />
          <FunctionField
            source="fetchIntervalMinutes"
            label="Frequency"
            sortable={true}
            render={(record: RssSourceResponse) => <FrequencyField record={record} />}
          />
          <FunctionField
            source="newArticlesLast24h"
            label="New"
            sortable={true}
            render={(record: RssSourceWithHealth) => {
              const count = record.newArticlesLast24h ?? 0;
              return (
                <Typography
                  variant="body2"
                  sx={{
                    color: count === 0 && record.healthStatus !== 'unknown' ? 'warning.main' : 'text.primary',
                    fontWeight: count > 0 ? 600 : 400,
                    textAlign: 'center',
                  }}
                >
                  {count}
                </Typography>
              );
            }}
          />
          <FunctionField
            source="failedFetchesLast24h"
            label="Fails"
            sortable={true}
            render={(record: RssSourceWithHealth) => {
              const count = record.failedFetchesLast24h ?? 0;
              return (
                <Typography
                  variant="body2"
                  sx={{
                    color: count > 0 ? 'error.main' : 'text.secondary',
                    fontWeight: count > 0 ? 600 : 400,
                    textAlign: 'center',
                  }}
                >
                  {count}
                </Typography>
              );
            }}
          />
          <FunctionField
            source="lastFetchError"
            label="Last Error"
            sortable={true}
            render={(record: RssSourceWithHealth) => {
              const error = record.lastFetchError;
              if (!error) return <Typography variant="body2" color="text.secondary">-</Typography>;

              const truncated = error.length > 40 ? error.substring(0, 40) + '...' : error;
              return (
                <Tooltip title={error} arrow>
                  <Typography
                    variant="body2"
                    sx={{
                      color: 'error.main',
                      fontSize: '0.75rem',
                      maxWidth: 200,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      cursor: 'help',
                    }}
                  >
                    {truncated}
                  </Typography>
                </Tooltip>
              );
            }}
          />
          <BooleanField
            source="isActive"
            label="Active"
            sortable={true}
          />
          <FunctionField
            source="feedUrl"
            label="Feed URL"
            sortable={true}
            render={(record: RssSourceResponse) => (
              <Typography
                variant="body2"
                component="a"
                href={record.feedUrl}
                target="_blank"
                rel="noopener noreferrer"
                sx={{
                  color: 'primary.main',
                  textDecoration: 'none',
                  '&:hover': {
                    textDecoration: 'underline',
                  },
                  maxWidth: 300,
                  display: 'block',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap',
                }}
                onClick={(e) => e.stopPropagation()}
              >
                {record.feedUrl}
              </Typography>
            )}
          />
          <EditButton />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
