/**
 * Custom Layout for PodForger Admin
 *
 * Refined sidebar navigation with grouped menu items,
 * custom branding, and smooth transitions.
 *
 * F100: Added Support section with Feedback menu item and badge
 */

'use client';

import { useState, useEffect } from 'react';
import { Layout, LayoutProps, Menu, useResourceDefinitions, useSidebarState } from 'react-admin';
import { CustomAppBar } from './CustomAppBar';
import { Box, Typography, Divider, alpha, useTheme, Badge } from '@mui/material';
import DashboardIcon from '@mui/icons-material/SpaceDashboard';
import { tokens } from '../theme';

/**
 * Custom hook to fetch feedback badge count
 * Polls dashboard stats every 60 seconds for new feedback count
 */
const useFeedbackBadge = () => {
  const [count, setCount] = useState<number>(0);

  useEffect(() => {
    let isMounted = true;

    const fetchFeedbackCount = async () => {
      try {
        // Get auth token from session
        const sessionRes = await fetch('/api/auth/session');
        const session = await sessionRes.json();

        if (!session?.accessToken) {
          return;
        }

        // Fetch dashboard stats
        const response = await fetch('/api/v1/admin/dashboard/stats', {
          credentials: 'include',
          headers: {
            Authorization: `Bearer ${session.accessToken}`,
            'Content-Type': 'application/json',
          },
        });

        if (response.ok && isMounted) {
          const data = await response.json();
          // Use 'new' count for badge (only new feedback needs attention)
          setCount(data.feedbackStats?.new ?? 0);
        }
      } catch (error) {
        console.error('Failed to fetch feedback count:', error);
      }
    };

    // Initial fetch after a short delay to avoid blocking initial render
    const initialTimer = setTimeout(fetchFeedbackCount, 100);

    // Poll every 60 seconds
    const interval = setInterval(fetchFeedbackCount, 60000);

    return () => {
      isMounted = false;
      clearTimeout(initialTimer);
      clearInterval(interval);
    };
  }, []);

  return count;
};

/**
 * Custom sidebar with grouped navigation and branding
 */
