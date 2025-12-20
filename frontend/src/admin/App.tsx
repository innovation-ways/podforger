/**
 * React-Admin Main Application
 * Configured with all PodForger admin resources
 * Supports light and dark themes matching main app
 */

'use client';

import { useEffect, useState, useLayoutEffect, useRef } from 'react';
import { Admin, Resource } from 'react-admin';
import { useTheme } from 'next-themes';
import { CacheProvider } from '@emotion/react';
import createCache, { EmotionCache } from '@emotion/cache';
import { dataProvider } from './dataProvider';
import { authProvider } from './authProvider';
import { lightTheme, darkTheme } from './theme';
import { CustomLoginPage, CustomLayout } from './components';

// Singleton emotion cache - created once and reused
// Uses insertionPoint to control where MUI styles are injected
let emotionCacheSingleton: EmotionCache | null = null;

function getOrCreateEmotionCache(): EmotionCache {
  if (emotionCacheSingleton) {
    return emotionCacheSingleton;
  }

  // Create insertion point element in document head
  // This must happen before Tailwind/other CSS is processed
  let insertionPoint = document.querySelector<HTMLStyleElement>(
    'style[data-emotion-insertion-point]'
  );

  if (!insertionPoint) {
    insertionPoint = document.createElement('style');
    insertionPoint.setAttribute('data-emotion-insertion-point', '');
    // Insert at the very beginning of head
    document.head.insertBefore(insertionPoint, document.head.firstChild);
  }

  emotionCacheSingleton = createCache({
    key: 'admin-mui',
    insertionPoint,
  });

  return emotionCacheSingleton;
}

// Resource components
import { RSSSourceList, RSSSourceCreate, RSSSourceEdit, RSSSourceShow } from './resources/rssSources';
import { CasterList, CasterCreate, CasterEdit, CasterShow } from './resources/casters';
import { LLMConfigList, LLMConfigCreate, LLMConfigEdit, LLMConfigShow } from './resources/llmConfigs';
import { UserList, UserCreate, UserEdit, UserShow } from './resources/users';
import { PodcastList, PodcastShow, PodcastEdit } from './resources/podcasts';
import { EpisodeList, EpisodeShow, EpisodeEdit } from './resources/episodes';
import { LaunchProcessList } from './resources/launchProcesses';
import { AuditLogList, AuditLogShow, SecurityEventList } from './resources/auditSecurity';
import { TaskQueueList, TaskQueueShow } from './resources/task-queue';
import { ScheduledTasksList, ScheduledTasksCreate, ScheduledTasksEdit, ScheduledTasksShow } from './resources/task-queue';
import { AdminDashboard } from './resources/dashboard';
import { FeedbackList, FeedbackShow, FeedbackEdit } from './resources/feedback';

// Icons
import RssIcon from '@mui/icons-material/RssFeed';
import PeopleIcon from '@mui/icons-material/People';
import SettingsIcon from '@mui/icons-material/Settings';
import PersonIcon from '@mui/icons-material/Person';
import PodcastIcon from '@mui/icons-material/Podcasts';
import MovieIcon from '@mui/icons-material/Movie';
import PlayCircleOutlineIcon from '@mui/icons-material/PlayCircleOutline';
import SecurityIcon from '@mui/icons-material/Security';
import DescriptionIcon from '@mui/icons-material/Description';
import QueueIcon from '@mui/icons-material/Queue';
import ScheduleIcon from '@mui/icons-material/Schedule';
import CategoryIcon from '@mui/icons-material/Category';
import FeedbackIcon from '@mui/icons-material/Feedback';

