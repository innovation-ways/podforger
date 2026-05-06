/**
 * Unit tests for EpisodePerformanceDialog and sub-components (F114)
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { ThemeProvider } from "@mui/material/styles";
import { darkTheme } from "@/src/admin/theme";
import { EpisodePerformanceDialog } from "@/src/admin/resources/episodes/components/EpisodePerformanceDialog";
import { PerformanceSummaryCards } from "@/src/admin/resources/episodes/components/PerformanceSummaryCards";
import { TaskPipelineView } from "@/src/admin/resources/episodes/components/TaskPipelineView";
import { SegmentBreakdownView } from "@/src/admin/resources/episodes/components/SegmentBreakdownView";
import { formatGenerationDuration } from "@/src/admin/resources/episodes/types";
import type { EpisodePerformanceData, TaskTiming, SegmentTiming } from "@/src/admin/resources/episodes/types";

// Mock next-auth/react
vi.mock("next-auth/react", () => ({
  getSession: vi.fn().mockResolvedValue({ accessToken: "mock-token" }),
}));

const mockPerformanceData: EpisodePerformanceData = {
  episodeId: 751,
  episodeNumber: 42,
  podcastId: 13,
  podcastTitle: "AI Weekly Digest",
  title: "Episode 42",
  status: "completed",
  createdAt: "2026-02-03T10:00:00Z",
  completedAt: "2026-02-03T10:12:34Z",
  wallClockSecs: 754.2,
  totalTaskDurationSecs: 689.5,
  longestTaskType: "audio_generation",
  longestTaskDurationSecs: 372.1,
  tasks: [
    {
      taskId: 1234,
      taskType: "content_fetch",
      status: "completed",
      startedAt: "2026-02-03T10:00:05Z",
      completedAt: "2026-02-03T10:01:28Z",
      durationSecs: 83.0,
      progressPercent: 100,
      errorMessage: null,
    },
    {
      taskId: 1235,
      taskType: "script_generation",
      status: "completed",
      startedAt: "2026-02-03T10:01:30Z",
      completedAt: "2026-02-03T10:04:15Z",
      durationSecs: 165.0,
      progressPercent: 100,
      errorMessage: null,
    },
    {
      taskId: 1236,
      taskType: "audio_generation",
      status: "completed",
      startedAt: "2026-02-03T10:04:20Z",
      completedAt: "2026-02-03T10:10:32Z",
      durationSecs: 372.1,
      progressPercent: 100,
      errorMessage: null,
    },
  ],
  segments: [
    {
      segmentId: 501,
      segmentOrder: 1,
      segmentType: "intro",
      status: "completed",
      scriptLength: 450,
      audioDurationSeconds: 12.3,
      createdAt: "2026-02-03T10:02:00Z",
      ttsJobs: [
        {
          jobId: 101,
          provider: "chatterbox",
          status: "completed",
          startedAt: "2026-02-03T10:05:00Z",
          completedAt: "2026-02-03T10:05:04Z",
          durationSecs: 4.2,
          errorMessage: null,
        },
      ],
      subSegments: [],
    },
    {
      segmentId: 502,
      segmentOrder: 2,
      segmentType: "news",
      status: "completed",
      scriptLength: 2100,
      audioDurationSeconds: 45.1,
      createdAt: "2026-02-03T10:02:15Z",
      ttsJobs: [],
      subSegments: [
        {
          subSegmentId: 201,
          subSegmentOrder: 1,
          subSegmentType: "news_intro",
          status: "audio_generated",
          audioDurationSeconds: 8.2,
          ttsJobs: [
            {
              jobId: 102,
              provider: "chatterbox",
              status: "completed",
              startedAt: "2026-02-03T10:06:00Z",
              completedAt: "2026-02-03T10:06:03Z",
              durationSecs: 3.1,
              errorMessage: null,
            },
          ],
        },
        {
          subSegmentId: 202,
          subSegmentOrder: 2,
          subSegmentType: "article_1",
          status: "audio_generated",
          audioDurationSeconds: 18.4,
          ttsJobs: [
            {
              jobId: 103,
              provider: "chatterbox",
              status: "completed",
              startedAt: "2026-02-03T10:06:05Z",
              completedAt: "2026-02-03T10:06:12Z",
              durationSecs: 6.8,
              errorMessage: null,
            },
          ],
        },
      ],
    },
  ],
};

const mockFailedData: EpisodePerformanceData = {
  ...mockPerformanceData,
  status: "failed",
  completedAt: null,
  wallClockSecs: null,
  tasks: [
    {
      taskId: 1234,
      taskType: "audio_generation",
      status: "failed",
      startedAt: "2026-02-03T10:04:20Z",
      completedAt: "2026-02-03T10:05:00Z",
      durationSecs: 40.0,
      progressPercent: 35,
      errorMessage: "TTS service connection timeout after 30s",
    },
  ],
};

const mockEmptyTasksData: EpisodePerformanceData = {
  ...mockPerformanceData,
  tasks: [],
  totalTaskDurationSecs: 0,
  longestTaskType: null,
  longestTaskDurationSecs: null,
};

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={darkTheme}>{ui}</ThemeProvider>);
}

// ─── Dialog Tests ───────────────────────────────────────────────────────────

describe("EpisodePerformanceDialog", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders loading state while fetching", async () => {
    // Mock fetch that never resolves during the test
    global.fetch = vi.fn(
      () => new Promise(() => {})
    ) as any;

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    expect(screen.getByRole("progressbar")).toBeInTheDocument();
  });

  it("renders summary cards with correct data", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockPerformanceData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(screen.getByText("12m 34s")).toBeInTheDocument();
    });

    // Longest stage - appears in both summary card and pipeline tab
    expect(screen.getAllByText("Audio Generation").length).toBeGreaterThanOrEqual(1);
    // Segment count
    expect(screen.getByText("2 segments")).toBeInTheDocument();
    // Status
    expect(screen.getByText("completed")).toBeInTheDocument();
  });

  it("renders pipeline tab by default", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockPerformanceData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(screen.getByText("Content Fetch")).toBeInTheDocument();
    });

    expect(screen.getByText("Script Writing")).toBeInTheDocument();
    // "Audio Generation" appears in both summary cards and pipeline; check for multiple
    expect(screen.getAllByText("Audio Generation").length).toBeGreaterThanOrEqual(2);
  });

  it("switches to segments tab on click", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockPerformanceData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(screen.getByText("Content Fetch")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("tab", { name: "Segments" }));

    await waitFor(() => {
      expect(screen.getByText("Intro")).toBeInTheDocument();
    });
    expect(screen.getByText("News")).toBeInTheDocument();
  });

  it("renders segment table with TTS details", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockPerformanceData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(screen.getByText("Content Fetch")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("tab", { name: "Segments" }));

    await waitFor(() => {
      expect(screen.getByText("12.3s")).toBeInTheDocument();
    });
    expect(screen.getByText("45.1s")).toBeInTheDocument();
  });

  it("expands collapsible sub-segments", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockPerformanceData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(screen.getByText("Content Fetch")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("tab", { name: "Segments" }));

    await waitFor(() => {
      expect(screen.getByText("News")).toBeInTheDocument();
    });

    // Click expand button on the news segment row
    const expandButton = screen.getByRole("button", { name: "expand" });
    fireEvent.click(expandButton);

    await waitFor(() => {
      expect(screen.getByText("news_intro")).toBeInTheDocument();
    });
    expect(screen.getByText("article_1")).toBeInTheDocument();
  });

  it("handles empty tasks gracefully", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockEmptyTasksData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(
        screen.getByText("No performance data available yet.")
      ).toBeInTheDocument();
    });
  });

  it("handles failed episode with error message", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockFailedData),
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(
        screen.getByText("TTS service connection timeout after 30s")
      ).toBeInTheDocument();
    });
  });

  it("closes dialog on close button click", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockPerformanceData),
    });

    const onClose = vi.fn();
    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={751} onClose={onClose} />
    );

    await waitFor(() => {
      expect(screen.getByText("12m 34s")).toBeInTheDocument();
    });

    // Click the Close button in the footer
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("displays correct duration formatting", () => {
    expect(formatGenerationDuration(null)).toBe("N/A");
    expect(formatGenerationDuration(45.3)).toBe("45.3s");
    expect(formatGenerationDuration(754.2)).toBe("12m 34s");
    expect(formatGenerationDuration(60)).toBe("1m 00s");
    expect(formatGenerationDuration(0.5)).toBe("0.5s");
  });

  it("shows error alert on fetch failure", async () => {
    global.fetch = vi.fn().mockResolvedValueOnce({
      ok: false,
      status: 404,
      statusText: "Not Found",
    });

    renderWithTheme(
      <EpisodePerformanceDialog open={true} episodeId={999} onClose={vi.fn()} />
    );

    await waitFor(() => {
      expect(
        screen.getByText(/Failed to load performance data/)
      ).toBeInTheDocument();
    });
  });
});

// ─── PerformanceSummaryCards Tests ──────────────────────────────────────────

describe("PerformanceSummaryCards", () => {
  it("renders all four cards", () => {
    renderWithTheme(<PerformanceSummaryCards data={mockPerformanceData} />);

    expect(screen.getByText("Total Time")).toBeInTheDocument();
    expect(screen.getByText("Longest Stage")).toBeInTheDocument();
    expect(screen.getByText("Segments")).toBeInTheDocument();
    expect(screen.getByText("Status")).toBeInTheDocument();
  });

  it("shows N/A for null wall clock time", () => {
    renderWithTheme(
      <PerformanceSummaryCards data={{ ...mockPerformanceData, wallClockSecs: null }} />
    );

    expect(screen.getByText("N/A")).toBeInTheDocument();
  });
});

// ─── TaskPipelineView Tests ────────────────────────────────────────────────

describe("TaskPipelineView", () => {
  it("renders gantt bars for each task", () => {
    renderWithTheme(
      <TaskPipelineView
        tasks={mockPerformanceData.tasks}
        totalDurationSecs={mockPerformanceData.totalTaskDurationSecs}
      />
    );

    expect(screen.getByText("Content Fetch")).toBeInTheDocument();
    expect(screen.getByText("Script Writing")).toBeInTheDocument();
    expect(screen.getByTestId("gantt-bar-audio_generation")).toBeInTheDocument();
  });

  it("shows single task message for episode_generation only", () => {
    const singleTask: TaskTiming[] = [
      {
        taskId: 1,
        taskType: "episode_generation",
        status: "completed",
        startedAt: "2026-02-03T10:00:00Z",
        completedAt: "2026-02-03T10:12:34Z",
        durationSecs: 754.2,
        progressPercent: 100,
        errorMessage: null,
      },
    ];

    renderWithTheme(
      <TaskPipelineView tasks={singleTask} totalDurationSecs={754.2} />
    );

    expect(screen.getByText(/Single task pipeline/)).toBeInTheDocument();
  });

  it("shows empty state for no tasks", () => {
    renderWithTheme(<TaskPipelineView tasks={[]} totalDurationSecs={0} />);

    expect(
      screen.getByText("No performance data available yet.")
    ).toBeInTheDocument();
  });
});

// ─── SegmentBreakdownView Tests ────────────────────────────────────────────

describe("SegmentBreakdownView", () => {
  it("renders all segment rows", () => {
    renderWithTheme(
      <SegmentBreakdownView segments={mockPerformanceData.segments} />
    );

    expect(screen.getByText("Intro")).toBeInTheDocument();
    expect(screen.getByText("News")).toBeInTheDocument();
  });

  it("shows empty state for no segments", () => {
    renderWithTheme(<SegmentBreakdownView segments={[]} />);

    expect(screen.getByText("No segment data available.")).toBeInTheDocument();
  });
});
