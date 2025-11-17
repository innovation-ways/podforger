/**
 * Scheduled Tasks List Component Tests
 *
 * Tests for scheduled tasks management list view with:
 * - Rendering scheduled tasks
 * - Filtering by active status
 * - Test execute action
 * - Cron expression display
 */

import React from 'react';
import { render, screen, waitFor } from '@tests/utils/test-utils';
import userEvent from '@testing-library/user-event';
import { AdminContext } from 'react-admin';
import { ScheduledTasksList } from '@/admin/resources/task-queue/ScheduledTasksList';
import { vi, describe, test, beforeEach, expect } from 'vitest';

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
  checkAuth: vi.fn(() => Promise.resolve()),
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

describe('ScheduledTasksList', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  test('should render scheduled tasks list', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          cron_expression: '0 */6 * * *',
          is_active: true,
          next_run_at: '2025-11-07T16:00:00Z',
          last_run_at: '2025-11-07T10:00:00Z',
          run_count: 42,
        },
        {
          id: 2,
          task_type: 'classification',
          cron_expression: '0 0 * * *',
          is_active: false,
          next_run_at: null,
          last_run_at: '2025-11-06T00:00:00Z',
          run_count: 7,
        },
      ],
      total: 2,
    });

    // Act
    renderWithAdmin(<ScheduledTasksList />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('Scheduled Tasks')).toBeInTheDocument();
      expect(screen.getByText('rss_fetch')).toBeInTheDocument();
      expect(screen.getByText('classification')).toBeInTheDocument();
      expect(screen.getByText('0 */6 * * *')).toBeInTheDocument();
      expect(screen.getByText('0 0 * * *')).toBeInTheDocument();
    });
  });

  test('should filter by active status', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          cron_expression: '0 */6 * * *',
          is_active: true,
          next_run_at: '2025-11-07T16:00:00Z',
          run_count: 42,
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<ScheduledTasksList />);

    await waitFor(() => {
      const activeFilter = screen.getByLabelText(/active/i);
      expect(activeFilter).toBeInTheDocument();
    });

    const activeFilter = screen.getByLabelText(/active/i);
    await user.selectOptions(activeFilter, 'true');

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'scheduled-tasks',
        expect.objectContaining({
          filter: expect.objectContaining({ is_active: true }),
        })
      );
    });
  });

  test('should display human-readable cron description', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          cron_expression: '0 */6 * * *',
          is_active: true,
          next_run_at: '2025-11-07T16:00:00Z',
          run_count: 10,
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<ScheduledTasksList />);

    // Assert
    await waitFor(() => {
      // Should show both cron expression and human-readable description
      expect(screen.getByText('0 */6 * * *')).toBeInTheDocument();
      expect(screen.getByText(/every 6 hours/i)).toBeInTheDocument();
    });
  });

  test('should show test execute button for each task', async () => {
    // Arrange
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          cron_expression: '0 */6 * * *',
          is_active: true,
          next_run_at: '2025-11-07T16:00:00Z',
          run_count: 10,
        },
      ],
      total: 1,
    });

    // Act
    renderWithAdmin(<ScheduledTasksList />);

    // Assert
    await waitFor(() => {
      const testButton = screen.getByRole('button', { name: /test execute/i });
      expect(testButton).toBeInTheDocument();
    });
  });

  test('should execute task when test button clicked', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getList.mockResolvedValue({
      data: [
        {
          id: 1,
          task_type: 'rss_fetch',
          cron_expression: '0 */6 * * *',
          is_active: true,
          next_run_at: '2025-11-07T16:00:00Z',
          run_count: 10,
        },
      ],
      total: 1,
    });

    mockDataProvider.update.mockResolvedValue({
      data: {
        success: true,
        queued_task_id: 999,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksList />);

    await waitFor(() => {
      expect(screen.getByText('rss_fetch')).toBeInTheDocument();
    });

    const testButton = screen.getByRole('button', { name: /test execute/i });
    await user.click(testButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.update).toHaveBeenCalledWith(
        'scheduled-tasks',
        {
          id: 1,
          data: { action: 'test_execute' },
          previousData: expect.anything(),
        }
      );
    });
  });
});
