/**
 * F114 - Episode Generation Performance Dialog
 * Design Reference for PodForger Admin Panel
 *
 * AESTHETIC DIRECTION: "Mission Control" — data-dense performance monitoring
 * with the existing Command Center design system. Deep slate surfaces,
 * emerald timing bars, monospace data readouts, and horizontal Gantt-style
 * pipeline visualization. Think Spotify's "Wrapped" analytics meets
 * infrastructure dashboards.
 *
 * DESIGN SYSTEM: PodForger Command Center
 * - Typography: Sora (headings) + JetBrains Mono (data/timestamps)
 * - Palette: slate[800-950] backgrounds, emerald accents, sky for info,
 *   rose for errors, amber for warnings
 * - Components: MUI Dialog, Tabs, LinearProgress, Table, Chip
 * - Border radius: 8px (cards), 16px (dialog), 6px (chips)
 *
 * This file serves as a design specification for the implementing agent.
 * It is NOT production code — it defines the visual structure and component
 * hierarchy that the frontend developer agent should follow.
 */

import React, { useState, useEffect } from "react";
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Box,
  Typography,
  IconButton,
  Button,
  Chip,
  Tabs,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  LinearProgress,
  Tooltip,
  Collapse,
  Alert,
  CircularProgress,
  Divider,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import CloseIcon from "@mui/icons-material/Close";
import TimerIcon from "@mui/icons-material/Timer";
import SpeedIcon from "@mui/icons-material/Speed";
import SegmentIcon from "@mui/icons-material/ViewTimeline";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ErrorIcon from "@mui/icons-material/Error";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";

// ─── Design Tokens (from theme.ts) ──────────────────────────────────────────
const tokens = {
  slate: {
    50: "#f8fafc",
    100: "#f1f5f9",
    200: "#e2e8f0",
    400: "#94a3b8",
    600: "#475569",
    700: "#334155",
    800: "#1e293b",
    900: "#0f172a",
    950: "#020617",
  },
  emerald: {
    400: "#34d399",
    500: "#10b981",
    600: "#059669",
  },
  sky: {
    400: "#38bdf8",
    500: "#0ea5e9",
  },
  rose: {
    400: "#fb7185",
    500: "#f43f5e",
  },
  amber: {
    400: "#fbbf24",
    500: "#f59e0b",
  },
};

// ─── Type Definitions ────────────────────────────────────────────────────────

/** Task timing data from task_queue table */
interface TaskTiming {
  taskType: string;
  status: string;
  startedAt: string | null;
  completedAt: string | null;
  durationSecs: number | null;
  errorMessage: string | null;
}

/** Segment timing data from episode_segments */
interface SegmentTiming {
  segmentId: number;
  segmentOrder: number;
  segmentType: string; // intro, news, topic, quick_transition, outro
  status: string;
  audioDurationSeconds: number | null;
  createdAt: string;
  ttsJobs: TtsJobTiming[];
}

/** TTS job timing for a segment */
interface TtsJobTiming {
  jobId: string;
  provider: string;
  status: string;
  startedAt: string | null;
  completedAt: string | null;
  durationSecs: number | null;
}

/** Full performance data response from API */
interface EpisodePerformanceData {
  episodeId: number;
  episodeNumber: number;
  podcastId: number;
  podcastTitle: string;
  title: string | null;
  status: string;
  createdAt: string;
  completedAt: string | null;
  wallClockSecs: number | null;
  tasks: TaskTiming[];
  segments: SegmentTiming[];
  totalTaskDurationSecs: number;
  longestTaskType: string | null;
  longestTaskDurationSecs: number | null;
}

