/**
 * FeedbackList Component (F080)
 *
 * Admin panel list view for feedback submissions
 * with filters, sorting, and status chips.
 */

import React, { useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  EmailField,
  FunctionField,
  TextInput,
  SelectInput,
  DateInput,
  TopToolbar,
  FilterButton,
  ExportButton,
  NumberField,
} from 'react-admin';
import { Chip, Box } from '@mui/material';

type FeedbackStatus = 'new' | 'in_review' | 'responded' | 'resolved' | 'archived' | 'spam';

const statusColors: Record<FeedbackStatus, 'primary' | 'warning' | 'info' | 'success' | 'default' | 'error'> = {
  new: 'primary',
  in_review: 'warning',
  responded: 'info',
  resolved: 'success',
  archived: 'default',
  spam: 'error',
};

const statusLabels: Record<FeedbackStatus, string> = {
  new: 'New',
  in_review: 'In Review',
  responded: 'Responded',
  resolved: 'Resolved',
  archived: 'Archived',
  spam: 'Spam',
};

const typeLabels: Record<string, string> = {
  feedback: 'Feedback',
  issue: 'Issue',
  contact: 'Contact',
  newsletter: 'Newsletter',
  waitlist: 'Waitlist',
};

/**
 * Hook to fix horizontal overflow on parent containers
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
 * Scrollable table wrapper component
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Box
    sx={{
      width: '100%',
      maxHeight: 'calc(100vh - 280px)',
      overflowX: 'auto',
      overflowY: 'auto',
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
        position: 'sticky',
        top: 0,
        zIndex: 1,
      },
      // Message column should wrap
      '& .column-message .MuiTableCell-root, & td.column-message': {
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
 * Filters for feedback list
 */
const feedbackFilters = [
  <TextInput
    key="email"
    source="email"
    label="Email"
    alwaysOn
    resettable
  />,
  <SelectInput
    key="feedback_type"
    source="feedback_type"
    label="Type"
    choices={[
      { id: 'feedback', name: 'Feedback' },
      { id: 'issue', name: 'Issue' },
      { id: 'contact', name: 'Contact' },
      { id: 'newsletter', name: 'Newsletter' },
      { id: 'waitlist', name: 'Waitlist' },
    ]}
  />,
  <SelectInput
    key="status"
    source="status"
    label="Status"
    choices={[
      { id: 'new', name: 'New' },
      { id: 'in_review', name: 'In Review' },
      { id: 'responded', name: 'Responded' },
      { id: 'resolved', name: 'Resolved' },
      { id: 'archived', name: 'Archived' },
      { id: 'spam', name: 'Spam' },
    ]}
  />,
  <DateInput key="date_from" source="date_from" label="From" />,
  <DateInput key="date_to" source="date_to" label="To" />,
];

/**
 * Actions toolbar for list view
 */
const ListActions = () => (
  <TopToolbar>
    <FilterButton />
    <ExportButton />
  </TopToolbar>
);

/**
 * FeedbackList - Admin list view for feedback submissions
 */
export const FeedbackList: React.FC = () => {
  useFixLayoutOverflow();

  return (
    <List
      filters={feedbackFilters}
      sort={{ field: 'created_date', order: 'DESC' }}
      perPage={25}
      actions={<ListActions />}
      title="Feedback Submissions"
    >
      <ScrollableTableWrapper>
        <Datagrid rowClick="show">
          <NumberField source="feedbackId" label="ID" sortable />
          <EmailField source="email" sortable />
          <FunctionField
            label="Type"
            sortable
            sortBy="feedbackType"
            render={(record: { feedbackType?: string }) => (
              <Chip
                label={typeLabels[record?.feedbackType || ''] || record?.feedbackType || 'Unknown'}
                size="small"
                variant="outlined"
              />
            )}
          />
          <TextField source="subject" label="Subject" emptyText="-" sortable />
          <FunctionField
            source="message"
            label="Message"
            render={(record: { message?: string }) => {
              const msg = record?.message || '';
              return (
                <span title={msg}>
                  {msg.length > 50 ? `${msg.substring(0, 50)}...` : msg}
                </span>
              );
            }}
          />
          <FunctionField
            label="Status"
            sortable
            sortBy="status"
            render={(record: { status?: FeedbackStatus }) => (
              <Chip
                label={statusLabels[record?.status as FeedbackStatus] || record?.status || 'Unknown'}
                color={statusColors[record?.status as FeedbackStatus] || 'default'}
                size="small"
              />
            )}
          />
          <DateField
            source="createdDate"
            label="Created"
            showTime
            sortable
            options={{
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            }}
          />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
