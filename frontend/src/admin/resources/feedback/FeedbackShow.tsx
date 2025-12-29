/**
 * FeedbackShow Component (F080)
 *
 * Admin panel detail view for a single feedback submission.
 */

import {
  Show,
  SimpleShowLayout,
  TextField,
  DateField,
  EmailField,
  FunctionField,
  RichTextField,
  Labeled,
  EditButton,
  TopToolbar,
  NumberField,
} from 'react-admin';
import { Chip, Box, Typography, Divider } from '@mui/material';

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
 * Actions toolbar for show view
 */
const ShowActions = () => (
  <TopToolbar>
    <EditButton />
  </TopToolbar>
);

/**
 * FeedbackShow - Admin detail view for a feedback submission
 */
export const FeedbackShow = () => (
  <Show actions={<ShowActions />} title="Feedback Details">
    <SimpleShowLayout>
      {/* Header Section */}
      <Box sx={{ mb: 2 }}>
        <Typography variant="h6" gutterBottom>
          Submission Information
        </Typography>
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 2, mb: 2 }}>
        <Labeled label="ID">
          <NumberField source="feedbackId" />
        </Labeled>
        <Labeled label="Type">
          <FunctionField
            render={(record: { feedbackType?: string }) => (
              <Chip
                label={typeLabels[record?.feedbackType || ''] || record?.feedbackType || 'Unknown'}
                size="small"
                variant="outlined"
              />
            )}
          />
        </Labeled>
        <Labeled label="Status">
          <FunctionField
            render={(record: { status?: FeedbackStatus }) => (
              <Chip
                label={statusLabels[record?.status as FeedbackStatus] || record?.status || 'Unknown'}
                color={statusColors[record?.status as FeedbackStatus] || 'default'}
                size="small"
              />
            )}
          />
        </Labeled>
        <Labeled label="Email">
          <EmailField source="email" />
        </Labeled>
      </Box>

      <Divider sx={{ my: 2 }} />

      {/* Content Section */}
      <Box sx={{ mb: 2 }}>
        <Typography variant="h6" gutterBottom>
          Content
        </Typography>
      </Box>

      <Labeled label="Subject" fullWidth>
        <TextField source="subject" emptyText="(No subject)" />
      </Labeled>

      <Labeled label="Message" fullWidth>
        <RichTextField source="message" />
      </Labeled>

      <Labeled label="Product Interest" fullWidth>
        <TextField source="productInterest" emptyText="(None)" />
      </Labeled>

      <Divider sx={{ my: 2 }} />

      {/* Admin Section */}
      <Box sx={{ mb: 2 }}>
        <Typography variant="h6" gutterBottom>
          Admin Notes
        </Typography>
      </Box>

      <Labeled label="Notes" fullWidth>
        <RichTextField source="adminNotes" emptyText="(No notes)" />
      </Labeled>

      <Divider sx={{ my: 2 }} />

      {/* Metadata Section */}
      <Box sx={{ mb: 2 }}>
        <Typography variant="h6" gutterBottom>
          Metadata
        </Typography>
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 2 }}>
        <Labeled label="User ID">
          <TextField source="userId" emptyText="Anonymous" />
        </Labeled>
        <Labeled label="Source Page">
          <TextField source="sourcePage" emptyText="(Unknown)" />
        </Labeled>
        <Labeled label="IP Address">
          <TextField source="ipAddress" />
        </Labeled>
        <Labeled label="User Agent">
          <FunctionField
            render={(record: { userAgent?: string | null }) => (
              <span style={{ wordBreak: 'break-all', fontSize: '0.85em' }}>
                {record?.userAgent || '(Unknown)'}
              </span>
            )}
          />
        </Labeled>
        <Labeled label="Created">
          <DateField source="createdDate" showTime />
        </Labeled>
        <Labeled label="Updated">
          <DateField source="updatedDate" showTime />
        </Labeled>
      </Box>
    </SimpleShowLayout>
  </Show>
);