// ─── COMPONENT HIERARCHY ─────────────────────────────────────────────────────
//
// EpisodePerformanceDialog (maxWidth="lg", fullWidth)
//   ├── DialogTitle (header with episode info + close)
//   ├── DialogContent
//   │   ├── SummaryCards (4-card grid: total time, longest stage, segments, status)
//   │   ├── Tabs
//   │   │   ├── Tab: "Pipeline" (default)
//   │   │   │   └── TaskPipelineView
//   │   │   │       ├── GanttBar for each task stage
//   │   │   │       └── Task details table
//   │   │   └── Tab: "Segments"
//   │   │       └── SegmentBreakdownView
//   │   │           ├── Collapsible segment rows
//   │   │           └── TTS job details per segment
//   │   └── ErrorAlert (if episode failed)
//   └── DialogActions (Close button)
//

// ─── SUMMARY CARDS DESIGN ────────────────────────────────────────────────────
//
// ┌─────────────────┬─────────────────┬─────────────────┬─────────────────┐
// │  ⏱ TOTAL TIME   │  🏔 LONGEST     │  📊 SEGMENTS    │  ✓ STATUS       │
// │  12m 34s        │  Audio Gen      │  8 segments     │  Completed      │
// │  wall clock     │  6m 12s (49%)   │  6 completed    │  ● success      │
// └─────────────────┴─────────────────┴─────────────────┴─────────────────┘
//
// Cards use slate[800] background, emerald left-border for success,
// rose left-border for failed episodes. JetBrains Mono for values.

// ─── PIPELINE TAB DESIGN ─────────────────────────────────────────────────────
//
// Horizontal Gantt-style bars showing relative duration of each stage:
//
// TASK PIPELINE
// ─────────────────────────────────────────────────────────────────────────
// episode_generation   ████████████████████████████████████████  12m 34s
//   ├─ content_fetch   ████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   1m 23s (11%)
//   ├─ topic_research  ██████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   2m 01s (16%)
//   ├─ script_writing  ████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   2m 45s (22%)
//   ├─ audio_gen       █████████████████░░░░░░░░░░░░░░░░░░░░░░   6m 12s (49%)
//   └─ concatenation   █░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   0m 13s  (2%)
//
// Bar colors:
// - Completed: emerald gradient (500 → 400)
// - Running: sky gradient with pulse animation
// - Failed: rose gradient
// - Pending: slate[700] with dashed border
//
// Each row shows: task name | progress bar | duration | % of total

// ─── SEGMENT TAB DESIGN ──────────────────────────────────────────────────────
//
// Collapsible table with segment details:
//
// # │ TYPE       │ STATUS    │ AUDIO DUR │ TTS PROVIDER │ TTS TIME
// ──┼────────────┼───────────┼───────────┼──────────────┼──────────
// 1 │ intro      │ completed │     12.3s │ chatterbox   │    4.2s
// 2 │ news    ▼  │ completed │     45.1s │ chatterbox   │   15.3s
//   │  ├─ news_intro    │ completed │  8.2s │ chatterbox │  3.1s
//   │  ├─ article_1     │ completed │ 18.4s │ chatterbox │  6.8s
//   │  └─ article_2     │ completed │ 18.5s │ chatterbox │  5.4s
// 3 │ topic      │ completed │     38.7s │ chatterbox   │   12.1s
// 4 │ outro      │ completed │      8.9s │ chatterbox   │    3.0s

// ─── DESIGN SPECIFICATION: SummaryCards ──────────────────────────────────────

const SummaryCardsSpec = {
  container: {
    display: "grid",
    gridTemplateColumns: "repeat(4, 1fr)",
    gap: "12px",
    marginBottom: "24px",
  },
  card: {
    background: tokens.slate[800],
    borderRadius: "8px",
    padding: "16px",
    borderLeft: `3px solid ${tokens.emerald[500]}`, // emerald for success
    // borderLeft: `3px solid ${tokens.rose[500]}`, // rose for failed
  },
  label: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.7rem",
    letterSpacing: "0.1em",
    textTransform: "uppercase" as const,
    color: tokens.slate[400],
    marginBottom: "4px",
  },
  value: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "1.5rem",
    fontWeight: 600,
    color: tokens.slate[100],
  },
  subtitle: {
    fontFamily: "Sora, sans-serif",
    fontSize: "0.75rem",
    color: tokens.slate[400],
    marginTop: "4px",
  },
};

