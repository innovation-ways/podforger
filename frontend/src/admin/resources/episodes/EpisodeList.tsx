/**
 * Episodes List - Enhanced with scrollable table, episode detail popup,
 * user info, schedule frequency, and comprehensive filtering/sorting.
 */

import React, { useEffect, useState } from "react";
import {
  List,
  Datagrid,
  TextField,
  DateField,
  FunctionField,
  SelectInput,
  ReferenceInput,
  BulkDeleteButton,
  TopToolbar,
  CreateButton,
  ExportButton,
  EditButton,
  FilterButton,
  TextInput,
  NumberInput,
  NumberField,
  useRecordContext,
  useGetOne,
} from "react-admin";
import {
  Chip,
  Box,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Typography,
  Grid,
  IconButton,
  Divider,
} from "@mui/material";
import CloseIcon from "@mui/icons-material/Close";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";

const STATUS_COLORS: Record<string, any> = {
  pending: "default",
  generating_content: "info",
  generating_topics: "info",
  writing_script: "info",
  generating_audio: "info",
  processing_audio: "info",
  concatenating_audio: "info",
  completed: "success",
  failed: "error",
  cancelled: "warning",
  archived: "default",
};

const STATUS_LABELS: Record<string, string> = {
  pending: "Pending",
  generating_content: "Generating Content",
  generating_topics: "Generating Topics",
  writing_script: "Writing Script",
  generating_audio: "Generating Audio",
  processing_audio: "Processing Audio",
  concatenating_audio: "Concatenating Audio",
  completed: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
  archived: "Archived",
};

const FREQUENCY_COLORS: Record<string, string> = {
  Daily: "#4caf50",
  Weekly: "#2196f3",
  Monthly: "#9c27b0",
  Multiple: "#ff9800",
  "N/A": "#9e9e9e",
};

/**
 * Hook to fix horizontal overflow on parent containers
 * This ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    // Apply overflow fixes to parent containers
    const layoutContent = document.querySelector(
      ".RaLayout-content"
    ) as HTMLElement;
    const mainContent = document.querySelector(
      ".RaLayout-contentWithSidebar"
    ) as HTMLElement;
    const listMain = document.querySelector(".RaList-main") as HTMLElement;
    const paper = listMain?.querySelector(".MuiPaper-root") as HTMLElement;

    if (layoutContent) {
      layoutContent.style.maxWidth = "100%";
      layoutContent.style.overflowX = "hidden";
    }
    if (mainContent) {
      mainContent.style.maxWidth = "100vw";
      mainContent.style.overflowX = "hidden";
    }
    // Constrain the list main container to enable table scrolling
    if (listMain) {
      listMain.style.maxWidth = "100%";
      listMain.style.overflowX = "auto";
    }
    if (paper) {
      paper.style.maxWidth = "100%";
    }

    // Cleanup on unmount
    return () => {
      if (layoutContent) {
        layoutContent.style.maxWidth = "";
        layoutContent.style.overflowX = "";
      }
      if (mainContent) {
        mainContent.style.maxWidth = "";
        mainContent.style.overflowX = "";
      }
      if (listMain) {
        listMain.style.maxWidth = "";
        listMain.style.overflowX = "";
      }
      if (paper) {
        paper.style.maxWidth = "";
      }
    };
  }, []);
};

/**
 * Scrollable table wrapper component
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => (
  <Box
    sx={{
      width: "100%",
      overflowX: "auto",
      overflowY: "auto",
      maxHeight: "calc(100vh - 280px)",
      // Ensure table inside uses minimum width
      "& table": {
        minWidth: 1600,
      },
      "& .MuiTableCell-root": {
        padding: "12px 16px",
        whiteSpace: "nowrap",
      },
      "& .MuiTableCell-head": {
        fontWeight: 600,
        backgroundColor: "background.paper",
        position: "sticky",
        top: 0,
        zIndex: 1,
      },
      // Title column can wrap
      "& .column-title .MuiTableCell-root, & td.column-title": {
        whiteSpace: "normal",
        wordBreak: "break-word",
        minWidth: 280,
        maxWidth: 400,
      },
    }}
  >
    {children}
  </Box>
);

/**
 * Episode filters - all fields are filterable
 */
