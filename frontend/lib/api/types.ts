// Request types
export interface RegisterRequest {
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface ResetPasswordRequest {
  email: string;
}

export interface ConfirmResetPasswordRequest {
  token: string;
  new_password: string;
}

// Response types
export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface UserPreferencesSimple {
  theme: ThemeType;
  emailOnEpisodeComplete: boolean;
  emailOnEpisodeError: boolean;
  emailOnPodcastInvite: boolean;
  emailWeeklyDigest: boolean;
  emailMarketing: boolean;
}

export interface User {
  id: number;
  email: string;
  firstName: string | null;
  lastName: string | null;
  role: string;
  isActive: boolean;
  isSuperuser: boolean;
  isVerified: boolean; // Email verification status

  // User details
  timezone: string;
  country: string | null;
  preferredLanguage: string;
  hasAvatar: boolean;

  // User preferences (included from backend)
  preferences: UserPreferencesSimple | null;

  // Timestamps
  createdDate: string;
  updatedDate: string;
}

export interface UserUpdateRequest {
  email?: string;
  first_name?: string;
  last_name?: string;
  timezone?: string;
  country?: string;
  preferred_language?: string;
  password?: string;
}

// User Preferences
export type ThemeType = 'light' | 'dark' | 'system';

export interface UserPreferences {
  preference_id: number;
  user_id: number;
  theme: ThemeType;
  email_on_episode_complete: boolean;
  email_on_episode_error: boolean;
  email_on_podcast_invite: boolean;
  email_weekly_digest: boolean;
  email_marketing: boolean;
  created_date: string;
  updated_date: string;
}

export interface UserPreferencesUpdate {
  theme?: ThemeType;
  email_on_episode_complete?: boolean;
  email_on_episode_error?: boolean;
  email_on_podcast_invite?: boolean;
  email_weekly_digest?: boolean;
  email_marketing?: boolean;
}

// Avatar
export interface AvatarUploadResponse {
  success: boolean;
  message: string;
  has_avatar: boolean;
  avatar_updated_date: string;
}

export interface AvatarInfoResponse {
  has_avatar: boolean;
  avatar_url: string | null;
  avatar_updated_date: string | null;
}

// Email Verification & Change
export interface EmailChangeRequest {
  new_email: string;
}

export interface EmailChangeResponse {
  message: string;
  new_email: string;
}

export interface EmailVerificationResponse {
  email: string;
  is_verified: boolean;
}
