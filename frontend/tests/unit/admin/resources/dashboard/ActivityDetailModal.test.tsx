/**
 * Unit tests for ActivityDetailModal component
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import ActivityDetailModal from '@/src/admin/resources/dashboard/ActivityDetailModal';
import { ActivityEntry } from '@/src/admin/resources/dashboard/types';

// Mock activity data
const mockActivity: ActivityEntry = {
  id: 1,
  actionType: 'create',
  createdAt: new Date('2025-12-23T10:00:00Z').toISOString(),
  userName: 'John Doe',
  userEmail: 'john.doe@example.com',
  resourceType: 'podcast',
  resourceId: 123,
  ipAddress: '192.168.1.1',
  details: {
    title: 'Test Podcast',
    status: 'completed',
    duration: 120,
  },
};

const defaultTheme = createTheme({ palette: { mode: 'dark' } });

describe('ActivityDetailModal', () => {
  it('should not render when activity is null', () => {
    const { container } = render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={null} open={false} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(container.firstChild).toBeNull();
  });

  it('should not render when open is false', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={false} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.queryByText('Activity Details')).not.toBeInTheDocument();
  });

  it('should render modal when open is true and activity is provided', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText('Activity Details')).toBeInTheDocument();
  });

  it('should display activity action type', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText('create')).toBeInTheDocument();
  });

  it('should display user information', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText('John Doe')).toBeInTheDocument();
    expect(screen.getByText('john.doe@example.com')).toBeInTheDocument();
  });

  it('should display resource information', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText('podcast')).toBeInTheDocument();
    expect(screen.getByText('#123')).toBeInTheDocument();
  });

  it('should display IP address', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText('192.168.1.1')).toBeInTheDocument();
  });

  it('should display additional details when present', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText('Additional Details')).toBeInTheDocument();
    expect(screen.getByText('title:')).toBeInTheDocument();
    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
    expect(screen.getByText('status:')).toBeInTheDocument();
    expect(screen.getByText('completed')).toBeInTheDocument();
  });

  it('should call onClose when close button is clicked', () => {
    const onCloseMock = jest.fn();
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={onCloseMock} />
      </ThemeProvider>
    );

    const closeButton = screen.getByRole('button', { name: /close/i });
    fireEvent.click(closeButton);

    expect(onCloseMock).toHaveBeenCalledTimes(1);
  });

  it('should display activity ID at the bottom', () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={mockActivity} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.getByText(/Activity ID: 1/i)).toBeInTheDocument();
  });

  it('should not display additional details section when details is empty', () => {
    const activityWithoutDetails: ActivityEntry = {
      ...mockActivity,
      details: null,
    };

    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={activityWithoutDetails} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    expect(screen.queryByText('Additional Details')).not.toBeInTheDocument();
  });

  it('should not display IP address when not present', () => {
    const activityWithoutIP: ActivityEntry = {
      ...mockActivity,
      ipAddress: null,
    };

    render(
      <ThemeProvider theme={defaultTheme}>
        <ActivityDetailModal activity={activityWithoutIP} open={true} onClose={() => {}} />
      </ThemeProvider>
    );

    const ipLabel = screen.queryByText('IP Address');
    expect(ipLabel).not.toBeInTheDocument();
  });
});
