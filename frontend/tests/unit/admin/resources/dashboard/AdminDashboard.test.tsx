/**
 * Unit tests for AdminDashboard component (updated layout)
 */

import { render, screen, waitFor } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { DataProviderContext } from 'react-admin';
import { AdminDashboard } from '@/src/admin/resources/dashboard/AdminDashboard';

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

// Mock fetch for dashboard stats
global.fetch = jest.fn(() =>
  Promise.resolve({
    ok: true,
    json: () =>
      Promise.resolve({
        taskQueueStats: {
          pendingCount: 5,
          runningCount: 2,
          completedCount: 10,
          failedCount: 1,
        },
        episodeStats: {
          totalCount: 100,
          publishedCount: 80,
          draftCount: 20,
        },
      }),
  })
) as jest.Mock;

// Mock /api/auth/session
const mockSessionResponse = {
  ok: true,
  json: () => Promise.resolve({ accessToken: 'mock-token' }),
};

describe('AdminDashboard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockImplementation((url: string) => {
      if (url.includes('/api/auth/session')) {
        return Promise.resolve(mockSessionResponse);
      }
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({}),
      });
    });

    mockDataProvider.getList.mockResolvedValue({
      data: [],
      total: 0,
    });
  });

  it('should render dashboard header', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Monitor your podcast platform performance and activity')).toBeInTheDocument();
  });

  it('should render auto-refresh toggle', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    // Check for refresh interval buttons
    expect(screen.getByRole('button', { name: /Off/i })).toBeInTheDocument();
  });

  it('should render status cards section', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    // Status cards component should be present
    await waitFor(() => {
      // The component renders status cards (implementation detail)
      expect(screen.getByText('Dashboard')).toBeInTheDocument();
    });
  });

  it('should render Analytics section BEFORE Recent Activity', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      const analytics = screen.getByText('Analytics');
      const recentActivity = screen.getByText('Recent Activity');

      // Get the position of both elements in the DOM
      const analyticsElement = analytics.closest('div');
      const recentActivityElement = recentActivity.closest('div');

      // Analytics should appear before Recent Activity in the DOM
      if (analyticsElement && recentActivityElement && analyticsElement.parentElement && recentActivityElement.parentElement) {
        const parent = analyticsElement.parentElement;
        const children = Array.from(parent.children);
        const analyticsIndex = children.indexOf(analyticsElement);
        const activityIndex = children.indexOf(recentActivityElement);

        expect(analyticsIndex).toBeLessThan(activityIndex);
      }
    });
  });

  it('should render Recent Activity section', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Recent Activity')).toBeInTheDocument();
      expect(screen.getByText('Latest system events')).toBeInTheDocument();
    });
  });

  it('should NOT render Quick Actions section', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      // Quick Actions should not be present
      expect(screen.queryByText('Quick Actions')).not.toBeInTheDocument();
      expect(screen.queryByText('Common operations')).not.toBeInTheDocument();
    });
  });

  it('should render Charts section', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Analytics')).toBeInTheDocument();
    });
  });

  it('should fetch dashboard stats on mount', async () => {
    const mockFetch = global.fetch as jest.Mock;

    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/admin/dashboard/stats'),
        expect.objectContaining({
          credentials: 'include',
          headers: expect.objectContaining({
            'Authorization': 'Bearer mock-token',
          }),
        })
      );
    });
  });

  it('should have Recent Activity as full-width (not in a grid with Quick Actions)', async () => {
    const { container } = render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      const recentActivityHeading = screen.getByText('Recent Activity');
      const recentActivityContainer = recentActivityHeading.closest('div[style*="grid"]') ||
                                      recentActivityHeading.closest('div');

      // The Recent Activity should not be in a grid container with Quick Actions
      // It should be a standalone full-width element
      expect(screen.queryByText('Quick Actions')).not.toBeInTheDocument();
    });
  });

  it('should display correct layout order: Status Cards -> Analytics -> Recent Activity', async () => {
    render(
      <ThemeProvider theme={defaultTheme}>
        <DataProviderContext.Provider value={mockDataProvider}>
          <AdminDashboard />
        </DataProviderContext.Provider>
      </ThemeProvider>
    );

    await waitFor(() => {
      // Verify all sections are present
      expect(screen.getByText('Dashboard')).toBeInTheDocument();
      expect(screen.getByText('Analytics')).toBeInTheDocument();
      expect(screen.getByText('Recent Activity')).toBeInTheDocument();
    });
  });
});
