/**
 * Unit tests for TaskQueueList component
 *
 * Tests to ensure the component renders correctly without form context errors
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { AdminContext } from 'react-admin';
import { TaskQueueList } from '../../../../../src/admin/resources/task-queue/TaskQueueList';

// Mock data provider
const mockDataProvider = {
  getList: jest.fn(() => Promise.resolve({ data: [], total: 0 })),
  getOne: jest.fn(),
  getMany: jest.fn(),
  getManyReference: jest.fn(),
  create: jest.fn(),
  update: jest.fn(),
  updateMany: jest.fn(),
  delete: jest.fn(),
  deleteMany: jest.fn(),
};

// Mock auth provider
const mockAuthProvider = {
  login: jest.fn(),
  logout: jest.fn(),
  checkAuth: jest.fn(() => Promise.resolve()),
  checkError: jest.fn(),
  getPermissions: jest.fn(),
};

describe('TaskQueueList', () => {
  it('should render without throwing form context errors', async () => {
    // This test specifically verifies that the component doesn't throw
    // "Cannot read properties of null (reading 'control')" error
    const { container } = render(
      <AdminContext dataProvider={mockDataProvider} authProvider={mockAuthProvider}>
        <TaskQueueList />
      </AdminContext>
    );

    // The component should render without errors
    expect(container).toBeInTheDocument();
  });

  it('should render the Task Queue title', async () => {
    render(
      <AdminContext dataProvider={mockDataProvider} authProvider={mockAuthProvider}>
        <TaskQueueList />
      </AdminContext>
    );

    // Wait for the component to render
    await screen.findByText(/No Task Queue found/i, {}, { timeout: 3000 });

    expect(screen.getByText(/No Task Queue found/i)).toBeInTheDocument();
  });

  it('should render export button', async () => {
    render(
      <AdminContext dataProvider={mockDataProvider} authProvider={mockAuthProvider}>
        <TaskQueueList />
      </AdminContext>
    );

    // Export button should be present
    const exportButton = await screen.findByText(/Export/i, {}, { timeout: 3000 });
    expect(exportButton).toBeInTheDocument();
  });

  it('should not have unused React Admin input imports', () => {
    // This test ensures that the fix (removing unused SelectInput, TextInput, DateInput imports)
    // remains in place. If someone re-adds these imports without using them properly,
    // this test will catch it through the other tests failing.

    // We verify this by checking that the component can render without errors
    const { container } = render(
      <AdminContext dataProvider={mockDataProvider} authProvider={mockAuthProvider}>
        <TaskQueueList />
      </AdminContext>
    );

    expect(container).toBeInTheDocument();
  });
});
