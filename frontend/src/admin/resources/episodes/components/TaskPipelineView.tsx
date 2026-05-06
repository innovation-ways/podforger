import React from "react";
import { Box, Typography } from "@mui/material";
import { alpha } from "@mui/material/styles";
import { tokens } from "@/src/admin/theme";
import type { TaskTiming } from "../types";
import { formatGenerationDuration, TASK_LABELS } from "../types";

interface TaskPipelineViewProps {
  tasks: TaskTiming[];
  totalDurationSecs: number;
}

const getBarColor = (status: string) => {
  switch (status) {
    case "completed":
      return `linear-gradient(90deg, ${tokens.emerald[600]} 0%, ${tokens.emerald[400]} 100%)`;
    case "running":
    case "in_progress":
      return `linear-gradient(90deg, ${tokens.sky[500]} 0%, ${tokens.sky[400]} 100%)`;
    case "failed":
      return `linear-gradient(90deg, ${tokens.rose[500]} 0%, ${tokens.rose[400]} 100%)`;
    default:
      return tokens.slate[700];
  }
};

export const TaskPipelineView: React.FC<TaskPipelineViewProps> = ({
  tasks,
  totalDurationSecs,
}) => {
  if (tasks.length === 0) {
    return (
      <Box sx={{ textAlign: "center", py: 4 }}>
        <Typography sx={{ color: tokens.slate[400], fontFamily: "Sora, sans-serif" }}>
          No performance data available yet.
        </Typography>
      </Box>
    );
  }

  if (tasks.length === 1 && tasks[0].taskType === "episode_generation") {
    return (
      <Box>
        <GanttRow
          task={tasks[0]}
          totalDurationSecs={totalDurationSecs}
        />
        <Typography
          sx={{
            mt: 2,
            color: tokens.slate[400],
            fontFamily: "Sora, sans-serif",
            fontSize: "0.8rem",
            textAlign: "center",
          }}
        >
          Single task pipeline — detailed stage timing not available. The episode
          was generated as a single task.
        </Typography>
      </Box>
    );
  }

  return (
    <Box>
      {tasks.map((task) => (
        <GanttRow
          key={task.taskId}
          task={task}
          totalDurationSecs={totalDurationSecs}
        />
      ))}
    </Box>
  );
};

interface GanttRowProps {
  task: TaskTiming;
  totalDurationSecs: number;
}

const GanttRow: React.FC<GanttRowProps> = ({ task, totalDurationSecs }) => {
  const duration = task.durationSecs ?? 0;
  const widthPercent =
    totalDurationSecs > 0 ? (duration / totalDurationSecs) * 100 : 0;
  const percentage =
    totalDurationSecs > 0
      ? Math.round((duration / totalDurationSecs) * 100)
      : 0;

  const isRunning = task.status === "running" || task.status === "in_progress";

  return (
    <Box
      sx={{
        display: "flex",
        alignItems: "center",
        mb: 1,
        p: "8px 12px",
        borderRadius: "6px",
        bgcolor: alpha(tokens.slate[800], 0.5),
        transition: "background 0.15s ease",
        "&:hover": {
          bgcolor: alpha(tokens.slate[700], 0.5),
        },
      }}
    >
      {/* Task name */}
      <Box
        sx={{
          width: 160,
          flexShrink: 0,
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: "0.8rem",
          color: tokens.slate[200],
        }}
      >
        {TASK_LABELS[task.taskType] || task.taskType}
      </Box>

      {/* Bar container */}
      <Box
        sx={{
          flex: 1,
          height: 24,
          bgcolor: tokens.slate[800],
          borderRadius: "4px",
          overflow: "hidden",
          mx: 1.5,
        }}
      >
        <Box
          data-testid={`gantt-bar-${task.taskType}`}
          sx={{
            height: "100%",
            borderRadius: "4px",
            width: `${Math.max(widthPercent, 1)}%`,
            background: getBarColor(task.status),
            transition: "width 0.4s ease",
            ...(isRunning && {
              "@keyframes pulse": {
                "0%, 100%": { opacity: 1 },
                "50%": { opacity: 0.7 },
              },
              animation: "pulse 2s ease-in-out infinite",
            }),
          }}
        />
      </Box>

      {/* Duration */}
      <Box
        sx={{
          width: 80,
          textAlign: "right",
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: "0.8rem",
          fontWeight: 600,
          color: tokens.slate[200],
        }}
      >
        {formatGenerationDuration(task.durationSecs)}
      </Box>

      {/* Percentage */}
      <Box
        sx={{
          width: 50,
          textAlign: "right",
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: "0.75rem",
          color: tokens.slate[400],
        }}
      >
        {percentage}%
      </Box>
    </Box>
  );
};
