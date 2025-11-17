/**
 * Scheduled Tasks Create Component Tests
 *
 * Tests for creating new scheduled tasks with:
 * - Form validation
 * - Cron expression input
 * - Payload JSON editor
 */

import React from 'react';
import { render, screen, waitFor } from '@tests/utils/test-utils';
import userEvent from '@testing-library/user-event';
import { AdminContext } from 'react-admin';
import { ScheduledTasksCreate } from '@/admin/resources/task-queue/ScheduledTasksCreate';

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

describe('ScheduledTasksCreate', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  test('should render create form with all fields', async () => {
    // Act
    renderWithAdmin(<ScheduledTasksCreate />);

    // Assert
    expect(screen.getByLabelText(/task type/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/cron expression/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/payload/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/active/i)).toBeInTheDocument();
  });

  test('should validate required fields', async () => {
    // Arrange
    const user = userEvent.setup();

    // Act
    renderWithAdmin(<ScheduledTasksCreate />);

    const saveButton = screen.getByRole('button', { name: /save/i });
    await user.click(saveButton);

    // Assert
    await waitFor(() => {
      expect(screen.getByText(/task type is required/i)).toBeInTheDocument();
      expect(screen.getByText(/cron expression is required/i)).toBeInTheDocument();
    });
  });

  test('should validate cron expression format', async () => {
    // Arrange
    const user = userEvent.setup();

    // Act
    renderWithAdmin(<ScheduledTasksCreate />);

    const cronInput = screen.getByLabelText(/cron expression/i);
    await user.type(cronInput, 'invalid cron');

    const saveButton = screen.getByRole('button', { name: /save/i });
    await user.click(saveButton);

    // Assert
    await waitFor(() => {
      expect(screen.getByText(/invalid cron expression/i)).toBeInTheDocument();
    });
  });

  test('should create scheduled task with valid data', async () => {
    // Arrange
    const user = userEvent.setup();
    mockDataProvider.create.mockResolvedValue({
      data: {
        id: 1,
        task_type: 'rss_fetch',
        cron_expression: '0 */6 * * *',
        payload: { rss_source_id: 123 },
        is_active: true,
      },
    });

    // Act
    renderWithAdmin(<ScheduledTasksCreate />);

    // Fill form
    const taskTypeInput = screen.getByLabelText(/task type/i);
    await user.selectOptions(taskTypeInput, 'rss_fetch');

    const cronInput = screen.getByLabelText(/cron expression/i);
    await user.type(cronInput, '0 */6 * * *');

    const payloadInput = screen.getByLabelText(/payload/i);
    await user.type(payloadInput, '{"rss_source_id": 123}');

    const saveButton = screen.getByRole('button', { name: /save/i });
    await user.click(saveButton);

    // Assert
    await waitFor(() => {
      expect(mockDataProvider.create).toHaveBeenCalledWith(
        'scheduled-tasks',
        {
          data: {
            task_type: 'rss_fetch',
            cron_expression: '0 */6 * * *',
            payload: { rss_source_id: 123 },
            is_active: true,
          },
        }
      );
    });
  });

  test('should show cron helper text', async () => {
    // Act
    renderWithAdmin(<ScheduledTasksCreate />);

    // Assert
    expect(
      screen.getByText(/Examples: "0 \*\/6 \* \* \*" \(every 6 hours\)/i)
    ).toBeInTheDocument();
  });
});
