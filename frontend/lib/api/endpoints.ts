export const AUTH_ENDPOINTS = {
  REGISTER: '/auth/register',
  LOGIN: '/auth/jwt/login',
  LOGOUT: '/auth/jwt/logout',
  ME: '/users/me', // FastAPI-Users uses /users/me for current user
  RESET_PASSWORD: '/auth/reset-password',
  FORGOT_PASSWORD: '/auth/forgot-password',
  REQUEST_VERIFY: '/auth/request-verify-token',
  VERIFY: '/auth/verify',
} as const;

export const USER_ENDPOINTS = {
  ME: '/users/me', // Get current user
  UPDATE_ME: '/users/me', // Update current user (PATCH)
  PROFILE: '/users/me/profile', // Get user profile with extended info
  UPDATE_PROFILE: '/users/me/profile', // Update user profile (PATCH)
  ACTIVITY: '/users/me/activity', // Get user activity stats
  PREFERENCES: '/users/me/preferences', // Get/Update user preferences (GET/PATCH/PUT)
  AVATAR: '/users/me/avatar', // Upload/Get/Delete avatar (POST/GET/DELETE)
  AVATAR_INFO: '/users/me/avatar/info', // Get avatar metadata
} as const;

export const PODCAST_ENDPOINTS = {
  LIST: '/podcasts',
  DETAIL: (id: number) => `/podcasts/${id}`,
  CREATE: '/podcasts',
  UPDATE: (id: number) => `/podcasts/${id}`,
  STATUS: (id: number) => `/podcasts/${id}/publish`,
  DELETE: (id: number) => `/podcasts/${id}`,
  UPLOAD_COVER: '/podcasts/upload-cover',
  CONTENT_AREAS: '/podcasts/content-areas',
  CASTER_REFERENCES: '/podcasts/casters/references',
} as const;

export const CONTENT_AREA_ENDPOINTS = {
  LIST: '/content-areas',
  DETAIL: (id: number) => `/content-areas/${id}`,
} as const;

export const CASTER_ENDPOINTS = {
  LIST: '/casters',
  DETAIL: (id: number) => `/casters/${id}`,
} as const;

export const EPISODE_ENDPOINTS = {
  LIST: (podcastId: number) => `/episodes/podcasts/${podcastId}/episodes`,
  DETAIL: (episodeId: number) => `/episodes/${episodeId}`,
  GENERATE: '/episodes/generate',
  STATUS: (episodeId: number) => `/episodes/${episodeId}/status`,
  RETRY: (episodeId: number) => `/episodes/${episodeId}/retry`,
  DELETE: (episodeId: number) => `/episodes/${episodeId}`,
  DOWNLOAD: (episodeId: number) => `/episodes/${episodeId}/download`,
  STATISTICS: (episodeId: number) => `/episodes/${episodeId}/statistics`,
} as const;

export const TOPIC_ENDPOINTS = {
  CREATE: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  LIST: (podcastId: number) => `/api/v1/podcasts/${podcastId}/topics`,
  DETAIL: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  UPDATE: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
  DELETE: (podcastId: number, topicId: number) =>
    `/api/v1/podcasts/${podcastId}/topics/${topicId}`,
} as const;

/**
 * Articles API endpoints
 */
export const ARTICLE_ENDPOINTS = {
  UNCLASSIFIED_COUNT: '/articles/unclassified/count',
} as const;