// ─── DESIGN SPECIFICATION: GanttBar (Pipeline Row) ──────────────────────────

const GanttBarSpec = {
  row: {
    display: "flex",
    alignItems: "center",
    marginBottom: "8px",
    padding: "8px 12px",
    borderRadius: "6px",
    background: alpha(tokens.slate[800], 0.5),
    transition: "background 0.15s ease",
    "&:hover": {
      background: alpha(tokens.slate[700], 0.5),
    },
  },
  taskName: {
    width: "160px",
    flexShrink: 0,
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.8rem",
    color: tokens.slate[200],
  },
  barContainer: {
    flex: 1,
    height: "24px",
    background: tokens.slate[800],
    borderRadius: "4px",
    overflow: "hidden",
    marginLeft: "12px",
    marginRight: "12px",
  },
  barFill: {
    height: "100%",
    borderRadius: "4px",
    background: `linear-gradient(90deg, ${tokens.emerald[600]} 0%, ${tokens.emerald[400]} 100%)`,
    transition: "width 0.4s ease",
  },
  barFillRunning: {
    background: `linear-gradient(90deg, ${tokens.sky[600]} 0%, ${tokens.sky[400]} 100%)`,
    // Add pulse animation via keyframes
  },
  barFillFailed: {
    background: `linear-gradient(90deg, ${tokens.rose[600]} 0%, ${tokens.rose[400]} 100%)`,
  },
  duration: {
    width: "80px",
    textAlign: "right" as const,
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.8rem",
    fontWeight: 600,
    color: tokens.slate[200],
  },
  percentage: {
    width: "50px",
    textAlign: "right" as const,
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.75rem",
    color: tokens.slate[400],
  },
};

// ─── DESIGN SPECIFICATION: SegmentTable ──────────────────────────────────────

const SegmentTableSpec = {
  tableHead: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.7rem",
    fontWeight: 600,
    letterSpacing: "0.08em",
    textTransform: "uppercase" as const,
    color: tokens.slate[400],
    background: tokens.slate[900],
  },
  segmentRow: {
    cursor: "pointer",
    transition: "background 0.15s ease",
    "&:hover": {
      background: alpha(tokens.slate[800], 0.5),
    },
  },
  segmentType: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.8rem",
  },
  subSegmentRow: {
    background: alpha(tokens.slate[800], 0.3),
    paddingLeft: "40px",
  },
  statusChip: {
    completed: {
      background: alpha(tokens.emerald[500], 0.15),
      color: tokens.emerald[400],
    },
    failed: {
      background: alpha(tokens.rose[500], 0.15),
      color: tokens.rose[400],
    },
    pending: {
      background: alpha(tokens.slate[400], 0.15),
      color: tokens.slate[400],
    },
    generating: {
      background: alpha(tokens.sky[500], 0.15),
      color: tokens.sky[400],
    },
  },
};

// ─── FULL DIALOG LAYOUT SPECIFICATION ────────────────────────────────────────

