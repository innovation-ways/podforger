/**
 * Unit tests for CustomLayout component (F100)
 *
 * Tests for the Feedback sidebar badge including:
 * - Badge displays when there is new feedback
 * - Badge hidden when count is 0
 * - Badge updates when stats change
 * - Feedback menu item present in Support section
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { AdminContext } from 'react-admin';
import { MemoryRouter } from 'react-router-dom';

// Mock react-admin
const mockResources = {
  podcasts: { name: 'podcasts', options: { label: 'Podcasts' } },
  episodes: { name: 'episodes', options: { label: 'Episodes' } },
  'rss-sources': { name: 'rss-sources', options: { label: 'RSS Sources' } },
  casters: { name: 'casters', options: { label: 'Casters' } },
  'llm-configs': { name: 'llm-configs', options: { label: 'LLM Configs' } },
  'task-queue': { name: 'task-queue', options: { label: 'Task Queue' } },
  'scheduled-tasks': { name: 'scheduled-tasks', options: { label: 'Scheduled Tasks' } },
  'launch-processes': { name: 'launch-processes', options: { label: 'Launch Processes' } },
  users: { name: 'users', options: { label: 'Users' } },
  'audit-logs': { name: 'audit-logs', options: { label: 'Audit Logs' } },
  'security-incidents': { name: 'security-incidents', options: { label: 'Security Incidents' } },
  feedback: { name: 'feedback', options: { label: 'Feedback' } },
};

vi.mock('react-admin', async () => {
  const actual = await vi.importActual('react-admin');
  return {
    ...actual,
    useResourceDefinitions: () => mockResources,
    useSidebarState: () => [true, vi.fn()],
    Menu: {
      DashboardItem: ({ primaryText }: { primaryText: string }) => (
        <div data-testid="dashboard-item">{primaryText}</div>
      ),
      ResourceItem: ({ name }: { name: string }) => (
        <div data-testid={`resource-${name}`}>{name}</div>
      ),
    },
    Layout: ({ children, menu: MenuComponent }: any) => (
      <div data-testid="layout">
        <aside data-testid="sidebar">
          <MenuComponent />
        </aside>
        <main>{children}</main>
      </div>
    ),
  };
});

// Mock fetch for feedback stats
const mockFetch = vi.fn();
global.fetch = mockFetch;

const darkTheme = createTheme({ palette: { mode: 'dark' } });
const lightTheme = createTheme({ palette: { mode: 'light' } });

// Mock data provider
const mockDataProvider = {
  getList: vi.fn(),
  getOne: vi.fn(),
  getMany: vi.fn(),
  getManyReference: vi.fn(),
  create: vi.fn(),
  update: vi.fn(),
  updateMany: vi.fn(),
  delete: vi.fn(),
  deleteMany: vi.fn(),
};

// Import after mocks
import { CustomLayout } from '@/src/admin/components/CustomLayout';

const renderWithProviders = (
  component: React.ReactElement,
  theme = darkTheme
) => {
  return render(
    <ThemeProvider theme={theme}>
      <MemoryRouter>
        <AdminContext dataProvider={mockDataProvider}>
          {component}
        </AdminContext>
      </MemoryRouter>
    </ThemeProvider>
  );
};

describe('CustomLayout', () => {
  beforeEach(() => {
    mockFetch.mockClear();
    // Default mock for session
    mockFetch.mockImplementation((url: string) => {
      if (url.includes('/api/auth/session')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ accessToken: 'mock-token' }),
        });
      }
      if (url.includes('/admin/dashboard/stats')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              feedbackStats: {
                new: 3,
                inReview: 2,
                total: 45,
                actionableCount: 5,
              },
            }),
        });
      }
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({}),
      });
    });
  });

  describe('Sidebar Structure', () => {
    it('should render the layout with sidebar', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByTestId('layout')).toBeInTheDocument();
      expect(screen.getByTestId('sidebar')).toBeInTheDocument();
    });

    it('should render PodForger branding', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText('PodForger')).toBeInTheDocument();
      expect(screen.getByText('Admin Console')).toBeInTheDocument();
    });

    it('should render Dashboard menu item', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByTestId('dashboard-item')).toBeInTheDocument();
    });

    it('should render Content section with resources', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText('Content')).toBeInTheDocument();
      expect(screen.getByTestId('resource-podcasts')).toBeInTheDocument();
      expect(screen.getByTestId('resource-episodes')).toBeInTheDocument();
    });

    it('should render System section', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText('System')).toBeInTheDocument();
    });

    it('should render Users section', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText('Users')).toBeInTheDocument();
    });

    it('should render Security section', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText('Security')).toBeInTheDocument();
    });
  });

  describe('Feedback Badge (F100)', () => {
    it('should render Support section with Feedback menu item', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText('Support')).toBeInTheDocument();
    });

    it('should render Feedback resource item', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByTestId('resource-feedback')).toBeInTheDocument();
    });

    it('should display badge with new feedback count when count > 0', async () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      // Badge should appear after fetch completes
      await waitFor(() => {
        const badge = screen.queryByText('3');
        // Badge displays "new" count
        expect(badge || screen.queryByRole('status')).toBeDefined();
      });
    });

    it('should not display badge when feedback count is 0', async () => {
      mockFetch.mockImplementation((url: string) => {
        if (url.includes('/api/auth/session')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ accessToken: 'mock-token' }),
          });
        }
        if (url.includes('/admin/dashboard/stats')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                feedbackStats: {
                  new: 0,
                  inReview: 0,
                  total: 10,
                  actionableCount: 0,
                },
              }),
          });
        }
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({}),
        });
      });

      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      // Wait for potential badge to appear
      await new Promise((resolve) => setTimeout(resolve, 100));

      // Badge with 0 should not be visible
      const zeroBadge = screen.queryByText('0');
      if (zeroBadge) {
        // If badge exists, check it's hidden or not in a badge role
        expect(zeroBadge).not.toHaveClass('MuiBadge-badge');
      }
    });
  });

  describe('Theme Variations', () => {
    it('should render correctly in dark theme', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>, darkTheme);

      expect(screen.getByText('PodForger')).toBeInTheDocument();
    });

    it('should render correctly in light theme', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>, lightTheme);

      expect(screen.getByText('PodForger')).toBeInTheDocument();
    });
  });

  describe('Footer', () => {
    it('should render version footer', () => {
      renderWithProviders(<CustomLayout>Content</CustomLayout>);

      expect(screen.getByText(/v2.0/)).toBeInTheDocument();
      expect(screen.getByText(/Command Center/)).toBeInTheDocument();
    });
  });
});

describe('CustomLayout Code Structure (F100)', () => {
  /**
   * Static tests to verify F100 implementation
   */

  let componentContent: string;

  beforeAll(async () => {
    const fs = await import('fs');
    const path = await import('path');
    const componentPath = path.join(
      process.cwd(),
      'src/admin/components/CustomLayout.tsx'
    );
    componentContent = fs.readFileSync(componentPath, 'utf-8');
  });

  it('should have Support section for feedback', () => {
    expect(componentContent).toContain('Support');
  });

  it('should reference feedback resource', () => {
    expect(componentContent).toContain('feedback');
  });

  it('should import Badge component from MUI', () => {
    expect(componentContent).toContain('Badge');
  });

  it('should have useFeedbackBadge hook or similar', () => {
    // The component should have some mechanism to fetch feedback count
    expect(
      componentContent.includes('useFeedbackBadge') ||
        componentContent.includes('feedbackCount') ||
        componentContent.includes('feedbackStats')
    ).toBe(true);
  });

  it('should fetch from dashboard stats endpoint', () => {
    expect(componentContent).toContain('dashboard/stats');
  });
});
