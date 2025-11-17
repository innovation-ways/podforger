/**
 * Task Queue Show Component Tests
 *
 * Tests for task queue detail view with:
 * - Rendering task details
 * - Displaying payload and result
 * - Real-time progress updates
 */

import React from 'react';
import { render, screen, waitFor } from '@tests/utils/test-utils';
import { AdminContext } from 'react-admin';
import { TaskQueueShow } from '@/admin/resources/task-queue/TaskQueueShow';

const mockDataProvider = {
  getList: vi.fn(),
  getOne: vi.fn(),
  update: vi.fn(),
  create: vi.fn(),
  delete: vi.fn(),
};

const mockAuthProvider = {
  login: vi.fn(),
  logout: vi.fn(),
  checkAuth: jest.fn(() => Promise.resolve()),
  checkError: vi.fn(),
  getPermissions: vi.fn(),
};

const renderWithAdmin = (component: React.ReactElement) => {
  return render(
    <AdminContext dataProvider={mockDataProvider} authProvider={mockAuthProvider}>
      {component}
    </AdminContext>
  );
};

describe('TaskQueueShow', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  test('should render task details', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'episode_generation',
        status: 'running',
        progress_percent: 65,
        task_payload: {
          podcast_id: 123,
          episode_date: '2025-11-07',
        },
        created_date: '2025-11-07T10:00:00Z',
        started_at: '2025-11-07T10:01:00Z',
      },
    });

    // Act
    renderWithAdmin(<TaskQueueShow id="1" resource="task-queue" />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('episode_generation')).toBeInTheDocument();
      expect(screen.getByText('running')).toBeInTheDocument();
      expect(screen.getByText('65%')).toBeInTheDocument();
    });
  });

  test('should display task payload as formatted JSON', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        status: 'completed',
        progress_percent: 100,
        task_payload: {
          rss_source_id: 456,
          fetch_limit: 50,
        },
        result: {
          articles_fetched: 42,
          articles_new: 12,
        },
        created_date: '2025-11-07T10:00:00Z',
        completed_at: '2025-11-07T10:05:00Z',
      },
    });

    // Act
    renderWithAdmin(<TaskQueueShow id="1" resource="task-queue" />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText(/rss_source_id/i)).toBeInTheDocument();
      expect(screen.getByText(/456/)).toBeInTheDocument();
      expect(screen.getByText(/articles_fetched/i)).toBeInTheDocument();
      expect(screen.getByText(/42/)).toBeInTheDocument();
    });
  });

  test('should display error message for failed tasks', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'classification',
        status: 'failed',
        progress_percent: 30,
        error_message: 'LLM API rate limit exceeded',
        retry_count: 2,
        created_date: '2025-11-07T10:00:00Z',
        started_at: '2025-11-07T10:01:00Z',
        completed_at: '2025-11-07T10:03:00Z',
      },
    });

    // Act
    renderWithAdmin(<TaskQueueShow id="1" resource="task-queue" />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('LLM API rate limit exceeded')).toBeInTheDocument();
      expect(screen.getByText(/retry count/i)).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
    });
  });

  test('should poll for updates every 5 seconds', async () => {
    // Arrange
    jest.useFakeTimers();
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'episode_generation',
        status: 'running',
        progress_percent: 45,
        created_date: '2025-11-07T10:00:00Z',
      },
    });

    // Act
    renderWithAdmin(<TaskQueueShow id="1" resource="task-queue" />);

    await waitFor(() => {
      expect(mockDataProvider.getOne).toHaveBeenCalledTimes(1);
    });

    // Advance timer
    jest.advanceTimersByTime(5000);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getOne).toHaveBeenCalledTimes(2);
    });

    jest.useRealTimers();
  });
});