const DialogSpec = {
  dialog: {
    maxWidth: "lg" as const,
    fullWidth: true,
    PaperProps: {
      sx: {
        bgcolor: tokens.slate[900],
        borderRadius: "16px",
        border: `1px solid ${tokens.slate[800]}`,
        maxHeight: "85vh",
      },
    },
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    padding: "20px 24px",
    borderBottom: `1px solid ${tokens.slate[800]}`,
    background: `linear-gradient(180deg, ${alpha(tokens.slate[800], 0.5)} 0%, transparent 100%)`,
  },
  headerTitle: {
    fontFamily: "Sora, sans-serif",
    fontSize: "1.25rem",
    fontWeight: 600,
    color: tokens.slate[100],
    letterSpacing: "-0.01em",
  },
  headerSubtitle: {
    fontFamily: '"JetBrains Mono", monospace',
    fontSize: "0.75rem",
    color: tokens.slate[400],
    marginTop: "4px",
  },
  tabs: {
    borderBottom: `1px solid ${tokens.slate[800]}`,
    minHeight: "44px",
    "& .MuiTab-root": {
      textTransform: "none",
      fontFamily: "Sora, sans-serif",
      fontWeight: 500,
      fontSize: "0.875rem",
      minHeight: "44px",
      padding: "12px 20px",
    },
    "& .Mui-selected": {
      color: tokens.emerald[500],
    },
    "& .MuiTabs-indicator": {
      height: "3px",
      borderRadius: "3px 3px 0 0",
      background: tokens.emerald[500],
    },
  },
  content: {
    padding: "24px",
    overflowY: "auto" as const,
  },
  footer: {
    borderTop: `1px solid ${tokens.slate[800]}`,
    padding: "12px 24px",
    display: "flex",
    justifyContent: "flex-end",
  },
};

// ─── TASK TYPE DISPLAY MAPPING ───────────────────────────────────────────────
// Maps task_type from task_queue to friendly display names and icons

const TASK_TYPE_DISPLAY: Record<string, { label: string; icon: string }> = {
  episode_generation: { label: "Full Generation", icon: "rocket" },
  content_fetch: { label: "Content Fetch", icon: "download" },
  article_classification: { label: "Classification", icon: "category" },
  topic_research: { label: "Topic Research", icon: "search" },
  script_generation: { label: "Script Writing", icon: "edit_note" },
  audio_generation: { label: "Audio Generation", icon: "mic" },
  audio_concatenation: { label: "Concatenation", icon: "merge" },
  article_summarization: { label: "Summarization", icon: "summarize" },
};

// ─── SEGMENT TYPE DISPLAY MAPPING ────────────────────────────────────────────

const SEGMENT_TYPE_DISPLAY: Record<string, { label: string; color: string }> = {
  intro: { label: "Intro", color: tokens.emerald[400] },
  news: { label: "News", color: tokens.sky[400] },
  main_transition: { label: "Transition", color: tokens.slate[400] },
  topic: { label: "Topic", color: tokens.amber[400] },
  quick_transition: { label: "Quick Trans.", color: tokens.slate[400] },
  outro: { label: "Outro", color: tokens.emerald[400] },
};

// ─── RESPONSIVE CONSIDERATIONS ───────────────────────────────────────────────
//
// On smaller viewports (< 960px):
// - Summary cards: 2x2 grid instead of 4x1
// - Pipeline bars: task name stacks above bar
// - Segment table: horizontal scroll with sticky first column
//
// Dialog always uses maxWidth="lg" but content adapts gracefully.

export {
  DialogSpec,
  SummaryCardsSpec,
  GanttBarSpec,
  SegmentTableSpec,
  TASK_TYPE_DISPLAY,
  SEGMENT_TYPE_DISPLAY,
  tokens,
};

// ─── USAGE IN EpisodeList.tsx ────────────────────────────────────────────────
//
// Add a new "Performance" button alongside the existing "Details" button:
//
// const ShowPerformanceButton = () => {
//   const record = useRecordContext();
//   const [open, setOpen] = useState(false);
//   if (!record) return null;
//   return (
//     <>
//       <Button
//         size="small"
//         onClick={(e) => { e.stopPropagation(); setOpen(true); }}
//         startIcon={<SpeedIcon />}
//         sx={{ textTransform: "none" }}
//       >
//         Perf
//       </Button>
//       <EpisodePerformanceDialog
//         open={open}
//         episodeId={Number(record.id)}
//         onClose={() => setOpen(false)}
//       />
//     </>
//   );
// };
//
// Then add <ShowPerformanceButton /> to the Datagrid columns.
