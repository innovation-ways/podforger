/**
 * CasterList - Admin Casters List View
 * ✅ UPDATED: Enhanced with scrollable table, ID column first, streamlined columns
 * Contract: api-contracts/v1/casters-api.yaml
 *
 * F105: Added avatar thumbnail column
 */

import React, { useEffect, useState } from 'react';
import {
  List,
  Datagrid,
  TextField,
  ChipField,
  EditButton,
  SelectInput,
  TextInput,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BooleanField,
  DateField,
  NumberField,
  NumberInput,
  ShowButton,
  useRecordContext,
} from 'react-admin';
import { Box, Avatar } from '@mui/material';
import PersonIcon from '@mui/icons-material/Person';
import { getCasterImageUrl } from '@/lib/utils/caster-image';

/**
 * Hook to fix horizontal overflow on parent containers
 * This ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    // Apply overflow fixes to parent containers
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
    // Constrain the list main container to enable table scrolling
    if (listMain) {
      listMain.style.maxWidth = '100%';
      listMain.style.overflowX = 'auto';
    }
    if (paper) {
      paper.style.maxWidth = '100%';
    }

    // Cleanup on unmount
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
 * Filters for caster list - streamlined filter options
 */
const CasterFilters = [
  <TextInput
    key="q"
    source="q"
    label="Search"
    alwaysOn
    resettable
  />,
  <SelectInput
    key="role"
    source="role"
    label="Role"
    choices={[
      { id: 'host', name: 'Host' },
      { id: 'guest', name: 'Guest' },
    ]}
  />,
  <SelectInput
    key="isActive"
    source="isActive"
    label="Status"
    choices={[
      { id: 'true', name: 'Active' },
      { id: 'false', name: 'Inactive' },
    ]}
  />,
  <TextInput
    key="languageCode"
    source="languageCode"
    label="Language"
  />,
  <NumberInput
    key="casterId"
    source="casterId"
    label="Caster ID"
  />,
];

/**
 * Actions toolbar for list view
 */
const CasterListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton label="Create Caster" />
    <ExportButton />
  </TopToolbar>
);

/**
 * F105: Avatar field component for list view
 * Displays caster profile pic or default avatar
 */
const AvatarField: React.FC<{ label?: string }> = () => {
  const record = useRecordContext();
  const [imageError, setImageError] = useState(false);

  if (!record) return null;

  // F105: Get profile pic URL with fallback
  const avatarUrl = record.profilePic && !imageError
    ? getCasterImageUrl(record.profilePic)
    : null;

  return avatarUrl ? (
    <Avatar
      src={avatarUrl}
      alt={record.casterName}
      sx={{ width: 32, height: 32 }}
      imgProps={{
        onError: () => setImageError(true),
      }}
    />
  ) : (
    <Avatar sx={{ width: 32, height: 32, bgcolor: 'primary.main' }}>
      <PersonIcon sx={{ fontSize: 18 }} />
    </Avatar>
  );
};

/**
 * Scrollable table wrapper component - aligned with PodcastList design
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      overflowX: 'auto',
      overflowY: 'visible',
      // Ensure table inside uses minimum width for proper scrolling
      '& table': {
        minWidth: 900,
      },
      '& .MuiTableCell-root': {
        padding: '12px 16px',
        whiteSpace: 'nowrap',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
      },
      // Name column - wider and allows wrapping
      '& .column-casterName .MuiTableCell-root, & td.column-casterName': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 220,
        maxWidth: 320,
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Main caster list component with enhanced table
 * - ID column as first column
 * - Wider Name column
 * - Removed: Biography, Voice Preview, Voice File (available in details)
 */
export const CasterList: React.FC = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={CasterFilters}
      actions={<CasterListActions />}
      sort={{ field: 'casterId', order: 'DESC' }}
      perPage={25}
      title="Casters"
    >
      <ScrollableTableWrapper>
        <Datagrid rowClick="show">
          <NumberField
            source="casterId"
            label="ID"
            sortable={true}
          />
          {/* F105: Avatar thumbnail */}
          <AvatarField label="Avatar" />
          <TextField
            source="casterName"
            label="Name"
            sortable={true}
          />
          <ChipField
            source="role"
            label="Role"
            sortable={true}
          />
          <BooleanField
            source="isActive"
            label="Active"
            sortable={true}
          />
          <TextField
            source="languageCode"
            label="Language"
            sortable={true}
          />
          <DateField
            source="createdDate"
            label="Created"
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
          <ShowButton label="Details" />
          <EditButton />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
