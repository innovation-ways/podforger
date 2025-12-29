/**
 * FeedbackEdit Component (F080)
 *
 * Admin panel edit view for updating feedback status and notes.
 */

import {
  Edit,
  SimpleForm,
  SelectInput,
  TextInput,
  TextField,
  DateField,
  EmailField,
  Labeled,
  TopToolbar,
  ShowButton,
  ListButton,
  NumberField,
} from 'react-admin';
import { Box, Typography, Divider } from '@mui/material';

/**
 * Actions toolbar for edit view
 */
const EditActions = () => (
  <TopToolbar>
    <ShowButton />
    <ListButton />
  </TopToolbar>
);

/**
 * FeedbackEdit - Admin edit view for a feedback submission
 *
 * Only allows editing status and admin_notes.
 * Other fields are read-only.
 */
export const FeedbackEdit = () => (
  <Edit actions={<EditActions />} title="Edit Feedback">
    <SimpleForm>
      {/* Read-only Information */}
      <Box sx={{ mb: 3, width: '100%' }}>
        <Typography variant="h6" gutterBottom>
          Submission Details (Read-only)
        </Typography>

        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 2 }}>
          <Labeled label="ID">
            <NumberField source="feedbackId" />
          </Labeled>
          <Labeled label="Type">
            <TextField source="feedbackType" emptyText="Unknown" />
          </Labeled>
          <Labeled label="Email">
            <EmailField source="email" />
          </Labeled>
          <Labeled label="Created">
            <DateField source="createdDate" showTime />
          </Labeled>
        </Box>

        <Box sx={{ mt: 2 }}>
          <Labeled label="Subject" fullWidth>
            <TextField source="subject" emptyText="(No subject)" />
          </Labeled>
          <Labeled label="Message" fullWidth>
            <TextField source="message" component="pre" sx={{ whiteSpace: 'pre-wrap' }} />
          </Labeled>
        </Box>
      </Box>

      <Divider sx={{ my: 3 }} />

      {/* Editable Fields */}
      <Box sx={{ width: '100%' }}>
        <Typography variant="h6" gutterBottom>
          Admin Actions
        </Typography>

        <SelectInput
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
          fullWidth
        />

        <TextInput
          source="adminNotes"
          label="Admin Notes"
          multiline
          rows={4}
          fullWidth
          helperText="Internal notes about this submission. Not visible to the user."
        />
      </Box>
    </SimpleForm>
  </Edit>
);