const EpisodeFilters = [
  <ReferenceInput
    key="podcastId"
    source="podcastId"
    reference="podcasts"
    alwaysOn
  >
    <SelectInput optionText="title" label="Podcast" />
  </ReferenceInput>,
  <SelectInput
    key="status"
    source="status"
    label="Status"
    alwaysOn
    choices={Object.entries(STATUS_LABELS).map(([value, label]) => ({
      id: value,
      name: label,
    }))}
  />,
  <SelectInput
    key="scheduleFrequency"
    source="scheduleFrequency"
    label="Frequency"
    choices={[
      { id: "Daily", name: "Daily" },
      { id: "Weekly", name: "Weekly" },
      { id: "Monthly", name: "Monthly" },
      { id: "Multiple", name: "Multiple" },
      { id: "N/A", name: "No Schedule" },
    ]}
  />,
  <NumberInput key="userId" source="userId" label="User ID" />,
  <TextInput key="userEmail" source="userEmail" label="User Email" />,
];

const StatusBadge = ({ record }: { record?: any }) => {
  if (!record) return null;
  const status = record.status;
  const color = STATUS_COLORS[status] || "default";
  const label = STATUS_LABELS[status] || status;
  return <Chip label={label} color={color} size="small" />;
};

const FrequencyField = ({ record }: { record?: any }) => {
  if (!record) return null;
  const frequency = record.scheduleFrequency || "N/A";
  const color = FREQUENCY_COLORS[frequency] || "inherit";
  return (
    <Box
      component="span"
      sx={{
        color: color,
        fontWeight: frequency !== "N/A" ? 500 : 400,
      }}
    >
      {frequency}
    </Box>
  );
};

/**
 * Episode Detail Dialog - elegant popup for episode details
 */
interface EpisodeDetailDialogProps {
  open: boolean;
  episodeId: number | null;
  onClose: () => void;
}

