/**
 * Unit tests for CustomAppBar components
 *
 * Tests for the LogoutButton and other AppBar components including:
 * - Rendering with correct accessibility attributes
 * - Click behavior for logout functionality
 * - Tooltip display
 * - Theme-based styling
 */

import { describe, it, expect, beforeEach, beforeAll, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { ThemeProvider as NextThemeProvider } from 'next-themes';

// Mock next-themes
vi.mock('next-themes', () => ({
  useTheme: () => ({
    theme: 'dark',
    setTheme: vi.fn(),
    resolvedTheme: 'dark',
  }),
}));

// Mock react-admin hooks
vi.mock('react-admin', () => ({
  TitlePortal: () => <div data-testid="title-portal" />,
  useSidebarState: () => [true, vi.fn()],
}));

// Mock window.location
const mockLocation = {
  href: '',
  reload: vi.fn(),
};
Object.defineProperty(window, 'location', {
  value: mockLocation,
  writable: true,
});

// Import after mocks
import { CustomAppBar } from '@/src/admin/components/CustomAppBar';

const darkTheme = createTheme({ palette: { mode: 'dark' } });
const lightTheme = createTheme({ palette: { mode: 'light' } });

const renderWithTheme = (component: React.ReactElement, theme = darkTheme) => {
  return render(
    <NextThemeProvider attribute="class" defaultTheme="dark">
      <ThemeProvider theme={theme}>{component}</ThemeProvider>
    </NextThemeProvider>
  );
};

describe('CustomAppBar', () => {
  beforeEach(() => {
    mockLocation.href = '';
    mockLocation.reload.mockClear();
  });

  describe('Rendering', () => {
    it('should render the AppBar component', () => {
      renderWithTheme(<CustomAppBar />);

      // AppBar should be rendered (check for banner role)
      expect(screen.getByRole('banner')).toBeInTheDocument();
    });

    it('should render the sidebar toggle button', () => {
      renderWithTheme(<CustomAppBar />);

      const toggleButton = screen.getByRole('button', { name: /menu/i });
      expect(toggleButton).toBeInTheDocument();
    });

    it('should render the refresh button', () => {
      renderWithTheme(<CustomAppBar />);

      const refreshButton = screen.getByRole('button', { name: /refresh/i });
      expect(refreshButton).toBeInTheDocument();
    });

    it('should render the theme toggle button', () => {
      renderWithTheme(<CustomAppBar />);

      const themeButton = screen.getByRole('button', { name: /toggle theme/i });
      expect(themeButton).toBeInTheDocument();
    });

    it('should render the main app link', () => {
      renderWithTheme(<CustomAppBar />);

      const mainAppLink = screen.getByRole('button', { name: /go to main app/i });
      expect(mainAppLink).toBeInTheDocument();
    });
  });

  describe('LogoutButton', () => {
    it('should render the logout button with correct aria-label', () => {
      renderWithTheme(<CustomAppBar />);

      const logoutButton = screen.getByRole('button', { name: /sign out/i });
      expect(logoutButton).toBeInTheDocument();
      expect(logoutButton).toHaveAttribute('aria-label', 'Sign out');
    });

    it('should navigate to signout endpoint when clicked', () => {
      renderWithTheme(<CustomAppBar />);

      const logoutButton = screen.getByRole('button', { name: /sign out/i });
      fireEvent.click(logoutButton);

      expect(mockLocation.href).toBe('/api/auth/signout?callbackUrl=/');
    });

    it('should have the LogoutIcon', () => {
      renderWithTheme(<CustomAppBar />);

      const logoutButton = screen.getByRole('button', { name: /sign out/i });
      const icon = logoutButton.querySelector('svg');

      expect(icon).toBeInTheDocument();
    });
  });

  describe('RefreshButton', () => {
    it('should call window.location.reload when clicked', () => {
      renderWithTheme(<CustomAppBar />);

      const refreshButton = screen.getByRole('button', { name: /refresh/i });
      fireEvent.click(refreshButton);

      expect(mockLocation.reload).toHaveBeenCalledTimes(1);
    });
  });

  describe('Theme variations', () => {
    it('should render correctly in dark theme', () => {
      renderWithTheme(<CustomAppBar />, darkTheme);

      const logoutButton = screen.getByRole('button', { name: /sign out/i });
      expect(logoutButton).toBeInTheDocument();
    });

    it('should render correctly in light theme', () => {
      renderWithTheme(<CustomAppBar />, lightTheme);

      const logoutButton = screen.getByRole('button', { name: /sign out/i });
      expect(logoutButton).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have accessible buttons with proper labels', () => {
      renderWithTheme(<CustomAppBar />);

      const buttons = screen.getAllByRole('button');

      // All buttons should have aria-label or accessible name
      buttons.forEach((button) => {
        expect(button).toHaveAccessibleName();
      });
    });

    it('should have logout button with keyboard accessibility', () => {
      renderWithTheme(<CustomAppBar />);

      const logoutButton = screen.getByRole('button', { name: /sign out/i });

      // Button should be focusable
      logoutButton.focus();
      expect(document.activeElement).toBe(logoutButton);
    });
  });

  describe('Layout', () => {
    it('should render TitlePortal', () => {
      renderWithTheme(<CustomAppBar />);

      expect(screen.getByTestId('title-portal')).toBeInTheDocument();
    });

    it('should render Online status indicator on larger screens', () => {
      // Mock media query for larger screens
      window.matchMedia = vi.fn().mockImplementation((query: string) => ({
        matches: false, // Not small screen
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      }));

      renderWithTheme(<CustomAppBar />);

      expect(screen.getByText('Online')).toBeInTheDocument();
    });
  });
});

describe('CustomAppBar Code Structure', () => {
  /**
   * Static tests to verify the LogoutButton component structure
   * without runtime rendering issues
   */

  let appBarContent: string;

  beforeAll(async () => {
    const fs = await import('fs');
    const path = await import('path');
    const appBarPath = path.join(process.cwd(), 'src/admin/components/CustomAppBar.tsx');
    appBarContent = fs.readFileSync(appBarPath, 'utf-8');
  });

  it('should import LogoutIcon from @mui/icons-material', () => {
    expect(appBarContent).toContain("import LogoutIcon from '@mui/icons-material/Logout'");
  });

  it('should define LogoutButton component', () => {
    expect(appBarContent).toContain('const LogoutButton');
    expect(appBarContent).toMatch(/const LogoutButton\s*=\s*\(\)/);
  });

  it('should use handleLogout callback', () => {
    expect(appBarContent).toContain('handleLogout');
    expect(appBarContent).toContain('useCallback');
  });

  it('should navigate to NextAuth signout endpoint', () => {
    expect(appBarContent).toContain("/api/auth/signout?callbackUrl=/");
  });

  it('should include Sign out tooltip', () => {
    expect(appBarContent).toContain('title="Sign out"');
  });

  it('should include proper aria-label', () => {
    expect(appBarContent).toContain('aria-label="Sign out"');
  });

  it('should use rose color for hover effect', () => {
    expect(appBarContent).toContain('tokens.rose');
  });

  it('should render LogoutButton in CustomAppBar', () => {
    expect(appBarContent).toContain('<LogoutButton />');
  });
});
