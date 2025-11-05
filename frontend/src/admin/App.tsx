/**
 * React-Admin Main Application
 * Configured with all PodForger admin resources
 * Supports light and dark themes matching main app
 */

'use client';

import { useEffect, useState } from 'react';
import { Admin, Resource } from 'react-admin';
import { useTheme } from 'next-themes';
import { dataProvider } from './dataProvider';
import { authProvider } from './authProvider';
import { lightTheme, darkTheme } from './theme';

// Resource components
import { RSSSourceList, RSSSourceCreate, RSSSourceEdit, RSSSourceShow } from './resources/rssSources';
import { CasterList, CasterCreate, CasterEdit, CasterShow } from './resources/casters';
import { LLMConfigList, LLMConfigCreate, LLMConfigEdit, LLMConfigShow } from './resources/llmConfigs';
import { UserList, UserCreate, UserEdit, UserShow } from './resources/users';
import { PodcastList, PodcastShow } from './resources/podcasts';
import { EpisodeList, EpisodeShow } from './resources/episodes';
import { LaunchProcessList } from './resources/launchProcesses';

// Icons
import RssIcon from '@mui/icons-material/RssFeed';
import PeopleIcon from '@mui/icons-material/People';
import SettingsIcon from '@mui/icons-material/Settings';
import PersonIcon from '@mui/icons-material/Person';
import PodcastIcon from '@mui/icons-material/Podcasts';
import MovieIcon from '@mui/icons-material/Movie';
import PlayCircleOutlineIcon from '@mui/icons-material/PlayCircleOutline';

export const AdminApp = () => (
  <Admin
    dataProvider={dataProvider}
    authProvider={authProvider}
    theme={theme}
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
      icon={PodcastIcon}
      options={{ label: 'Podcasts' }}
    />
    <Resource
      name="episodes"
      list={EpisodeList}
      show={EpisodeShow}
      icon={MovieIcon}
      options={{ label: 'Episodes' }}
    />
    <Resource
      name="launch-processes"
      list={LaunchProcessList}
      icon={PlayCircleOutlineIcon}
      options={{ label: 'Launch Process' }}
    />
  </Admin>
);
export const AdminApp = () => {
  const { theme: currentTheme, resolvedTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  // Avoid hydration mismatch by waiting for client-side mount
  useEffect(() => {
    setMounted(true);
  }, []);

  // Determine which theme to use
  // resolvedTheme accounts for 'system' preference
  const activeTheme = mounted && (resolvedTheme === 'dark' || currentTheme === 'dark') ? 'dark' : 'light';

  return (
    <Admin
      dataProvider={dataProvider}
      authProvider={authProvider}
      theme={activeTheme === 'dark' ? darkTheme : lightTheme}
      darkTheme={darkTheme}
      lightTheme={lightTheme}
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
        icon={PodcastIcon}
        options={{ label: 'Podcasts' }}
      />
      <Resource
        name="episodes"
        list={EpisodeList}
        show={EpisodeShow}
        icon={MovieIcon}
        options={{ label: 'Episodes' }}
      />
    </Admin>
  );
};
