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
} as const;

export const PODCAST_ENDPOINTS = {
  LIST: '/f004/podcasts',
  DETAIL: (id: number) => `/f004/podcasts/${id}`,
  CREATE: '/f004/podcasts',
  UPDATE: (id: number) => `/f004/podcasts/${id}`,
  STATUS: (id: number) => `/f004/podcasts/${id}/status`,
  DELETE: (id: number) => `/f004/podcasts/${id}`,
  UPLOAD_COVER: '/f004/podcasts/upload-cover',
} as const;

export const CONTENT_AREA_ENDPOINTS = {
  LIST: '/content-areas',
  DETAIL: (id: number) => `/content-areas/${id}`,
} as const;

export const CASTER_ENDPOINTS = {
  LIST: '/casters',
  DETAIL: (id: number) => `/casters/${id}`,
} as const;