export const AdminApp = () => {
  const { theme: currentTheme, resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  const [preferencesLoaded, setPreferencesLoaded] = useState(false);
  const [emotionCache, setEmotionCache] = useState<EmotionCache | null>(null);

  // Initialize emotion cache after mount to ensure DOM is available
  useLayoutEffect(() => {
    setEmotionCache(getOrCreateEmotionCache());
  }, []);

  // Fetch user preferences from database and apply theme ONLY on initial load
  // User's manual theme changes during the session should persist (not revert to profile)
  // F071: Authentication via NextAuth session with cookies
  useEffect(() => {
    const loadUserPreferences = async () => {
      // Skip if already loaded - ensures we only apply profile theme once on login
      if (preferencesLoaded) return;

      try {
        // Check if user has session
        const sessionResponse = await fetch('/api/auth/session');
        const session = await sessionResponse.json();

        if (!session?.user) {
          // No session, skip preferences load
          setPreferencesLoaded(true);
          return;
        }

        // F071: Use API proxy for admin requests (cookies sent automatically)
        // TODO: Re-enable when /api/admin/users/me/preferences endpoint is implemented
        // Temporarily disabled to prevent 401 errors that trigger auth redirects
        /*
        const response = await fetch('/api/admin/users/me/preferences', {
          headers: {
            'Content-Type': 'application/json',
          },
          credentials: 'include', // Cookies sent automatically
        });

        if (response.ok) {
          const preferences = await response.json();
          // Apply theme from database: 'light', 'dark', or 'system'
          // Only on initial load - manual changes during session will persist
          if (preferences.theme) {
            setTheme(preferences.theme);
          }
        }
        */
      } catch (error) {
        console.error('Failed to load user preferences:', error);
      } finally {
        setPreferencesLoaded(true);
      }
    };

    loadUserPreferences();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // Empty dependency - only run once on mount

  // Avoid hydration mismatch by waiting for client-side mount
  useEffect(() => {
    setMounted(true);
  }, []);

  // Determine which theme to use
  // resolvedTheme accounts for 'system' preference
  const activeTheme = mounted && (resolvedTheme === 'dark' || currentTheme === 'dark') ? 'dark' : 'light';

  // Don't render Admin until mounted (prevents SSR issues with react-admin's router)
  if (!mounted || !emotionCache) {
    return null;
  }

  return (
    <CacheProvider value={emotionCache}>
      <Admin
        dataProvider={dataProvider}
        authProvider={authProvider}
        theme={activeTheme === 'dark' ? darkTheme : lightTheme}
        darkTheme={darkTheme}
        lightTheme={lightTheme}
        loginPage={CustomLoginPage}
        layout={CustomLayout}
        dashboard={AdminDashboard}
        requireAuth
      >
      <Resource
        name="rss-sources"
        list={RSSSourceList}
        create={RSSSourceCreate}
        edit={RSSSourceEdit}
        show={RSSSourceShow}
        icon={RssIcon}
        options={{ label: 'RSS Sources' }}
      />
      <Resource
        name="casters"
        list={CasterList}
        create={CasterCreate}
        edit={CasterEdit}
        show={CasterShow}
        icon={PeopleIcon}
        options={{ label: 'Casters' }}
      />
      <Resource
        name="llm-configs"
        list={LLMConfigList}
        create={LLMConfigCreate}
        edit={LLMConfigEdit}
        show={LLMConfigShow}
        icon={SettingsIcon}
        options={{ label: 'LLM Configurations' }}
      />
      <Resource
        name="users"
        list={UserList}
        create={UserCreate}
        edit={UserEdit}
        show={UserShow}
        icon={PersonIcon}
        options={{ label: 'Users' }}
      />
      <Resource
        name="podcasts"
        list={PodcastList}
        show={PodcastShow}
        edit={PodcastEdit}
        icon={PodcastIcon}
        options={{ label: 'Podcasts' }}
      />
      <Resource
        name="episodes"
        list={EpisodeList}
        show={EpisodeShow}
        edit={EpisodeEdit}
        icon={MovieIcon}
        options={{ label: 'Episodes' }}
      />
      <Resource
        name="launch-processes"
        list={LaunchProcessList}
        icon={PlayCircleOutlineIcon}
        options={{ label: 'Launch Process' }}
      />
      <Resource
        name="audit-logs"
        list={AuditLogList}
        show={AuditLogShow}
        icon={DescriptionIcon}
        options={{ label: 'Audit Logs' }}
      />
      <Resource
        name="security-incidents"
        list={SecurityEventList}
        icon={SecurityIcon}
        options={{ label: 'Security Events' }}
      />
      <Resource
        name="task-queue"
        list={TaskQueueList}
        show={TaskQueueShow}
        icon={QueueIcon}
        options={{ label: 'Task Queue' }}
      />
      <Resource
        name="scheduled-tasks"
        list={ScheduledTasksList}
        create={ScheduledTasksCreate}
        edit={ScheduledTasksEdit}
        show={ScheduledTasksShow}
        icon={ScheduleIcon}
        options={{ label: 'Scheduled Tasks' }}
      />
      <Resource
        name="content-areas"
        icon={CategoryIcon}
        options={{ label: 'Content Areas' }}
      />
      <Resource
        name="feedback"
        list={FeedbackList}
        show={FeedbackShow}
        edit={FeedbackEdit}
        icon={FeedbackIcon}
        options={{ label: 'Feedback' }}
      />
      </Admin>
    </CacheProvider>
  );
};
