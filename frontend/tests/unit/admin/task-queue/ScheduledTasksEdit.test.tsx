/**
 * Scheduled Tasks Edit Component Tests
 *
 * Tests for editing scheduled tasks with:
 * - Form pre-population
 * - Update validation
 * - Activation toggle
 */

import React from 'react';
import { render, screen, waitFor } from '@tests/utils/test-utils';
import userEvent from '@testing-library/user-event';
import { AdminContext } from 'react-admin';
import { ScheduledTasksEdit } from '@/admin/resources/task-queue/ScheduledTasksEdit';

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

describe('ScheduledTasksEdit', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  test('should pre-populate form with existing data', async () => {
    // Arrange
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 */6 * * *',
        payload: { rss_source_id: 123 },
        is_active: true,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksEdit id="1" resource="scheduled-tasks" />);

    // Assert
    await waitFor(() => {
      const taskTypeInput = screen.getByLabelText(/task type/i);
      expect(taskTypeInput).toHaveValue('rss_fetch');

      const cronInput = screen.getByLabelText(/cron expression/i);
      expect(cronInput).toHaveValue('0 */6 * * *');

      const activeCheckbox = screen.getByLabelText(/active/i);
      expect(activeCheckbox).toBeChecked();
    });
  });

  test('should update scheduled task', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 */6 * * *',
        payload: { rss_source_id: 123 },
        is_active: true,
      },
    });

    mockDataProvider.update.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 0 * * *',
        payload: { rss_source_id: 123 },
        is_active: true,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksEdit id="1" resource="scheduled-tasks" />);

    await waitFor(() => {
      expect(screen.getByLabelText(/cron expression/i)).toBeInTheDocument();
    });

    // Update cron expression
    const cronInput = screen.getByLabelText(/cron expression/i);
    await user.clear(cronInput);
    await user.type(cronInput, '0 0 * * *');

    const saveButton = screen.getByRole('button', { name: /save/i });
    await user.click(saveButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.update).toHaveBeenCalledWith(
        'scheduled-tasks',
        {
          id: '1',
          data: expect.objectContaining({
            cron_expression: '0 0 * * *',
          }),
          previousData: expect.anything(),
        }
      );
    });
  });

  test('should toggle active status', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.getOne.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 */6 * * *',
        payload: {},
        is_active: true,
      },
    });

    mockDataProvider.update.mockResolvedValue({
      data: {
        id: 1,
        is_active: false,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksEdit id="1" resource="scheduled-tasks" />);

    await waitFor(() => {
      const activeCheckbox = screen.getByLabelText(/active/i);
      expect(activeCheckbox).toBeChecked();
    });

    const activeCheckbox = screen.getByLabelText(/active/i);
    await user.click(activeCheckbox);

    const saveButton = screen.getByRole('button', { name: /save/i });
    await user.click(saveButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.update).toHaveBeenCalledWith(
        'scheduled-tasks',
        {
          id: '1',
          data: expect.objectContaining({
            is_active: false,
          }),
          previousData: expect.anything(),
        }
      );
    });
  });
});