const CustomMenu = () => {
  const resources = useResourceDefinitions();
  const [sidebarOpen] = useSidebarState();
  const muiTheme = useTheme();
  const isDark = muiTheme.palette.mode === 'dark';
  const feedbackCount = useFeedbackBadge();

  // Group resources by category
  const contentResources = ['podcasts', 'episodes', 'rss-sources', 'casters'];
  const systemResources = ['llm-configs', 'task-queue', 'scheduled-tasks', 'launch-processes'];
  const userResources = ['users'];
  const securityResources = ['audit-logs', 'security-incidents'];
  const supportResources = ['feedback'];

  const MenuSection = ({ title, children }: { title: string; children: React.ReactNode }) => (
    <Box sx={{ mb: 1 }}>
      {sidebarOpen && (
        <Typography
          variant="overline"
          sx={{
            px: 3,
            py: 1,
            display: 'block',
            color: isDark ? tokens.slate[500] : tokens.slate[400],
            fontSize: '0.65rem',
            fontWeight: 600,
            letterSpacing: '0.12em',
          }}
        >
          {title}
        </Typography>
      )}
      {children}
    </Box>
  );

  return (
    <Box
      sx={{
        pt: 1,
        pb: 2,
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
      }}
    >
      {/* Logo/Brand Area */}
      <Box
        sx={{
          px: 2,
          py: 2.5,
          mb: 1,
          display: 'flex',
          alignItems: 'center',
          gap: 1.5,
        }}
      >
        <Box
          sx={{
            width: 36,
            height: 36,
            borderRadius: 2,
            background: `linear-gradient(135deg, ${tokens.emerald[500]} 0%, ${tokens.emerald[600]} 100%)`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: `0 4px 12px ${alpha(tokens.emerald[500], 0.3)}`,
          }}
        >
          <Typography
            sx={{
              color: '#fff',
              fontWeight: 700,
              fontSize: '1.1rem',
              fontFamily: '"JetBrains Mono", monospace',
            }}
          >
            P
          </Typography>
        </Box>
        {sidebarOpen && (
          <Box>
            <Typography
              sx={{
                fontWeight: 600,
                fontSize: '1rem',
                letterSpacing: '-0.01em',
                color: isDark ? tokens.slate[100] : tokens.slate[900],
              }}
            >
              PodForger
            </Typography>
            <Typography
              sx={{
                fontSize: '0.7rem',
                fontFamily: '"JetBrains Mono", monospace',
                color: isDark ? tokens.slate[500] : tokens.slate[500],
                letterSpacing: '0.02em',
              }}
            >
              Admin Console
            </Typography>
          </Box>
        )}
      </Box>

      <Divider sx={{ mx: 2, mb: 2, borderColor: isDark ? tokens.slate[800] : tokens.slate[200] }} />

      {/* Dashboard Link */}
      <Box sx={{ px: 1, mb: 1 }}>
        <Menu.DashboardItem
          primaryText="Dashboard"
          leftIcon={<DashboardIcon />}
        />
      </Box>

      {/* Content Management */}
      <MenuSection title="Content">
        {contentResources.map((name) =>
          resources[name] ? (
            <Menu.ResourceItem key={name} name={name} />
          ) : null
        )}
      </MenuSection>

      {/* System Management */}
      <MenuSection title="System">
        {systemResources.map((name) =>
          resources[name] ? (
            <Menu.ResourceItem key={name} name={name} />
          ) : null
        )}
      </MenuSection>

      {/* User Management */}
      <MenuSection title="Users">
        {userResources.map((name) =>
          resources[name] ? (
            <Menu.ResourceItem key={name} name={name} />
          ) : null
        )}
      </MenuSection>

      {/* Security & Audit */}
      <MenuSection title="Security">
        {securityResources.map((name) =>
          resources[name] ? (
            <Menu.ResourceItem key={name} name={name} />
          ) : null
        )}
      </MenuSection>

      {/* Support (F100) */}
      <MenuSection title="Support">
        {supportResources.map((name) =>
          resources[name] ? (
            <Box key={name} sx={{ position: 'relative' }}>
              <Menu.ResourceItem
                name={name}
                primaryText={
                  // Use span instead of Box to avoid hydration error (div inside p)
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: '8px' }}>
                    <span>Feedback</span>
                    {feedbackCount > 0 && (
                      <Badge
                        badgeContent={feedbackCount}
                        color="error"
                        max={99}
                        sx={{
                          '& .MuiBadge-badge': {
                            fontSize: '0.65rem',
                            minWidth: 18,
                            height: 18,
                            padding: '0 4px',
                          },
                        }}
                      />
                    )}
                  </span>
                }
              />
            </Box>
          ) : null
        )}
      </MenuSection>

      {/* Spacer */}
      <Box sx={{ flexGrow: 1 }} />

      {/* Footer */}
      {sidebarOpen && (
        <Box
          sx={{
            px: 2,
            py: 2,
            borderTop: `1px solid ${isDark ? tokens.slate[800] : tokens.slate[200]}`,
          }}
        >
          <Typography
            sx={{
              fontSize: '0.65rem',
              fontFamily: '"JetBrains Mono", monospace',
              color: isDark ? tokens.slate[600] : tokens.slate[400],
              letterSpacing: '0.02em',
            }}
          >
            v2.0 • Command Center
          </Typography>
        </Box>
      )}
    </Box>
  );
};

/**
 * Custom Layout with refined AppBar and Menu
 * Hides default react-admin toolbar elements to avoid duplicates
 */
export const CustomLayout = (props: LayoutProps) => (
  <Layout
      {...props}
      appBar={CustomAppBar}
      menu={CustomMenu}
      sx={{
        '& .RaLayout-content': {
          padding: 0,
          backgroundColor: (theme) =>
            theme.palette.mode === 'dark' ? tokens.slate[950] : tokens.slate[50],
        },
        '& .RaSidebar-fixed': {
          backgroundColor: (theme) =>
            theme.palette.mode === 'dark' ? tokens.slate[950] : '#ffffff',
        },
        // Hide default react-admin AppBar toolbar elements to avoid duplicates
        // Our CustomAppBar already includes these controls with better styling
        // Target specific react-admin component classes
        // Note: UserMenu is NOT hidden - it provides the logout functionality
        '& [class*="RaToggleThemeButton-root"]': {
          display: 'none !important',
        },
        '& [class*="RaLoadingIndicator-root"]': {
          display: 'none !important',
        },
      }}
  />
);
