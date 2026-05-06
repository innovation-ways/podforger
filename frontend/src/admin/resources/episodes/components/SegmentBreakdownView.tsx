import React, { useState } from "react";
import {
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Collapse,
  IconButton,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";
import { tokens } from "@/src/admin/theme";
import type { SegmentTiming, SubSegmentTiming, TtsJobTiming } from "../types";
import { formatGenerationDuration } from "../types";

interface SegmentBreakdownViewProps {
  segments: SegmentTiming[];
}

const SEGMENT_COLORS: Record<string, string> = {
  intro: tokens.emerald[400],
  news: tokens.sky[400],
  main_transition: tokens.slate[400],
  topic: tokens.amber[400],
  quick_transition: tokens.slate[400],
  outro: tokens.emerald[400],
};

const SEGMENT_LABELS: Record<string, string> = {
  intro: "Intro",
  news: "News",
  main_transition: "Transition",
  topic: "Topic",
  quick_transition: "Quick Trans.",
  outro: "Outro",
};

const getStatusChipSx = (status: string) => {
  if (status === "completed" || status === "audio_generated") {
    return {
      bgcolor: alpha(tokens.emerald[500], 0.15),
      color: tokens.emerald[400],
    };
  }
  if (status === "failed") {
    return {
      bgcolor: alpha(tokens.rose[500], 0.15),
      color: tokens.rose[400],
    };
  }
  if (
    status === "generating" ||
    status === "in_progress" ||
    status === "processing"
  ) {
    return {
      bgcolor: alpha(tokens.sky[500], 0.15),
      color: tokens.sky[400],
    };
  }
  return {
    bgcolor: alpha(tokens.slate[400], 0.15),
    color: tokens.slate[400],
  };
};

const sumTtsDuration = (jobs: TtsJobTiming[]): number | null => {
  if (jobs.length === 0) return null;
  const total = jobs.reduce((sum, j) => sum + (j.durationSecs ?? 0), 0);
  return total > 0 ? total : null;
};

const headCellSx = {
  fontFamily: '"JetBrains Mono", monospace',
  fontSize: "0.7rem",
  fontWeight: 600,
  letterSpacing: "0.08em",
  textTransform: "uppercase" as const,
  color: tokens.slate[400],
  bgcolor: tokens.slate[900],
  borderBottom: `1px solid ${tokens.slate[800]}`,
};

const cellSx = {
  fontFamily: '"JetBrains Mono", monospace',
  fontSize: "0.8rem",
  borderBottom: `1px solid ${tokens.slate[800]}`,
};

export const SegmentBreakdownView: React.FC<SegmentBreakdownViewProps> = ({
  segments,
}) => {
  if (segments.length === 0) {
    return (
      <Box sx={{ textAlign: "center", py: 4 }}>
        <Typography sx={{ color: tokens.slate[400], fontFamily: "Sora, sans-serif" }}>
          No segment data available.
        </Typography>
      </Box>
    );
  }

  return (
    <TableContainer>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell sx={{ ...headCellSx, width: 40 }}>#</TableCell>
            <TableCell sx={headCellSx}>Type</TableCell>
            <TableCell sx={headCellSx}>Status</TableCell>
            <TableCell sx={{ ...headCellSx, textAlign: "right" }}>
              Audio Duration
            </TableCell>
            <TableCell sx={{ ...headCellSx, textAlign: "right" }}>
              TTS Jobs
            </TableCell>
            <TableCell sx={{ ...headCellSx, textAlign: "right" }}>
              TTS Time
            </TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {segments.map((segment) => (
            <SegmentRow key={segment.segmentId} segment={segment} />
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
};

interface SegmentRowProps {
  segment: SegmentTiming;
}

const SegmentRow: React.FC<SegmentRowProps> = ({ segment }) => {
  const [expanded, setExpanded] = useState(false);
  const hasSubSegments = segment.subSegments.length > 0;

  const allTtsJobs = hasSubSegments
    ? segment.subSegments.flatMap((ss) => ss.ttsJobs)
    : segment.ttsJobs;
  const ttsTime = sumTtsDuration(allTtsJobs);
  const segColor = SEGMENT_COLORS[segment.segmentType] || tokens.slate[400];

  return (
    <>
      <TableRow
        onClick={() => hasSubSegments && setExpanded(!expanded)}
        sx={{
          cursor: hasSubSegments ? "pointer" : "default",
          transition: "background 0.15s ease",
          "&:hover": {
            bgcolor: alpha(tokens.slate[800], 0.5),
          },
        }}
      >
        <TableCell sx={cellSx}>
          <Box sx={{ display: "flex", alignItems: "center" }}>
            {hasSubSegments && (
              <IconButton
                size="small"
                onClick={(e) => {
                  e.stopPropagation();
                  setExpanded(!expanded);
                }}
                aria-label={expanded ? "collapse" : "expand"}
                sx={{ mr: 0.5, p: 0 }}
              >
                {expanded ? (
                  <ExpandLessIcon sx={{ fontSize: 18 }} />
                ) : (
                  <ExpandMoreIcon sx={{ fontSize: 18 }} />
                )}
              </IconButton>
            )}
            {segment.segmentOrder}
          </Box>
        </TableCell>
        <TableCell sx={cellSx}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Box
              sx={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                bgcolor: segColor,
                flexShrink: 0,
              }}
            />
            {SEGMENT_LABELS[segment.segmentType] || segment.segmentType}
          </Box>
        </TableCell>
        <TableCell sx={cellSx}>
          <Chip
            label={segment.status}
            size="small"
            sx={{
              ...getStatusChipSx(segment.status),
              borderRadius: "6px",
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: "0.7rem",
            }}
          />
        </TableCell>
        <TableCell sx={{ ...cellSx, textAlign: "right" }}>
          {segment.audioDurationSeconds != null
            ? `${segment.audioDurationSeconds.toFixed(1)}s`
            : "N/A"}
        </TableCell>
        <TableCell sx={{ ...cellSx, textAlign: "right" }}>
          {allTtsJobs.length}
        </TableCell>
        <TableCell sx={{ ...cellSx, textAlign: "right" }}>
          {ttsTime != null ? formatGenerationDuration(ttsTime) : "N/A"}
        </TableCell>
      </TableRow>

      {hasSubSegments && (
        <TableRow>
          <TableCell
            colSpan={6}
            sx={{ p: 0, borderBottom: expanded ? undefined : "none" }}
          >
            <Collapse in={expanded} timeout="auto" unmountOnExit>
              <Table size="small">
                <TableBody>
                  {segment.subSegments.map((sub) => (
                    <SubSegmentRow key={sub.subSegmentId} subSegment={sub} />
                  ))}
                </TableBody>
              </Table>
            </Collapse>
          </TableCell>
        </TableRow>
      )}
    </>
  );
};

interface SubSegmentRowProps {
  subSegment: SubSegmentTiming;
}

const SubSegmentRow: React.FC<SubSegmentRowProps> = ({ subSegment }) => {
  const ttsTime = sumTtsDuration(subSegment.ttsJobs);

  return (
    <TableRow
      sx={{
        bgcolor: alpha(tokens.slate[800], 0.3),
      }}
    >
      <TableCell sx={{ ...cellSx, pl: 6, width: 40 }}>
        {subSegment.subSegmentOrder}
      </TableCell>
      <TableCell sx={cellSx}>{subSegment.subSegmentType}</TableCell>
      <TableCell sx={cellSx}>
        <Chip
          label={subSegment.status}
          size="small"
          sx={{
            ...getStatusChipSx(subSegment.status),
            borderRadius: "6px",
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: "0.7rem",
          }}
        />
      </TableCell>
      <TableCell sx={{ ...cellSx, textAlign: "right" }}>
        {subSegment.audioDurationSeconds != null
          ? `${subSegment.audioDurationSeconds.toFixed(1)}s`
          : "N/A"}
      </TableCell>
      <TableCell sx={{ ...cellSx, textAlign: "right" }}>
        {subSegment.ttsJobs.length}
      </TableCell>
      <TableCell sx={{ ...cellSx, textAlign: "right" }}>
        {ttsTime != null ? formatGenerationDuration(ttsTime) : "N/A"}
      </TableCell>
    </TableRow>
  );
};