const EpisodeDetailDialog: React.FC<EpisodeDetailDialogProps> = ({
  open,
  episodeId,
  onClose,
}) => {
  const { data: episode, isLoading } = useGetOne(
    "episodes",
    { id: episodeId ?? 0 },
    { enabled: open && episodeId !== null }
  );

  if (!open) return null;

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          bgcolor: "background.paper",
          borderRadius: 2,
        },
      }}
    >
      <DialogTitle
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderBottom: 1,
          borderColor: "divider",
          pb: 2,
        }}
      >
        <Box>
          <Typography variant="h6" component="span">
            Episode Details
          </Typography>
          {episode && (
            <Typography
              variant="subtitle2"
              color="text.secondary"
              sx={{ mt: 0.5 }}
            >
              Episode #{episode.episodeNumber} - ID: {episode.id}
            </Typography>
          )}
        </Box>
        <IconButton onClick={onClose} size="small">
          <CloseIcon />
        </IconButton>
      </DialogTitle>
      <DialogContent sx={{ pt: 3 }}>
        {isLoading ? (
          <Box sx={{ textAlign: "center", py: 4 }}>Loading...</Box>
        ) : episode ? (
          <Grid container spacing={3}>
            <Grid size={12}>
              <Typography variant="subtitle2" color="text.secondary">
                Title
              </Typography>
              <Typography variant="body1" sx={{ mt: 0.5, fontWeight: 500 }}>
                {episode.title || "No title"}
              </Typography>
            </Grid>

            <Grid size={12}>
              <Divider />
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Status
              </Typography>
              <Box sx={{ mt: 1 }}>
                <StatusBadge record={episode} />
              </Box>
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Duration
              </Typography>
              <Typography variant="body1" sx={{ mt: 0.5 }}>
                {episode.durationSeconds
                  ? `${Math.floor(episode.durationSeconds / 60)}:${(
                      episode.durationSeconds % 60
                    )
                      .toString()
                      .padStart(2, "0")}`
                  : "N/A"}
              </Typography>
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Podcast ID
              </Typography>
              <Typography variant="body1" sx={{ mt: 0.5 }}>
                {episode.podcastId}
              </Typography>
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                File Size
              </Typography>
              <Typography variant="body1" sx={{ mt: 0.5 }}>
                {episode.fileSizeBytes
                  ? `${(episode.fileSizeBytes / (1024 * 1024)).toFixed(2)} MB`
                  : "N/A"}
              </Typography>
            </Grid>

            <Grid size={12}>
              <Divider />
            </Grid>

            <Grid size={{ xs: 12, md: 6 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Description
              </Typography>
              <Typography
                variant="body2"
                sx={{ mt: 0.5, color: "text.secondary" }}
              >
                {episode.description || "No description available"}
              </Typography>
            </Grid>

            <Grid size={{ xs: 12, md: 6 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Audio File
              </Typography>
              <Typography
                variant="body2"
                sx={{
                  mt: 0.5,
                  color: "text.secondary",
                  wordBreak: "break-all",
                }}
              >
                {episode.audioFilePath || "No audio file"}
              </Typography>
            </Grid>

            <Grid size={12}>
              <Divider />
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Created
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>
                {episode.createdAt
                  ? new Date(episode.createdAt).toLocaleString()
                  : "N/A"}
              </Typography>
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Updated
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>
                {episode.updatedAt
                  ? new Date(episode.updatedAt).toLocaleString()
                  : "N/A"}
              </Typography>
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Completed
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>
                {episode.completedAt
                  ? new Date(episode.completedAt).toLocaleString()
                  : "N/A"}
              </Typography>
            </Grid>

            <Grid size={{ xs: 6, md: 3 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Published
              </Typography>
              <Typography variant="body2" sx={{ mt: 0.5 }}>
                {episode.publishedAt
                  ? new Date(episode.publishedAt).toLocaleString()
                  : "N/A"}
              </Typography>
            </Grid>
          </Grid>
        ) : (
          <Box sx={{ textAlign: "center", py: 4 }}>Episode not found</Box>
        )}
      </DialogContent>
      <DialogActions sx={{ borderTop: 1, borderColor: "divider", px: 3, py: 2 }}>
        <Button onClick={onClose} color="inherit">
          Close
        </Button>
        {episode && (
          <Button
            href={`#/episodes/${episode.id}`}
            variant="contained"
            color="primary"
            startIcon={<PlayArrowIcon />}
          >
            View Full Details
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
};

/**
 * Actions toolbar for list view
 */
const ListActions = () => (
  <TopToolbar>
    <FilterButton />
    <CreateButton label="Create Episode" />
    <ExportButton />
  </TopToolbar>
);

/**
 * Row click button component to show episode details
 */
const ShowDetailsButton = () => {
  const record = useRecordContext();
  const [open, setOpen] = useState(false);

  if (!record) return null;

  return (
    <>
      <Button
        size="small"
        onClick={(e) => {
          e.stopPropagation();
          setOpen(true);
        }}
        sx={{ textTransform: "none" }}
      >
        Details
      </Button>
      <EpisodeDetailDialog
        open={open}
        episodeId={Number(record.id)}
        onClose={() => setOpen(false)}
      />
    </>
  );
};

/**
 * Main episode list component with enhanced table
 */
export const EpisodeList: React.FC = () => {
  // Fix layout overflow to enable table scrolling
  useFixLayoutOverflow();

  return (
    <List
      filters={EpisodeFilters}
      actions={<ListActions />}
      sort={{ field: "episodeNumber", order: "DESC" }}
      perPage={25}
      title="Episodes"
    >
      <ScrollableTableWrapper>
        <Datagrid rowClick={false} bulkActionButtons={<BulkDeleteButton />}>
          <NumberField source="id" label="ID" sortable={true} />
          <NumberField
            source="episodeNumber"
            label="Episode #"
            sortable={true}
          />
          <TextField source="title" label="Title" sortable={true} />
          <FunctionField
            label="Status"
            sortable={true}
            render={(record: any) => <StatusBadge record={record} />}
          />
          <FunctionField
            source="scheduleFrequency"
            label="Frequency"
            sortable={true}
            render={(record: any) => <FrequencyField record={record} />}
          />
          <FunctionField
            source="durationSeconds"
            label="Duration"
            sortable={true}
            render={(record: any) => {
              if (!record?.durationSeconds) return "N/A";
              const minutes = Math.floor(record.durationSeconds / 60);
              const seconds = record.durationSeconds % 60;
              return `${minutes}:${seconds.toString().padStart(2, "0")}`;
            }}
          />
          <NumberField source="userId" label="User ID" sortable={true} />
          <FunctionField
            source="userEmail"
            label="Email"
            sortable={true}
            render={(record: any) => record?.userEmail || "-"}
          />
          <DateField
            source="createdAt"
            label="Created"
            showTime
            sortable={true}
            options={{
              year: "numeric",
              month: "short",
              day: "numeric",
              hour: "2-digit",
              minute: "2-digit",
            }}
          />
          <DateField
            source="updatedAt"
            label="Updated"
            showTime
            sortable={true}
            options={{
              year: "numeric",
              month: "short",
              day: "numeric",
              hour: "2-digit",
              minute: "2-digit",
            }}
          />
          <EditButton />
          <ShowDetailsButton />
        </Datagrid>
      </ScrollableTableWrapper>
    </List>
  );
};
