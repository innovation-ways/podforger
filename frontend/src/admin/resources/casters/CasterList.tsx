/**
 * CasterList - Admin Casters List View
 * ✅ UPDATED: Enhanced with scrollable table, sorting, filtering
 * Contract: api-contracts/v1/casters-api.yaml
 */

import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  ChipField,
  EditButton,
  SearchInput,
  SelectInput,
  TextInput,
  TopToolbar,
  CreateButton,
  ExportButton,
  FilterButton,
  BooleanField,
  DateField,
  FunctionField,
} from 'react-admin';
import { Box } from '@mui/material';
import { VoicePreviewField } from './VoicePreviewField';

/**
 * Hook to fix horizontal overflow on parent containers
 * This ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    // Use a small delay to ensure DOM is fully rendered
    const applyOverflowFixes = () => {
      // Target all potential overflow sources
      const selectors = [
        '.RaLayout-content',
        '.RaLayout-contentWithSidebar',
        '.RaLayout-root',
        '.MuiBox-root',
        'main',
        '#main-content',
      ];

      selectors.forEach(selector => {
        const elements = document.querySelectorAll(selector) as NodeListOf<HTMLElement>;
        elements.forEach(el => {
          // Don't affect our ScrollableTableWrapper
          if (!el.closest('[data-scrollable-table]')) {
            el.style.overflowX = 'hidden';
            el.style.maxWidth = '100%';
          }
        });
      });

      // Also target html and body to prevent page-level scroll
      document.documentElement.style.overflowX = 'hidden';
      document.body.style.overflowX = 'hidden';
    };

    // Apply immediately and after a short delay for dynamic content
    applyOverflowFixes();
    const timeoutId = setTimeout(applyOverflowFixes, 100);

    // Cleanup on unmount
    return () => {
      clearTimeout(timeoutId);
      document.documentElement.style.overflowX = '';
      document.body.style.overflowX = '';
    };
  }, []);
};

/**
 * Filters for caster list - all fields are filterable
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
    key="voiceFilename"
    source="voiceFilename"
    label="Voice File"
  />,
  <TextInput
    key="languageCode"
    source="languageCode"
    label="Language"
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
 * Scrollable table wrapper component
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    data-scrollable-table="true"
    sx={{
      width: '100%',
      maxWidth: '100%',
      overflowX: 'auto',
      overflowY: 'visible',
      // Ensure table inside uses minimum width
      '& table': {
        minWidth: 1000,
      },
      '& .MuiTableCell-root': {
        padding: '12px 16px',
        whiteSpace: 'nowrap',
      },
      '& .MuiTableCell-head': {
        fontWeight: 600,
        backgroundColor: 'background.paper',
      },
      // Name column can wrap and has larger width
      '& .column-casterName .MuiTableCell-root, & td.column-casterName': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 180,
        maxWidth: 250,
      },
      // Bio column can wrap
      '& .column-casterBio .MuiTableCell-root, & td.column-casterBio': {
        whiteSpace: 'normal',
        wordBreak: 'break-word',
        minWidth: 200,
        maxWidth: 300,
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Main caster list component with enhanced table
 */
export const CasterList: React.FC = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={CasterFilters}
      actions={<CasterListActions />}
      sort={{ field: 'casterName', order: 'ASC' }}
      perPage={25}
      title="Casters"
    >
      <ScrollableTableWrapper>
        <Datagrid rowClick="edit">
          <TextField
            source="casterName"
            label="Name"
            sortable={true}
          />
          <FunctionField
            source="casterBio"
            label="Biography"
            sortable={false}
            render={(record: any) => {
              const bio = record?.casterBio || '';
              // Truncate long bios
              return bio.length > 80 ? `${bio.substring(0, 80)}...` : bio;
            }}
          />
          <TextField
            source="voiceFilename"
            label="Voice File"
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
          <VoicePreviewField
            source="voiceFilename"
            label="Voice Preview"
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
            }}
          />
          <EditButton />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
