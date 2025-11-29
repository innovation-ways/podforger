import React, { useEffect } from 'react';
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
} from 'react-admin';
import { Box, Chip, Typography } from '@mui/material';
import type { components } from '@/src/types/api/rss-sources.generated';

type RssSourceResponse = components['schemas']['RssSourceResponse'];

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
 * Enhanced filters with date range options for Last Fetched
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

/**
 * Scrollable table wrapper with refined styling
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      overflowX: 'auto',
      overflowY: 'auto',
      maxHeight: 'calc(100vh - 280px)',
      '& table': {
        minWidth: 1100,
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
        minWidth: 200,
        maxWidth: 280,
        whiteSpace: 'normal',
        wordBreak: 'break-word',
      },
      // Feed URL column
      '& td.column-feedUrl, & th.column-feedUrl': {
        minWidth: 280,
        maxWidth: 400,
        whiteSpace: 'nowrap',
        overflow: 'hidden',
        textOverflow: 'ellipsis',
      },
      // Category column
      '& td.column-category, & th.column-category': {
        minWidth: 120,
      },
      // Active column
      '& td.column-isActive, & th.column-isActive': {
        minWidth: 80,
        textAlign: 'center',
      },
      // Frequency column
      '& td.column-fetchIntervalMinutes, & th.column-fetchIntervalMinutes': {
        minWidth: 130,
      },
      // Last Fetched column
      '& td.column-lastFetchedAt, & th.column-lastFetchedAt': {
        minWidth: 180,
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
 * Main RSS Source list component with enhanced table design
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
                  maxWidth: 350,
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
          <FunctionField
            source="category"
            label="Category"
            sortable={true}
            render={(record: RssSourceResponse) => <CategoryChip category={record.category} />}
          />
          <BooleanField
            source="isActive"
            label="Active"
            sortable={true}
          />
          <FunctionField
            source="fetchIntervalMinutes"
            label="Frequency"
            sortable={true}
            render={(record: RssSourceResponse) => <FrequencyField record={record} />}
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
          <EditButton />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
