/**
 * Unit tests for RecentActivityFeed component (redesigned)
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { DataProviderContext } from 'react-admin';
import RecentActivityFeed from '@/src/admin/resources/dashboard/RecentActivityFeed';
import { ActivityEntry } from '@/src/admin/resources/dashboard/types';

// Mock activity data
const mockActivities: ActivityEntry[] = [
  {
    id: 1,
    actionType: 'create',
    createdAt: new Date(Date.now() - 1000 * 60 * 30).toISOString(), // 30 mins ago
    userName: 'John Doe',
    userEmail: 'john@example.com',
    resourceType: 'podcast',
    resourceId: 123,
    ipAddress: '192.168.1.1',
    details: { status: 'completed' },
  },
  {
    id: 2,
    actionType: 'update',
    createdAt: new Date(Date.now() - 1000 * 60 * 60).toISOString(), // 1 hour ago
    userName: 'Jane Smith',
    userEmail: 'jane@example.com',
    resourceType: 'episode',
    resourceId: 456,
    ipAddress: '192.168.1.2',
    details: null,
  },
];

const defaultTheme = createTheme({ palette: { mode: 'dark' } });

const mockDataProvider = {
  getList: jest.fn(),
  getOne: jest.fn(),
  getMany: jest.fn(),
  getManyReference: jest.fn(),
  create: jest.fn(),
  update: jest.fn(),
  updateMany: jest.fn(),
  delete: jest.fn(),
  deleteMany: jest.fn(),
};

const mockNotify = jest.fn();

describe('RecentActivityFeed', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should render loading state initially', () => {
    mockDataProvider.getList.mockReturnValue(new Promise(() => {})); // Never resolves

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    expect(screen.getByRole('progressbar')).toBeInTheDocument();
  });

  it('should render empty state when no activities exist', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('No recent activity')).toBeInTheDocument();
    });
  });

  it('should render activities when data is available', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 2,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument();
      expect(screen.getByText('Jane Smith')).toBeInTheDocument();
    });
  });

  it('should display action type badges for each activity', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 2,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('create')).toBeInTheDocument();
      expect(screen.getByText('update')).toBeInTheDocument();
    });
  });

  it('should display resource information', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 2,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('podcast')).toBeInTheDocument();
      expect(screen.getByText('#123')).toBeInTheDocument();
      expect(screen.getByText('episode')).toBeInTheDocument();
      expect(screen.getByText('#456')).toBeInTheDocument();
    });
  });

  it('should open modal when activity is clicked', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 2,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument();
    });

    // Click on the first activity
    const activityCard = screen.getByText('John Doe').closest('div[role="button"]') || screen.getByText('John Doe').parentElement?.parentElement;
    if (activityCard) {
      fireEvent.click(activityCard);
    }

    await waitFor(() => {
      expect(screen.getByText('Activity Details')).toBeInTheDocument();
    });
  });

  it('should show "Load More" button when there are more activities', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 10, // More than 5 (the limit)
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Load More Activities')).toBeInTheDocument();
    });
  });

  it('should not show "Load More" button when all activities are displayed', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 2, // Same as activities length
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument();
    });

    expect(screen.queryByText('Load More Activities')).not.toBeInTheDocument();
  });

  it('should load more activities when "Load More" button is clicked', async () => {
    const page1Activities = mockActivities;
    const page2Activities: ActivityEntry[] = [
      {
        id: 3,
        actionType: 'delete',
        createdAt: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
        userName: 'Bob Wilson',
        userEmail: 'bob@example.com',
        resourceType: 'podcast',
        resourceId: 789,
        ipAddress: '192.168.1.3',
        details: null,
      },
    ];

    mockDataProvider.getList
      .mockResolvedValueOnce({
        data: page1Activities,
        total: 10,
      })
      .mockResolvedValueOnce({
        data: [...page1Activities, ...page2Activities],
        total: 10,
      });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Load More Activities')).toBeInTheDocument();
    });

    const loadMoreButton = screen.getByText('Load More Activities');
    fireEvent.click(loadMoreButton);

    await waitFor(() => {
      expect(screen.getByText('Bob Wilson')).toBeInTheDocument();
    });
  });

  it('should display relative timestamps', async () => {
    mockDataProvider.getList.mockResolvedValue({
      data: mockActivities,
      total: 2,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      // Should show "30m ago" or "1h ago" depending on the mock data
      const timestamps = screen.getAllByText(/ago$/);
      expect(timestamps.length).toBeGreaterThan(0);
    });
  });

  it('should limit activities to 5 per page by default', async () => {
    const manyActivities = Array.from({ length: 10 }, (_, i) => ({
      id: i + 1,
      actionType: 'create',
      createdAt: new Date(Date.now() - 1000 * 60 * i).toISOString(),
      userName: `User ${i}`,
      userEmail: `user${i}@example.com`,
      resourceType: 'podcast',
      resourceId: i,
      ipAddress: '192.168.1.1',
      details: null,
    }));

    mockDataProvider.getList.mockResolvedValue({
      data: manyActivities.slice(0, 5),
      total: 10,
    });

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <RecentActivityFeed />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(mockDataProvider.getList).toHaveBeenCalledWith(
        'dashboard/activity',
        expect.objectContaining({
          pagination: { page: 1, perPage: 5 },
        })
      );
    });
  });
});
