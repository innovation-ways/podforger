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
          <TextField source="feedback_id" />
        </Labeled>
        <Labeled label="Type">
          <FunctionField
            render={(record: { feedback_type: string }) => (
              <Chip
                label={typeLabels[record.feedback_type] || record.feedback_type}
                size="small"
                variant="outlined"
              />
            )}
          />
        </Labeled>
        <Labeled label="Status">
          <FunctionField
            render={(record: { status: FeedbackStatus }) => (
              <Chip
                label={statusLabels[record.status] || record.status}
                color={statusColors[record.status] || 'default'}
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
        <TextField source="product_interest" emptyText="(None)" />
      </Labeled>

      <Divider sx={{ my: 2 }} />

      {/* Admin Section */}
      <Box sx={{ mb: 2 }}>
        <Typography variant="h6" gutterBottom>
          Admin Notes
        </Typography>
      </Box>

      <Labeled label="Notes" fullWidth>
        <RichTextField source="admin_notes" emptyText="(No notes)" />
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
          <TextField source="user_id" emptyText="Anonymous" />
        </Labeled>
        <Labeled label="Source Page">
          <TextField source="source_page" emptyText="(Unknown)" />
        </Labeled>
        <Labeled label="IP Address">
          <TextField source="ip_address" />
        </Labeled>
        <Labeled label="User Agent">
          <FunctionField
            render={(record: { user_agent: string | null }) => (
              <span style={{ wordBreak: 'break-all', fontSize: '0.85em' }}>
                {record.user_agent || '(Unknown)'}
              </span>
            )}
          />
        </Labeled>
        <Labeled label="Created">
          <DateField source="created_date" showTime />
        </Labeled>
        <Labeled label="Updated">
          <DateField source="updated_date" showTime />
        </Labeled>
      </Box>
    </SimpleShowLayout>
  </Show>
);
