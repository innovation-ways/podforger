import React, { useState, useEffect, useCallback } from "react";
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Box,
  Typography,
  IconButton,
  Button,
  Tabs,
  Tab,
  Alert,
  CircularProgress,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import CloseIcon from "@mui/icons-material/Close";
import { getSession } from "next-auth/react";
import { tokens } from "@/src/admin/theme";
import type { EpisodePerformanceData } from "../types";
import { formatGenerationDuration } from "../types";
import { PerformanceSummaryCards } from "./PerformanceSummaryCards";
import { TaskPipelineView } from "./TaskPipelineView";
import { SegmentBreakdownView } from "./SegmentBreakdownView";

export interface EpisodePerformanceDialogProps {
  open: boolean;
  episodeId: number | null;
  onClose: () => void;
}

export const EpisodePerformanceDialog: React.FC<
  EpisodePerformanceDialogProps
> = ({ open, episodeId, onClose }) => {
  const [data, setData] = useState<EpisodePerformanceData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tabIndex, setTabIndex] = useState(0);

  const fetchPerformanceData = useCallback(async () => {
    if (!episodeId) return;
    try {
      setLoading(true);
      setError(null);
      const session = await getSession();
      const response = await fetch(
        `/api/admin/episodes/${episodeId}/performance`,
        {
          headers: {
            Authorization: `Bearer ${(session as any)?.accessToken}`,
          },
          credentials: "include",
        }
      );
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      const json: EpisodePerformanceData = await response.json();
      setData(json);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }, [episodeId]);

  useEffect(() => {
    if (open && episodeId) {
      setTabIndex(0);
      fetchPerformanceData();
    }
    if (!open) {
      setData(null);
      setError(null);
    }
  }, [open, episodeId, fetchPerformanceData]);

  if (!open) return null;

  const failedTasks = data?.tasks.filter((t) => t.status === "failed") ?? [];

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="lg"
      fullWidth
      PaperProps={{
        sx: {
          bgcolor: tokens.slate[900],
          borderRadius: "16px",
          border: `1px solid ${tokens.slate[800]}`,
          maxHeight: "85vh",
        },
      }}
    >
      {/* Header */}
      <DialogTitle
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          p: "20px 24px",
          borderBottom: `1px solid ${tokens.slate[800]}`,
          background: `linear-gradient(180deg, ${alpha(
            tokens.slate[800],
            0.5
          )} 0%, transparent 100%)`,
        }}
      >
        <Box>
          <Typography
            sx={{
              fontFamily: "Sora, sans-serif",
              fontSize: "1.25rem",
              fontWeight: 600,
              color: tokens.slate[100],
              letterSpacing: "-0.01em",
            }}
          >
            Episode Performance
          </Typography>
          {data && (
            <Typography
              sx={{
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: "0.75rem",
                color: tokens.slate[400],
                mt: 0.5,
              }}
            >
              Episode #{data.episodeNumber} (ID: {data.episodeId}) &middot;{" "}
              {data.podcastTitle}
              {data.wallClockSecs != null &&
                ` \u00B7 ${formatGenerationDuration(data.wallClockSecs)}`}
            </Typography>
          )}
        </Box>
        <IconButton onClick={onClose} size="small" sx={{ color: tokens.slate[400] }}>
          <CloseIcon />
        </IconButton>
      </DialogTitle>

      {/* Content */}
      <DialogContent sx={{ p: 3, overflowY: "auto" }}>
        {loading && (
          <Box
            sx={{
              display: "flex",
              justifyContent: "center",
              alignItems: "center",
              py: 8,
            }}
          >
            <CircularProgress />
          </Box>
        )}

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            Failed to load performance data: {error}
          </Alert>
        )}

        {!loading && !error && data && (
          <>
            <PerformanceSummaryCards data={data} />

            {/* Failed task alerts */}
            {failedTasks.length > 0 &&
              failedTasks.map((task) => (
                <Alert
                  key={task.taskId}
                  severity="error"
                  sx={{ mb: 1.5 }}
                >
                  {task.errorMessage ||
                    `Task "${task.taskType}" failed without error message`}
                </Alert>
              ))}

            <Tabs
              value={tabIndex}
              onChange={(_, v) => setTabIndex(v)}
              sx={{
                borderBottom: `1px solid ${tokens.slate[800]}`,
                minHeight: 44,
                mb: 2,
                "& .MuiTab-root": {
                  textTransform: "none",
                  fontFamily: "Sora, sans-serif",
                  fontWeight: 500,
                  fontSize: "0.875rem",
                  minHeight: 44,
                  px: 2.5,
                  py: 1.5,
                },
                "& .Mui-selected": {
                  color: tokens.emerald[500],
                },
                "& .MuiTabs-indicator": {
                  height: 3,
                  borderRadius: "3px 3px 0 0",
                  bgcolor: tokens.emerald[500],
                },
              }}
            >
              <Tab label="Pipeline" />
              <Tab label="Segments" />
            </Tabs>

            {tabIndex === 0 && (
              <TaskPipelineView
                tasks={data.tasks}
                totalDurationSecs={data.totalTaskDurationSecs}
              />
            )}

            {tabIndex === 1 && (
              <SegmentBreakdownView segments={data.segments} />
            )}
          </>
        )}

        {!loading && !error && !data && (
          <Box sx={{ textAlign: "center", py: 4 }}>
            <Typography sx={{ color: tokens.slate[400] }}>
              No performance data available.
            </Typography>
          </Box>
        )}
      </DialogContent>

      {/* Footer */}
      <DialogActions
        sx={{
          borderTop: `1px solid ${tokens.slate[800]}`,
          px: 3,
          py: 1.5,
          justifyContent: "flex-end",
        }}
      >
        <Button onClick={onClose} color="inherit">
          Close
        </Button>
      </DialogActions>
    </Dialog>
  );
};
