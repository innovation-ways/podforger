/**
 * Task Queue List Component Tests
 *
 * Tests for task queue monitoring list view with:
 * - Rendering task list
 * - Filtering by status and type
 * - Polling for updates
 * - Cancel and retry actions
 */

import React from 'react';
import { render, screen, waitFor, within } from '@tests/utils/test-utils';
import userEvent from '@testing-library/user-event';
import { AdminContext } from 'react-admin';
import { TaskQueueList } from '@/admin/resources/task-queue/TaskQueueList';

// Mock data provider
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

describe('TaskQueueList', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // ============================================================================
  // Rendering Tests (3 tests)
  // ============================================================================

  test('should render task list with all columns', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'episode_generation',
          status: 'running',
          progress_percent: 45,
          created_date: '2025-11-07T10:00:00Z',
        },
        {
          id: 2,
          task_type: 'rss_fetch',
          status: 'completed',
          progress_percent: 100,
          created_date: '2025-11-07T09:00:00Z',
        },
      ],
      total: 2,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('Task Queue')).toBeInTheDocument();
      expect(screen.getByText('episode_generation')).toBeInTheDocument();
      expect(screen.getByText('rss_fetch')).toBeInTheDocument();
      expect(screen.getByText('running')).toBeInTheDocument();
      expect(screen.getByText('completed')).toBeInTheDocument();
    });
  });

  test('should display progress bars for running tasks', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'episode_generation',
          status: 'running',
          progress_percent: 45,
          created_date: '2025-11-07T10:00:00Z',
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Assert
    await waitFor(() => {
      const progressBar = screen.getByRole('progressbar');
      expect(progressBar).toBeInTheDocument();
      expect(progressBar).toHaveAttribute('aria-valuenow', '45');
    });
  });

  test('should handle empty task list', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText(/no tasks found/i)).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Filtering Tests (5 tests)
  // ============================================================================

  test('should filter by status', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          status: 'failed',
          progress_percent: 0,
          error_message: 'Connection timeout',
          created_date: '2025-11-07T10:00:00Z',
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Find and select status filter
    await waitFor(() => {
      const statusFilter = screen.getByLabelText(/status/i);
      expect(statusFilter).toBeInTheDocument();
    });

    const statusFilter = screen.getByLabelText(/status/i);
    await user.selectOptions(statusFilter, 'failed');

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'task-queue',
        expect.objectContaining({
          filter: expect.objectContaining({ status: 'failed' }),
        })
      );
    });
  });

  test('should filter by task type', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Find and select task type filter
    await waitFor(() => {
      const typeFilter = screen.getByLabelText(/task type/i);
      expect(typeFilter).toBeInTheDocument();
    });

    const typeFilter = screen.getByLabelText(/task type/i);
    await user.selectOptions(typeFilter, 'episode_generation');

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'task-queue',
        expect.objectContaining({
          filter: expect.objectContaining({ taskType: 'episode_generation' }),
        })
      );
    });
  });

  test('should filter by created date preset - Last 7 days', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Find and select created date preset filter
    await waitFor(() => {
      const datePresetFilter = screen.getByLabelText(/created/i);
      expect(datePresetFilter).toBeInTheDocument();
    });

    const datePresetFilter = screen.getByLabelText(/created/i);
    await user.selectOptions(datePresetFilter, 'last_7_days');

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'task-queue',
        expect.objectContaining({
          filter: expect.objectContaining({ createdDatePreset: 'last_7_days' }),
        })
      );
    });
  });

  test('should filter by created date preset - Last 30 days', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Find and select created date preset filter
    await waitFor(() => {
      const datePresetFilter = screen.getByLabelText(/created/i);
      expect(datePresetFilter).toBeInTheDocument();
    });

    const datePresetFilter = screen.getByLabelText(/created/i);
    await user.selectOptions(datePresetFilter, 'last_30_days');

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'task-queue',
        expect.objectContaining({
          filter: expect.objectContaining({ createdDatePreset: 'last_30_days' }),
        })
      );
    });
  });

  test('should filter by custom date range', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Find and set custom date filters
    await waitFor(() => {
      const dateFromFilter = screen.getByLabelText(/created from/i);
      const dateToFilter = screen.getByLabelText(/created to/i);
      expect(dateFromFilter).toBeInTheDocument();
      expect(dateToFilter).toBeInTheDocument();
    });

    const dateFromFilter = screen.getByLabelText(/created from/i);
    const dateToFilter = screen.getByLabelText(/created to/i);

    await user.type(dateFromFilter, '2025-11-01');
    await user.type(dateToFilter, '2025-11-07');

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'task-queue',
        expect.objectContaining({
          filter: expect.objectContaining({
            createdDateFrom: expect.stringContaining('2025-11-01'),
            createdDateTo: expect.stringContaining('2025-11-07'),
          }),
        })
      );
    });
  });

  // ============================================================================
  // Polling Tests (2 tests)
  // ============================================================================

  test('should poll for updates every 5 seconds', async () => {
    // Arrange
    jest.useFakeTimers();
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'episode_generation',
          status: 'running',
          progress_percent: 45,
          created_date: '2025-11-07T10:00:00Z',
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Wait for initial load
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledTimes(1);
    });

    // Advance timer by 5 seconds
    jest.advanceTimersByTime(5000);

    // Assert - should have called getList again
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledTimes(2);
    });

    jest.useRealTimers();
  });

  test('should stop polling when component unmounts', async () => {
    // Arrange
    jest.useFakeTimers();
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    // Act
    const { unmount } = renderWithAdmin(<TaskQueueList />);

    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledTimes(1);
    });

    unmount();
    jest.advanceTimersByTime(10000);

    // Assert - should not have called getList after unmount
    expect(mockDataProvider.getList).toHaveBeenCalledTimes(1);

    jest.useRealTimers();
  });

  // ============================================================================
  // Action Tests (3 tests)
  // ============================================================================

  test('should cancel task when cancel button clicked', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'episode_generation',
          status: 'running',
          progress_percent: 45,
          created_date: '2025-11-07T10:00:00Z',
        },
      ],
      total: 1,
    });

    mockDataProvider.update.mockResolvedValue({
      data: { id: 1, status: 'cancelled' },
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    await waitFor(() => {
      expect(screen.getByText('episode_generation')).toBeInTheDocument();
    });

    const cancelButton = screen.getByRole('button', { name: /cancel/i });
    await user.click(cancelButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.update).toHaveBeenCalledWith(
        'task-queue',
        {
          id: 1,
          data: { action: 'cancel' },
          previousData: expect.anything(),
        }
      );
    });
  });

  test('should retry task when retry button clicked', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          status: 'failed',
          error_message: 'Connection timeout',
          created_date: '2025-11-07T10:00:00Z',
        },
      ],
      total: 1,
    });

    mockDataProvider.update.mockResolvedValue({
      data: { id: 2, status: 'pending' },
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    await waitFor(() => {
      expect(screen.getByText('failed')).toBeInTheDocument();
    });

    const retryButton = screen.getByRole('button', { name: /retry/i });
    await user.click(retryButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.update).toHaveBeenCalledWith(
        'task-queue',
        {
          id: 1,
          data: { action: 'retry' },
          previousData: expect.anything(),
        }
      );
    });
  });

  test('should disable action buttons for completed tasks', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          status: 'completed',
          progress_percent: 100,
          created_date: '2025-11-07T10:00:00Z',
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<TaskQueueList />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('completed')).toBeInTheDocument();
    });

    const cancelButton = screen.queryByRole('button', { name: /cancel/i });
    const retryButton = screen.queryByRole('button', { name: /retry/i });

    expect(cancelButton).not.toBeInTheDocument();
    expect(retryButton).not.toBeInTheDocument();
  });
});
