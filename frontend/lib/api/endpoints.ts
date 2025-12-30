export const AUTH_ENDPOINTS = {
  REGISTER: '/auth/register',
  LOGIN: '/auth/jwt/login',
  LOGOUT: '/auth/jwt/logout',
  ME: '/users/me', // FastAPI-Users uses /users/me for current user
  RESET_PASSWORD: '/auth/reset-password',
  FORGOT_PASSWORD: '/auth/forgot-password',
  REQUEST_VERIFY: '/auth/request-verify-token',
  VERIFY: '/auth/verify',
  RESEND_VERIFICATION: '/auth/resend-verification', // Resend verification email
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
  CHANGE_PASSWORD: '/users/me/change-password', // Change user password (POST)
  CHANGE_EMAIL: '/users/me/change-email', // Request email change
  VERIFY_EMAIL_CHANGE: (token: string) => `/users/email-change/verify/${token}`, // Verify new email
  CANCEL_EMAIL_CHANGE: (token: string) => `/users/email-change/cancel/${token}`, // Cancel email change
  DELETE_ACCOUNT: '/users/me/account', // Delete user account (DELETE) - F092
} as const;

export const PODCAST_ENDPOINTS = {
  LIST: '/podcasts',
  DETAIL: (id: number) => `/podcasts/${id}`,
  CREATE: '/podcasts',
  UPDATE: (id: number) => `/podcasts/${id}`,
  STATUS: (id: number) => `/f004/podcasts/${id}/status`,
  DELETE: (id: number) => `/f004/podcasts/${id}`,
  UPLOAD_COVER: '/podcasts/upload-cover',
  CONTENT_AREAS: '/podcasts/content-areas',
  CASTER_REFERENCES: '/podcasts/casters/references',
} as const;

export const CONTENT_AREA_ENDPOINTS = {
  LIST: '/podcasts/content-areas',  // Fixed: Use working endpoint path
  DETAIL: (id: number) => `/podcasts/content-areas/${id}`,
} as const;

export const CASTER_ENDPOINTS = {
  LIST: '/podcasts/casters/references',
  DETAIL: (id: number) => `/podcasts/casters/references/${id}`,
  AVATAR: (id: number) => `/podcasts/casters/references/${id}/avatar`,
  VOICE_SAMPLE: (id: number) => `/podcasts/casters/references/${id}/voice-sample`,
} as const;

export const EPISODE_ENDPOINTS = {
  LIST: (podcastId: number) => `/episodes/podcasts/${podcastId}/episodes`,
  LIST_ALL: '/episodes', // Get all episodes for user with filtering and pagination
  DETAIL: (episodeId: number) => `/episodes/${episodeId}`,
  GENERATE: '/episodes/generate',
  STATUS: (episodeId: number) => `/episodes/${episodeId}/status`,
  RETRY: (episodeId: number) => `/episodes/${episodeId}/retry`,
  DELETE: (episodeId: number) => `/episodes/${episodeId}`,
  DOWNLOAD: (episodeId: number) => `/episodes/${episodeId}/download`,
  STATISTICS: (episodeId: number) => `/episodes/${episodeId}/statistics`,
} as const;

export const TOPIC_ENDPOINTS = {
  CREATE: (podcastId: number) => `/podcasts/${podcastId}/topics`,
  LIST: (podcastId: number) => `/podcasts/${podcastId}/topics`,
  DETAIL: (podcastId: number, topicId: number) =>
    `/podcasts/${podcastId}/topics/${topicId}`,
  UPDATE: (podcastId: number, topicId: number) =>
    `/podcasts/${podcastId}/topics/${topicId}`,
  DELETE: (podcastId: number, topicId: number) =>
    `/podcasts/${podcastId}/topics/${topicId}`,
} as const;

/**
 * Articles API endpoints
 */
export const ARTICLE_ENDPOINTS = {
  UNCLASSIFIED_COUNT: '/articles/unclassified/count',
} as const;

/**
 * Podcast Schedule API endpoints (User-level)
 */
export const PODCAST_SCHEDULE_ENDPOINTS = {
  LIST: (podcastId: number) => `/podcasts/${podcastId}/schedules`,
  CREATE: (podcastId: number) => `/podcasts/${podcastId}/schedules`,
  DETAIL: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}`,
  UPDATE: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}`,
  DELETE: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}`,
  ACTIVATE: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}/activate`,
  DEACTIVATE: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}/deactivate`,
  TRIGGER: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}/trigger`,
  RESUME: (podcastId: number, scheduleId: number) =>
    `/podcasts/${podcastId}/schedules/${scheduleId}/resume`,
} as const;

/**
 * User Schedule API endpoints (Centralized DD-F060)
 *
 * Provides a single endpoint to fetch all schedules across all user's podcasts.
 */
export const USER_SCHEDULE_ENDPOINTS = {
  LIST: '/users/me/schedules',
} as const;

/**
 * Admin Schedule API endpoints (System-level)
 */
export const ADMIN_SCHEDULE_ENDPOINTS = {
  LIST: '/admin/schedules',
  CREATE: '/admin/schedules',
  DETAIL: (scheduleId: number) => `/admin/schedules/${scheduleId}`,
  UPDATE: (scheduleId: number) => `/admin/schedules/${scheduleId}`,
  DELETE: (scheduleId: number) => `/admin/schedules/${scheduleId}`,
  ACTIVATE: (scheduleId: number) => `/admin/schedules/${scheduleId}/activate`,
  DEACTIVATE: (scheduleId: number) => `/admin/schedules/${scheduleId}/deactivate`,
} as const;

/**
 * Schedule Run History API endpoints (DD-F060)
 */
export const SCHEDULE_HISTORY_ENDPOINTS = {
  LIST: (scheduleId: number) => `/schedules/${scheduleId}/history`,
  STATS: (scheduleId: number) => `/schedules/${scheduleId}/history/stats`,
} as const;

/**
 * User Notification API endpoints (DD-F060)
 */
export const NOTIFICATION_ENDPOINTS = {
  LIST: '/notifications',
  UNREAD_COUNT: '/notifications/count',
  MARK_READ: (id: number) => `/notifications/${id}/read`,
  MARK_ALL_READ: '/notifications/read-all',
  DELETE: (id: number) => `/notifications/${id}`,
} as const;
