import React from "react";
import { Box, Typography, Chip } from "@mui/material";
import { alpha } from "@mui/material/styles";
import TimerIcon from "@mui/icons-material/Timer";
import SpeedIcon from "@mui/icons-material/Speed";
import SegmentIcon from "@mui/icons-material/ViewTimeline";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ErrorIcon from "@mui/icons-material/Error";
import { tokens } from "@/src/admin/theme";
import type { EpisodePerformanceData } from "../types";
import { formatGenerationDuration, TASK_LABELS } from "../types";

interface PerformanceSummaryCardsProps {
  data: EpisodePerformanceData;
}

const cardSx = (borderColor: string) => ({
  bgcolor: tokens.slate[800],
  borderRadius: "8px",
  p: 2,
  borderLeft: `3px solid ${borderColor}`,
});

const labelSx = {
  fontFamily: '"JetBrains Mono", monospace',
  fontSize: "0.7rem",
  letterSpacing: "0.1em",
  textTransform: "uppercase" as const,
  color: tokens.slate[400],
  mb: 0.5,
};

const valueSx = {
  fontFamily: '"JetBrains Mono", monospace',
  fontSize: "1.5rem",
  fontWeight: 600,
  color: tokens.slate[100],
};

const subtitleSx = {
  fontFamily: "Sora, sans-serif",
  fontSize: "0.75rem",
  color: tokens.slate[400],
  mt: 0.5,
};

export const PerformanceSummaryCards: React.FC<PerformanceSummaryCardsProps> = ({
  data,
}) => {
  const isFailed = data.status === "failed";
  const accentColor = isFailed ? tokens.rose[500] : tokens.emerald[500];

  const completedSegments = data.segments.filter(
    (s) => s.status === "completed" || s.status === "audio_generated"
  ).length;

  const longestPercent =
    data.longestTaskDurationSecs && data.totalTaskDurationSecs
      ? Math.round(
          (data.longestTaskDurationSecs / data.totalTaskDurationSecs) * 100
        )
      : null;

  return (
    <Box
      sx={{
        display: "grid",
        gridTemplateColumns: { xs: "repeat(2, 1fr)", md: "repeat(4, 1fr)" },
        gap: 1.5,
        mb: 3,
      }}
    >
      {/* Total Time */}
      <Box sx={cardSx(accentColor)}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, ...labelSx }}>
          <TimerIcon sx={{ fontSize: 14 }} />
          Total Time
        </Box>
        <Typography sx={valueSx}>
          {formatGenerationDuration(data.wallClockSecs)}
        </Typography>
        <Typography sx={subtitleSx}>wall clock</Typography>
      </Box>

      {/* Longest Stage */}
      <Box sx={cardSx(accentColor)}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, ...labelSx }}>
          <SpeedIcon sx={{ fontSize: 14 }} />
          Longest Stage
        </Box>
        <Typography sx={valueSx}>
          {data.longestTaskType
            ? TASK_LABELS[data.longestTaskType] || data.longestTaskType
            : "N/A"}
        </Typography>
        <Typography sx={subtitleSx}>
          {data.longestTaskDurationSecs
            ? `${formatGenerationDuration(data.longestTaskDurationSecs)}${
                longestPercent !== null ? ` (${longestPercent}%)` : ""
              }`
            : "N/A"}
        </Typography>
      </Box>

      {/* Segments */}
      <Box sx={cardSx(accentColor)}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, ...labelSx }}>
          <SegmentIcon sx={{ fontSize: 14 }} />
          Segments
        </Box>
        <Typography sx={valueSx}>
          {data.segments.length} segment{data.segments.length !== 1 ? "s" : ""}
        </Typography>
        <Typography sx={subtitleSx}>
          {completedSegments} completed
        </Typography>
      </Box>

      {/* Status */}
      <Box sx={cardSx(accentColor)}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, ...labelSx }}>
          {isFailed ? (
            <ErrorIcon sx={{ fontSize: 14 }} />
          ) : (
            <CheckCircleIcon sx={{ fontSize: 14 }} />
          )}
          Status
        </Box>
        <Box sx={{ mt: 0.5 }}>
          <Chip
            label={data.status}
            size="small"
            sx={{
              fontFamily: '"JetBrains Mono", monospace',
              fontWeight: 600,
              fontSize: "0.85rem",
              bgcolor: isFailed
                ? alpha(tokens.rose[500], 0.15)
                : data.status === "completed"
                ? alpha(tokens.emerald[500], 0.15)
                : alpha(tokens.sky[500], 0.15),
              color: isFailed
                ? tokens.rose[400]
                : data.status === "completed"
                ? tokens.emerald[400]
                : tokens.sky[400],
              borderRadius: "6px",
            }}
          />
        </Box>
      </Box>
    </Box>
  );
};
