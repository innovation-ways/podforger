/**
 * Scheduled Tasks Show Component Tests
 *
 * Tests for scheduled task detail view with:
 * - Rendering task details
 * - Execution history
 * - Next run time display
 */

import React from 'react';
import { render, screen, waitFor } from '@tests/utils/test-utils';
import { AdminContext } from 'react-admin';
import { ScheduledTasksShow } from '@/admin/resources/task-queue/ScheduledTasksShow';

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

describe('ScheduledTasksShow', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  test('should render scheduled task details', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 */6 * * *',
        payload: { rss_source_id: 123 },
        is_active: true,
        next_run_at: '2025-11-07T16:00:00Z',
        last_run_at: '2025-11-07T10:00:00Z',
        run_count: 42,
        created_date: '2025-11-01T00:00:00Z',
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksShow id="1" resource="scheduled-tasks" />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('rss_fetch')).toBeInTheDocument();
      expect(screen.getByText('0 */6 * * *')).toBeInTheDocument();
      expect(screen.getByText('Active')).toBeInTheDocument();
      expect(screen.getByText('42')).toBeInTheDocument();
    });
  });

  test('should display payload as formatted JSON', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'classification',
        cron_expression: '0 0 * * *',
        payload: {
          podcast_id: 456,
          date_range: 'last_7_days',
          batch_size: 100,
        },
        is_active: true,
        run_count: 7,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksShow id="1" resource="scheduled-tasks" />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText(/podcast_id/i)).toBeInTheDocument();
      expect(screen.getByText(/456/)).toBeInTheDocument();
      expect(screen.getByText(/date_range/i)).toBeInTheDocument();
      expect(screen.getByText(/last_7_days/i)).toBeInTheDocument();
    });
  });

  test('should show inactive status for deactivated tasks', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 */6 * * *',
        payload: {},
        is_active: false,
        next_run_at: null,
        last_run_at: '2025-11-06T10:00:00Z',
        run_count: 20,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksShow id="1" resource="scheduled-tasks" />);

    // Assert
    await waitFor(() => {
      expect(screen.getByText('Inactive')).toBeInTheDocument();
      expect(screen.queryByText(/next run/i)).not.toBeInTheDocument();
    });
  });
});
